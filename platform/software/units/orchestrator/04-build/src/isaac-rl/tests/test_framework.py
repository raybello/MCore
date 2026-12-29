"""CPU unit tests for the ``mcore-rl`` training framework (MCORE-266).

Covers: JSON Schema validation, config resolution, ``--set`` overrides, twin-hash
computation and stale-artifact refusal, task/store/model registries, single-twin WSL
command guard, stage-graph resume, gate math, SW-ORC timing export & speed-class
clamp, parameter study expansion, ``doctor``, and CLI help text + live doc sync.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

from mcore_isaac_rl import cli
from mcore_isaac_rl import p4_spec as S
from mcore_isaac_rl.framework import (
    StaleHashError,
    check_hashes,
    current_twin_hashes,
    get_task,
    list_tasks,
    load_experiment,
    register_task,
)
from mcore_isaac_rl.framework.doc_diagrams import write_all_diagrams
from mcore_isaac_rl.framework.doctor import doctor_passed, format_doctor_report, run_doctor
from mcore_isaac_rl.framework.export import (
    RlPolicyTiming,
    export_arrays,
    register_exported_policy,
    verify_exported_policy,
)
from mcore_isaac_rl.framework.hashes import (
    check_jsonl_hashes,
    geometry_hash,
    lock_sha256,
    plan_rules_hash,
)
from mcore_isaac_rl.framework.pipeline import (
    apply_test_only_exclusions,
    evaluate_gate_verdict,
    format_status,
    get_run_status,
    list_runs,
    run_pipeline,
)
from mcore_isaac_rl.framework.registries import (
    list_models,
    list_stores,
    parse_model_id,
    register_model,
    register_store,
    resolve_model,
    resolve_store,
)
from mcore_isaac_rl.framework.runtime import (
    FORBIDDEN_WSL_SITE,
    EventLogger,
    build_wsl_command,
    wsl_path,
)
from mcore_isaac_rl.framework.schema import (
    SchemaValidationError,
    load_schema,
    render_schema_markdown,
    validate_schema,
)
from mcore_isaac_rl.framework.study import expand_sweep
from mcore_isaac_rl.sources import find_repo_root

PKG = Path(__file__).resolve().parents[1]
REPO = find_repo_root()
EXP_DIR = PKG / "experiments" / "arm_transit"


# ------------------------------------------------------------------ Hashes & Refusal
def test_twin_hashes_match_checkout_and_orc():
    h = current_twin_hashes(REPO)
    assert len(h["geometry"]) == 16 and len(h["plan_rules"]) == 16
    assert h["geometry"] == geometry_hash(REPO)
    assert h["plan_rules"] == plan_rules_hash(REPO)
    assert lock_sha256(PKG) is not None

    # Cross-check against mcore_orc when python-fcl is installed in the test interpreter
    orc_dir = str(REPO / "platform/software/units/orchestrator/02-design/orc")
    if orc_dir not in sys.path:
        sys.path.insert(0, orc_dir)
    try:
        from mcore_orc.cell import geometry_hash as orc_geo
        from mcore_orc.twin.validator import plan_rules_hash as orc_rules
    except ImportError:
        return
    assert h["geometry"] == orc_geo()
    assert h["plan_rules"] == orc_rules()


def test_refusal_rules_reject_missing_and_mismatched_hashes(tmp_path: Path):
    want = {"geometry": "fbef6b459b9172db", "plan_rules": "dede1cecd902ca7a"}
    assert check_hashes(want, want) == want

    with pytest.raises(StaleHashError, match="refused"):
        check_hashes({"geometry": "a4c935d2cd3b07d5", "plan_rules": want["plan_rules"]}, want, what="store")

    with pytest.raises(StaleHashError, match="refused"):
        check_hashes({"geometry": want["geometry"]}, want, what="store")

    good = tmp_path / "good.jsonl"
    good.write_text(json.dumps({"id": "r0", "status": "ok", **want}) + "\n", encoding="utf-8")
    assert check_jsonl_hashes([good], want) == want

    stale = tmp_path / "stale.jsonl"
    stale_row = {"id": "r0", "status": "ok", "geometry": "old", "plan_rules": "old"}
    stale.write_text(json.dumps(stale_row) + "\n", encoding="utf-8")
    with pytest.raises(StaleHashError, match="Re-plan"):
        check_jsonl_hashes([stale], want)

    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(StaleHashError, match="empty"):
        check_jsonl_hashes([empty], want)


# ------------------------------------------------------------------ Schema & Config Resolution
def test_all_committed_experiments_validate_and_resolve():
    yamls = sorted(EXP_DIR.glob("*.yaml"))
    exp_files = [p for p in yamls if not p.name.startswith("sweep_")]
    assert len(exp_files) >= 4
    for p in exp_files:
        resolved = load_experiment(p, repo_root=REPO)
        assert resolved["_resolved"]["task_canonical"] == "arm_transit"
        assert resolved["_resolved"]["exit_bar"] == S.GATES[resolved["generation"]]
        assert resolved["_resolved"]["ppo"]["seed"] == resolved["training"]["seed"]


def test_schema_rejects_unknown_keys_and_bad_bounds(tmp_path: Path):
    with pytest.raises(SchemaValidationError, match="unknown key"):
        validate_schema({"schema_version": 1, "name": "ok", "task": "arm_transit", "generation": 0, "bogus": 1})

    with pytest.raises(SchemaValidationError, match="minimum|maximum"):
        validate_schema({"schema_version": 1, "name": "ok", "task": "arm_transit", "generation": 9})

    with pytest.raises(SchemaValidationError, match="pattern"):
        validate_schema({"schema_version": 1, "name": "BAD NAME!", "task": "arm_transit", "generation": 0})

    exp = tmp_path / "classic_overwrite.yaml"
    exp.write_text(
        yaml.safe_dump({
            "schema_version": 1,
            "name": "bad_export",
            "task": "arm_transit",
            "generation": 4,
            "export": {"enabled": True, "slot": "classic"},
        }),
        encoding="utf-8",
    )
    with pytest.raises(SchemaValidationError, match="classic"):
        load_experiment(exp, repo_root=REPO)


def test_set_overrides_are_validated_and_recorded():
    resolved = load_experiment(
        EXP_DIR / "smoke.yaml",
        overrides=["training.iterations=7", "training.ppo.learning_rate=0.0001", "gate.seed=1234"],
        repo_root=REPO,
    )
    assert resolved["training"]["iterations"] == 7
    assert resolved["_resolved"]["ppo"]["learning_rate"] == pytest.approx(0.0001)
    assert resolved["gate"]["seed"] == 1234
    assert len(resolved["_resolved"]["overrides"]) == 3


def test_experiment_schema_is_valid_jsonschema_when_installed():
    jsonschema = pytest.importorskip("jsonschema")
    schema = load_schema()
    jsonschema.Draft202012Validator.check_schema(schema)
    doc = yaml.safe_load((EXP_DIR / "smoke.yaml").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema).validate(doc)


# ------------------------------------------------------------------ Registries
def test_task_registry_builtin_and_custom():
    t = get_task("arm_transit")
    assert t.env_id == "MCoreArmTransit-v0"
    assert get_task("MCoreArmTransit-v0") is t
    assert any(x.name == "arm_transit" for x in list_tasks())

    custom = register_task(
        "vacuum_probe_test",
        "example.mod:make_env",
        lambda g, r=None: {
            "generation": {"gen": g},
            "exit_bar": {"success": 0.99},
            "eval_episodes": 64,
            "ppo": {"num_envs": 32},
            "lagrangian": {},
        },
    )
    assert get_task("vacuum_probe_test") is custom


def test_store_and_model_registries_and_hash_refusal(tmp_path: Path):
    h = current_twin_hashes(REPO)
    sfile = tmp_path / "train.jsonl"
    sfile.write_text(json.dumps({"id": "train-1", "status": "ok", **h}) + "\n", encoding="utf-8")

    man = register_store(
        "arm_transit", "unit_test_store", [sfile], seeds={"seed": 42}, pkg_root=tmp_path, repo_root=REPO
    )
    assert man.geometry == h["geometry"]
    assert man.counts["ok_rows"] == 1
    got_man, got_files = resolve_store("arm_transit", "unit_test_store", pkg_root=tmp_path, repo_root=REPO)
    assert got_man.content_hash == man.content_hash
    assert got_files == [sfile.resolve()]
    assert len(list_stores("arm_transit", pkg_root=tmp_path)) == 1

    # Tampered store file is refused
    sfile.write_text(json.dumps({"id": "train-1", "status": "ok", **h, "extra": 1}) + "\n", encoding="utf-8")
    with pytest.raises(StaleHashError, match="SHA-256 mismatch"):
        resolve_store("arm_transit", "unit_test_store", pkg_root=tmp_path, repo_root=REPO)

    # Model registry
    assert parse_model_id("arm_transit/gen2/v1") == ("arm_transit", 2, "v1")
    with pytest.raises(ValueError):
        parse_model_id("bad/model/id")

    ckpt = tmp_path / "model_10.pt"
    ckpt.write_bytes(b"fake-weights-bytes")
    card = register_model(
        "arm_transit/gen2/v99",
        ckpt,
        gate_results={"passed": True, "success": 1.0},
        training_gpu_hours=0.5,
        iterations=10,
        want_hashes={"geometry": "old_geom_0000000", "plan_rules": h["plan_rules"]},
        pkg_root=tmp_path,
        repo_root=REPO,
    )
    assert card.model_id == "arm_transit/gen2/v99"
    assert len(list_models("arm_transit", pkg_root=tmp_path)) == 1

    # Refused by default at current hashes
    with pytest.raises(StaleHashError, match="refused"):
        resolve_model("arm_transit/gen2/v99", pkg_root=tmp_path, repo_root=REPO)

    # Explicitly permitted when allow_prior_hash=True
    got_card, got_path = resolve_model("arm_transit/gen2/v99", allow_prior_hash=True, pkg_root=tmp_path, repo_root=REPO)
    assert got_card.checkpoint_sha256 == card.checkpoint_sha256
    assert got_path == ckpt.resolve()


# ------------------------------------------------------------------ Runtime single-twin guard
def test_wsl_command_enforces_single_native_twin_and_p4_gate_bug_fixed():
    cmd = build_wsl_command(["bench/p4_refs.py", "summary"], repo_root=REPO)
    assert "unset PYTHONPATH" in cmd
    assert "rbpc_twin_check.py" in cmd
    assert "nice -n 10" in cmd
    assert "MCORE_ORC_TWIN_THREADS=1" in cmd
    assert f'"{FORBIDDEN_WSL_SITE}" not in p' in cmd
    assert wsl_path(Path("C:/Users/raymo/foo")).startswith("/mnt/c/") if sys.platform == "win32" else True

    with pytest.raises(ValueError, match="PYTHONPATH"):
        build_wsl_command(["bench/p4_refs.py"], repo_root=REPO, extra_env={"PYTHONPATH": "/bad"})

    p4_gate_src = (PKG / "scripts" / "p4_gate.py").read_text(encoding="utf-8")
    assert "WSL_SITE" not in p4_gate_src
    assert "$HOME/build/p4/site" not in p4_gate_src


# ------------------------------------------------------------------ Pipeline resume & status
def test_pipeline_resumes_from_failed_stage_and_refuses_stale_resume(tmp_path: Path):
    calls: list[str] = []
    fail_once = {"gate": True}

    def mk_handler(name: str):
        def _fn(rdir, resolved, manifest, ev, pkg, root):
            calls.append(name)
            if name == "gate" and fail_once["gate"]:
                fail_once["gate"] = False
                raise RuntimeError("injected transient failure")
            return {"ok": True}
        return _fn

    handlers = {s: mk_handler(s) for s in ("doctor", "data", "train", "gate", "publish", "render", "export")}
    with pytest.raises(RuntimeError, match="injected transient failure"):
        run_pipeline(EXP_DIR / "smoke.yaml", run_id="r_test", handlers=handlers, pkg_root=tmp_path, repo_root=REPO)

    assert calls == ["doctor", "data", "train", "gate"]
    rdir = tmp_path / "runs" / "arm_transit" / "smoke" / "r_test"
    st = get_run_status(rdir)
    assert st["failed_stage"] == "gate"
    assert "Run: arm_transit/smoke/r_test" in format_status(st)
    assert len(list_runs(tmp_path)) == 1

    # Resume: skips doctor, data, train and runs gate -> publish -> render -> export
    calls.clear()
    res = run_pipeline(EXP_DIR / "smoke.yaml", run_id="r_test", handlers=handlers, pkg_root=tmp_path, repo_root=REPO)
    assert calls == ["gate", "publish", "render", "export"]
    assert all(v["status"] == "done" for v in res["stages"].values())

    # Tamper manifest hash -> resume must refuse
    mpath = rdir / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["geometry"] = "stale00000000000"
    mpath.write_text(json.dumps(m), encoding="utf-8")
    with pytest.raises(StaleHashError, match="refused"):
        run_pipeline(EXP_DIR / "smoke.yaml", run_id="r_test", handlers=handlers, pkg_root=tmp_path, repo_root=REPO)


def test_event_logger(tmp_path: Path):
    ev = EventLogger(tmp_path / "events.log")
    rec = ev.emit("train", "chunk_done", {"iteration": 50})
    assert rec["stage"] == "train"
    lines = (tmp_path / "events.log").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["detail"]["iteration"] == 50


# ------------------------------------------------------------------ Gate math & exclusions
def test_gate_verdict_math_and_test_only_exclusion():
    # Native gate pass / fail
    ok_nat = {"episodes": 152, "success": 1.0, "collision": 0.0, "drop": 0.0, "misses": 0, "unresolved": 0}
    assert evaluate_gate_verdict(2, "native", ok_nat)["passed"] is True
    assert evaluate_gate_verdict(2, "native", dict(ok_nat, misses=1))["passed"] is False
    assert evaluate_gate_verdict(2, "native", dict(ok_nat, success=0.95))["passed"] is False
    assert evaluate_gate_verdict(0, "native", dict(ok_nat, success=0.2), allow_smoke_bar=True)["passed"] is True

    # Split gate Gen 4: requires >= 99.5%, 0 red, 0 drop, 0 policy-only fail, faster than TOPP-RA
    g4_ok = {
        "gate_passed": True,
        "policy_gated": {"final_success": 0.997},
        "policy": {"drop": 0, "native": {"red": 0}},
        "paired": {"policy_only_fail": 0},
        "cycle_faster_than_control": True,
    }
    assert evaluate_gate_verdict(4, "split", g4_ok)["passed"] is True
    assert evaluate_gate_verdict(4, "split", dict(g4_ok, cycle_faster_than_control=False))["passed"] is False
    assert evaluate_gate_verdict(4, "split", dict(g4_ok, paired={"policy_only_fail": 1}))["passed"] is False

    # Test-only exclusion
    eps = [
        {"pair": "heldout-stored-0012", "source": "heldout-stored-0012:fwd"},
        {"pair": "heldout-rnd-0001", "source": "heldout-rnd-0001:fwd"},
    ]
    scored, excl = apply_test_only_exclusions(eps, ["heldout-stored-0012"])
    assert len(scored) == 1 and len(excl) == 1


# ------------------------------------------------------------------ SW-ORC Timing Export
def test_sw_orc_timing_export_clamp_and_stale_refusal(tmp_path: Path):
    arrays = {
        "w0": np.zeros((8, 16), dtype=np.float32),
        "b0": np.zeros((8,), dtype=np.float32),
        "w1": np.zeros((1, 8), dtype=np.float32),
        "b1": np.array([2.0], dtype=np.float32),  # high speed logit -> clamped >= classic duration
    }
    mpath = export_arrays(
        tmp_path / "exp",
        arrays,
        num_layers=2,
        input_dim=16,
        output_dim=1,
        model_id="arm_transit/gen4/v1",
        repo_root=REPO,
    )
    assert mpath.is_file()
    report = verify_exported_policy(tmp_path / "exp", repo_root=REPO)
    assert report["ok"] is True
    assert report["default_timing"] == "classic"
    assert report["slot"] == "rl-policy"
    assert all(c["clamp_holds"] for c in report["checks"])

    # Register + unregister cleanly
    model = register_exported_policy(tmp_path / "exp", repo_root=REPO)
    assert model.name == "rl-policy"
    from mcore_orc import timing
    assert timing.DEFAULT == "classic"
    assert "rl-policy" in timing.available_names()
    timing.unregister("rl-policy")

    # Stale export is refused
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["geometry"] = "stale_0000000000"
    mpath.write_text(json.dumps(m), encoding="utf-8")
    with pytest.raises(StaleHashError, match="refused"):
        RlPolicyTiming(tmp_path / "exp", repo_root=REPO)


# ------------------------------------------------------------------ Study, Doctor, CLI & Docs
def test_study_sweep_expansion():
    variants = expand_sweep(EXP_DIR / "sweep_example.yaml")
    assert len(variants) == 4
    seeds = {v["resolved"]["training"]["seed"] for v in variants}
    assert seeds == {266, 267}


def test_doctor_cpu_only_and_cli_help():
    results = run_doctor(repo_root=REPO, pkg_root=PKG, cpu_only=True)
    text = format_doctor_report(results)
    assert "twin_hashes" in text and "lock_hash" in text
    assert isinstance(doctor_passed(results), bool)

    ap = cli.build_parser()
    help_txt = ap.format_help()
    cmds = (
        "doctor", "data", "train", "gate", "publish",
        "render", "export", "status", "pipeline", "study", "docs",
    )
    for cmd in cmds:
        assert cmd in help_txt

    cli_md = cli.render_cli_markdown(ap)
    schema_md = render_schema_markdown()
    assert "## `mcore-rl pipeline`" in cli_md
    assert "`schema_version`" in schema_md


def test_generated_diagrams_are_valid_svg(tmp_path: Path):
    svgs = write_all_diagrams(tmp_path)
    assert len(svgs) == 4
    for p in svgs:
        txt = p.read_text(encoding="utf-8")
        assert txt.startswith("<svg ") and txt.rstrip().endswith("</svg>")


# ------------------------------------------------------------------ Mocked CLI, runtime & data_ops tests
def test_cli_main_subcommands_on_cpu(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    # doctor --cpu-only --json
    rc = cli.main(["doctor", "--cpu-only", "--json"])
    assert rc in (0, 1)
    doc_out = json.loads(capsys.readouterr().out)
    assert "checks" in doc_out and len(doc_out["checks"]) >= 5

    # models --json
    assert cli.main(["models", "--json"]) == 0
    models_out = json.loads(capsys.readouterr().out)
    assert any(m["model_id"] == "arm_transit/gen2/v1" for m in models_out)

    # study --dry-run
    assert cli.main(["study", str(EXP_DIR / "sweep_example.yaml"), "--dry-run"]) == 0
    sweep_out = json.loads(capsys.readouterr().out)
    assert len(sweep_out) == 4

    # data list
    assert cli.main(["data", "list"]) == 0
    dlist = json.loads(capsys.readouterr().out)
    assert "current_hashes" in dlist

    # docs generate into tmp_path
    assert cli.main(["docs", "generate", "--out-dir", str(tmp_path)]) == 0
    gen_out = json.loads(capsys.readouterr().out)
    assert Path(gen_out["config_reference"]).is_file()
    assert Path(gen_out["cli_reference"]).is_file()
    assert len(gen_out["diagrams"]) == 4


def test_runtime_gpu_lock_and_env_cli_flags(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from mcore_isaac_rl.framework import pipeline, runtime

    monkeypatch.setattr(runtime, "github_runner_busy", lambda: False)
    with runtime.gpu_lock("test_run", repo_root=tmp_path) as lock_path:
        assert lock_path.is_file()
    assert not lock_path.exists()

    env = runtime.child_env(tmp_path)
    assert env["CUDA_VISIBLE_DEVICES"] == "0"
    assert ".work" in env["TMPDIR"]

    resolved = load_experiment(EXP_DIR / "gen3_finetune.yaml", repo_root=REPO)
    flags = pipeline._env_cli_flags(resolved)
    assert "--int-mode" in flags and "always" in flags
    assert "--gcorr" in flags and "on" in flags
    assert "--speed-floor" in flags and "0.05" in flags
    assert "--strict-corners" in flags


def test_data_ops_plan_and_summary_mocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from mcore_isaac_rl.framework import data_ops

    h = current_twin_hashes(REPO)
    calls: list[list[str]] = []

    def fake_wsl(args, **kwargs):
        calls.append(list(args))
        if "--out" in args:
            out_w = args[args.index("--out") + 1]
            # Write a stamped JSONL row to the Windows/local target path
            row = {"id": "p0", "status": "ok", "split": "train", "kind": "gen0", **h}
            target = (tmp_path / "data" / "arm_transit" / "mock_s" / "train.jsonl")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(row) + "\n", encoding="utf-8")
            assert out_w
        class _R:
            stdout = json.dumps({"plane_item": "MCORE-266", **h, "groups": {}})
            returncode = 0
        return _R()

    monkeypatch.setattr(data_ops, "run_wsl_python", fake_wsl)
    target, man = data_ops.plan_store(
        task="arm_transit",
        store_id="mock_s",
        mode="gen0",
        n=10,
        seed=266,
        workers=2,
        pkg_root=tmp_path,
        repo_root=REPO,
    )
    assert target.is_file() and man is not None and man.counts["ok_rows"] == 1
    assert any("gen0" in c for c in calls)

    summary = data_ops.summarize_store([target], repo_root=REPO)
    assert summary["geometry"] == h["geometry"]


def test_committed_framework_docs_match_live_generators():
    fw_docs = REPO / "docs" / "simulation" / "framework"
    assert (fw_docs / "config-reference.md").read_text(encoding="utf-8") == render_schema_markdown()
    assert (fw_docs / "cli-reference.md").read_text(encoding="utf-8") == cli.render_cli_markdown(cli.build_parser())
    from mcore_isaac_rl.framework.doc_diagrams import (
        render_gates_curriculum_svg,
        render_pipeline_svg,
        render_registries_svg,
        render_safety_boundary_svg,
    )

    expected = {
        "pipeline-stages.svg": render_pipeline_svg(),
        "safety-boundary.svg": render_safety_boundary_svg(),
        "curriculum-gates.svg": render_gates_curriculum_svg(),
        "registries-provenance.svg": render_registries_svg(),
    }
    for fname, content in expected.items():
        assert (fw_docs / "img" / fname).read_text(encoding="utf-8") == content

    from mcore_isaac_rl.framework.doc_diagrams import (
        PHASE_STATUS_BEGIN,
        PHASE_STATUS_END,
        render_isaac_phase_status_markdown,
    )

    arch_text = (REPO / "docs" / "software" / "architecture.md").read_text(encoding="utf-8")
    assert PHASE_STATUS_BEGIN in arch_text and PHASE_STATUS_END in arch_text
    got_block = arch_text.split(PHASE_STATUS_BEGIN, 1)[1].split(PHASE_STATUS_END, 1)[0].strip()
    assert got_block == render_isaac_phase_status_markdown(REPO).strip()


def _load_policy_eval_module():
    bench_dir = (
        REPO / "platform" / "software" / "units" / "orchestrator" / "04-build" / "src" / "twin-native" / "bench"
    )
    orc_dir = REPO / "platform" / "software" / "units" / "orchestrator" / "02-design" / "orc"
    for p in (str(bench_dir), str(orc_dir)):
        if p not in sys.path:
            sys.path.insert(0, p)
    import policy_eval  # noqa: PLC0415

    return policy_eval


def test_policy_eval_cause5_behavioural_verdicts():
    pe = _load_policy_eval_module()

    q_goal = [0.0, -25.0, 65.0, 0.0, 50.0, 0.0]
    q_at_goal = [0.05, -24.95, 65.02, 0.0, 50.0, 0.0]       # within 0.5 deg & 2.0 mm TCP
    q_short_stop = [15.0, -40.0, 50.0, 0.0, 40.0, 0.0]      # safe stop well short of q_goal

    def make_rec(
        q_final,
        *,
        cause=5,
        gpu_success=0.0,
        safe_stop=0.0,
        t_loss=None,
        tilt_at_loss=-1.0,
        drop=0.0,
        slip_fail=0.0,
        wafer_off=0.0,
        min_clear=-0.94,
    ):
        return {
            "env": 0,
            "source": "heldout-stored-0036:fwd",
            "pair": "heldout-stored-0036",
            "tool": "fork",
            "wafer": True,
            "vacuum": True,
            "t_loss": t_loss,
            "mu_s": 0.25,
            "q1": q_goal,
            "traj": [q_short_stop, q_final],
            "dt": 0.05,
            "outcome": {
                "success": gpu_success,
                "cause": float(cause),
                "violation": 1.0 if cause == 5 else 0.0,
                "red": 0.0,
                "drop": drop,
                "slip_fail": slip_fail,
                "wafer_off": wafer_off,
                "safe_stop": safe_stop,
                "min_clear": min_clear,
                "tilt_at_loss": tilt_at_loss,
                "steps": 20.0,
            },
        }

    clean_proof = {
        "native_status": "ok",
        "violation": False,
        "collision": False,
        "intervals": 20,
        "bisected": 0,
        "subsamples": 0,
        "misses": 0,
        "breaches": 0,
        "unresolved": 0,
        "min_margin_mm": 0.01,
    }
    viol_proof = dict(clean_proof, native_status="amber", violation=True, min_margin_mm=-0.3)

    # (a) cause 5 that natively reaches the goal with wafer held and native clean -> success + gpu_only_flag
    rec_a = make_rec(q_at_goal, cause=5, gpu_success=0.0)
    verdict_a = pe.grade_episode_verdict(rec_a, clean_proof)
    assert verdict_a["goal_reached"] is True
    assert verdict_a["native_final_qerr_deg"] <= 0.5
    assert verdict_a["native_final_tcp_mm"] <= 2.0
    assert verdict_a["success"] is True
    assert verdict_a["gpu_only_flag"] is True

    # Verify summary reports GPU-only flags explicitly rather than folding them away
    row_a = {
        "env": 0,
        "source": rec_a["source"],
        "pair": rec_a["pair"],
        "tool": "fork",
        "wafer": True,
        "vacuum": True,
        "vac_loss": False,
        "steps": 1,
        "duration_s": 1.0,
        "gpu": rec_a["outcome"],
        **clean_proof,
        **verdict_a,
    }
    summ = pe.summary([row_a])
    assert summ["success"] == 1.0
    assert summ["gpu_success"] == 0.0
    assert summ["gpu_only_flags"]["count"] == 1
    assert summ["gpu_only_flags"]["episodes"][0]["pair"] == "heldout-stored-0036"

    # (b) cause 5 that safe-stops short of the goal (or sets safe_stop / vac_loss) -> NOT a success
    rec_b_short = make_rec(q_short_stop, cause=5, gpu_success=0.0, safe_stop=1.0, t_loss=0.4, tilt_at_loss=5.0)
    verdict_b_short = pe.grade_episode_verdict(rec_b_short, clean_proof)
    assert verdict_b_short["goal_reached"] is False
    assert verdict_b_short["success"] is False
    assert verdict_b_short["gpu_only_flag"] is False

    rec_b_short_noflag = make_rec(q_short_stop, cause=5, gpu_success=0.0, safe_stop=0.0)
    verdict_b_short_noflag = pe.grade_episode_verdict(rec_b_short_noflag, clean_proof)
    assert verdict_b_short_noflag["goal_reached"] is False
    assert verdict_b_short_noflag["success"] is False

    rec_b_stop_near = make_rec(q_at_goal, cause=5, gpu_success=0.0, safe_stop=1.0)
    assert pe.grade_episode_verdict(rec_b_stop_near, clean_proof)["success"] is False

    # (c) cause 5 with a native violation (or wafer drop / slip fail) -> NOT a success
    verdict_c_viol = pe.grade_episode_verdict(rec_a, viol_proof)
    assert verdict_c_viol["goal_reached"] is True
    assert verdict_c_viol["success"] is False
    assert verdict_c_viol["gpu_only_flag"] is False

    rec_c_drop = make_rec(q_at_goal, cause=5, gpu_success=0.0, drop=1.0)
    assert pe.grade_episode_verdict(rec_c_drop, clean_proof)["success"] is False

    rec_c_slip = make_rec(q_at_goal, cause=5, gpu_success=0.0, slip_fail=1.0)
    assert pe.grade_episode_verdict(rec_c_slip, clean_proof)["success"] is False

    # Baseline clean cause=1 episode reaching the goal -> success without gpu_only_flag
    rec_clean = make_rec(q_at_goal, cause=1, gpu_success=1.0, min_clear=2.5)
    verdict_clean = pe.grade_episode_verdict(rec_clean, clean_proof)
    assert verdict_clean["success"] is True
    assert verdict_clean["gpu_only_flag"] is False

    # Goal tolerances come directly from p4_spec (no duplicated literals)
    for g in range(5):
        spec_g = S.generation(g)
        assert pe.goal_tolerances(g) == (spec_g.goal_tol_deg, spec_g.goal_tol_mm)

    # Summary reports goal deliveries and vacuum-loss safe stops separately beside total success
    row_vac = {
        "env": 1,
        "source": "heldout-rnd-0001:fwd",
        "pair": "heldout-rnd-0001",
        "tool": "fork",
        "wafer": True,
        "vacuum": True,
        "vac_loss": True,
        "tilt_at_loss": 4.0,
        "steps": 1,
        "duration_s": 1.0,
        "gpu": {"success": 1.0, "cause": 1.0, "min_clear": 2.5, "tilt_at_loss": 4.0},
        **clean_proof,
        "goal_reached": False,
        "gpu_only_flag": False,
        "drop": False,
        "slip_fail": False,
        "success": True,
    }
    summ_both = pe.summary([row_a, row_vac])
    assert summ_both["success"] == 1.0
    assert summ_both["goal_deliveries"] == 1
    assert summ_both["goal_delivery_episodes"] == 1
    assert summ_both["vac_loss_safe_stops"] == 1
    assert summ_both["vac_loss_episodes"] == 1


def test_split_gate_excludes_test_only_and_separates_deliveries_and_safe_stops(tmp_path: Path):
    scripts_dir = str(PKG / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import p4_gate_split  # noqa: PLC0415

    def ep(k, pair, *, succ=1.0, t_loss=None, tilt=-1.0, safe_stop=0.0, cause=1.0):
        return {
            "k": k,
            "env": k,
            "pair": pair,
            "source": f"{pair}:fwd",
            "tool": "fork",
            "wafer": True,
            "t_loss": t_loss,
            "outcome": {
                "success": succ,
                "cause": cause,
                "violation": 0.0,
                "red": 0.0,
                "drop": 0.0,
                "slip_fail": 0.0,
                "min_clear": 2.5,
                "steps": 60.0,
                "tilt_at_loss": tilt,
                "safe_stop": safe_stop,
                "wafer_off": 0.0,
            },
        }

    for arm in ("policy", "control"):
        d = tmp_path / arm
        d.mkdir()
        eps = [
            ep(0, "heldout-rnd-0001", succ=1.0),
            ep(1, "heldout-rnd-0002", succ=1.0, t_loss=0.3, tilt=5.0, safe_stop=1.0),
            ep(2, "heldout-stored-0012", succ=0.0, cause=4.0),  # test-only band interlock
        ]
        (d / "episodes.json").write_text(json.dumps({"meta": {"gen": 4}, "episodes": eps}), encoding="utf-8")

    res = p4_gate_split.summarize(tmp_path, 4, 3, exclude_test_only=["heldout-stored-0012"])
    assert res["excluded_test_only"]["policy_episodes"] == 1
    assert res["policy"]["episodes"] == 2
    assert res["policy"]["goal_deliveries"] == 1
    assert res["policy"]["goal_delivery_episodes"] == 1
    assert res["policy"]["vac_loss_safe_stops"] == 1
    assert res["policy"]["vac_loss_episodes"] == 1
    assert res["policy_gated"]["gpu_success"] == 1.0
    assert res["paired"]["policy_only_fail"] == 0


def test_acceptance_report_matches_current_hashes():
    acc_path = PKG / "benchmarks" / "p4_framework_acceptance.json"
    assert acc_path.is_file()
    acc = json.loads(acc_path.read_text(encoding="utf-8"))
    h = current_twin_hashes(REPO)
    assert acc["geometry"] == h["geometry"]
    assert acc["plan_rules"] == h["plan_rules"]
    assert acc["smoke_runs"]["smoke_quickstart_fresh_clone"]["gate_passed"] is True
    repro = acc["gen2_reproduction"]["framework_repro_current"]
    assert repro["gate_passed"] is True
    assert repro["success"] == 1.0
    assert repro["collision"] == 0.0
    assert repro["drop"] == 0.0
    assert repro["gpu_only_flags"]["count"] == 4
    assert {e["pair"] for e in repro["gpu_only_flags"]["episodes"]} == {
        "heldout-stored-0036",
        "heldout-recipe-0001",
        "heldout-recipe-0005",
        "heldout-recipe-0021",
    }


def test_committed_gen4_export_loads_in_sw_orc():
    from mcore_isaac_rl.framework.export import (
        default_exported_policy_dir,
        register_exported_policy,
        verify_exported_policy,
    )
    from mcore_isaac_rl.framework.hashes import sha256_file

    exp_dir = default_exported_policy_dir("arm_transit/gen4/v1", pkg_root=PKG)
    mpath = exp_dir / "policy_export.json"
    wpath = exp_dir / "weights.npz"
    assert mpath.is_file(), f"Missing committed manifest: {mpath}"
    assert wpath.is_file(), f"Missing committed weights.npz: {wpath}"
    assert wpath.stat().st_size < 5 * 1024 * 1024

    man = json.loads(mpath.read_text(encoding="utf-8"))
    assert sha256_file(wpath) == man["weights_sha256"]

    ver = verify_exported_policy(exp_dir, repo_root=REPO)
    assert ver["ok"] is True
    assert ver["default_timing"] == "classic"
    assert ver["slot"] == "rl-policy"
    assert all(c["clamp_holds"] and c["slow_zone_clamp_holds"] for c in ver["checks"])

    # Default registration loads the committed gen4/v1 bundle with no external path argument
    from mcore_orc import timing

    model = register_exported_policy(pkg_root=PKG, repo_root=REPO)
    try:
        assert timing.DEFAULT == "classic"
        assert timing.get("rl-policy") is model
    finally:
        timing.unregister(model.name)


def test_model_cards_and_stores_use_durable_archive_paths():
    for mid in ("arm_transit/gen2/v1", "arm_transit/gen3/v1", "arm_transit/gen4/v1"):
        card, _ = resolve_model(mid, allow_prior_hash=True, verify_weights=False, pkg_root=PKG, repo_root=REPO)
        norm = card.weights_uri.replace("\\", "/")
        assert "orca/workspaces/" not in norm, f"{mid} still points into a worktree: {card.weights_uri}"
        assert not norm.startswith(".work/"), f"{mid} still points into .work/: {card.weights_uri}"
        assert "mcore-artifacts/isaac-rl/" in norm

    for sid in ("train_s266", "near_s1266", "heldout_gen3_s9266", "heldout_gen3_s29266", "heldout_gen4_s19266"):
        mpath = PKG / "data" / "arm_transit" / sid / "manifest.json"
        data = json.loads(mpath.read_text(encoding="utf-8"))
        for fname, meta in data["files"].items():
            ap = str(meta.get("archive_path", "")).replace("\\", "/")
            assert "mcore-artifacts/isaac-rl/data/arm_transit/" in ap, f"{sid}/{fname} missing archive_path"
            assert "orca/workspaces/" not in ap


def test_resolve_model_and_store_from_durable_archive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    h = current_twin_hashes(REPO)
    fake_pkg = tmp_path / "pkg"
    archive = tmp_path / "durable_archive"
    monkeypatch.setenv("MCORE_RL_ARTIFACTS_DIR", str(archive))

    # 1. Durable model resolution when weights_uri points to a missing host path (fallback to MCORE_RL_ARTIFACTS_DIR)
    archived_ckpt = archive / "models" / "arm_transit" / "gen4" / "v1" / "model_848.pt"
    archived_ckpt.parent.mkdir(parents=True, exist_ok=True)
    archived_ckpt.write_bytes(b"durable-gen4-weights")
    register_model(
        "arm_transit/gen4/v1",
        archived_ckpt,
        gate_results={"passed": True},
        training_gpu_hours=1.0,
        iterations=849,
        weights_uri=str(tmp_path / "nonexistent_host_path" / "model_848.pt"),
        want_hashes=h,
        pkg_root=fake_pkg,
        repo_root=REPO,
    )
    card, wpath = resolve_model("arm_transit/gen4/v1", want_hashes=h, pkg_root=fake_pkg, repo_root=REPO)
    assert wpath == archived_ckpt
    assert card.model_id == "arm_transit/gen4/v1"

    # 2. Durable store resolution when local data/*.jsonl is absent (fallback to archive_path & MCORE_RL_ARTIFACTS_DIR)
    local_dir = fake_pkg / "data" / "arm_transit" / "train_s266"
    local_dir.mkdir(parents=True, exist_ok=True)
    local_jsonl = local_dir / "train.jsonl"
    row = {"status": "ok", "geometry": h["geometry"], "plan_rules": h["plan_rules"]}
    local_jsonl.write_text(json.dumps(row) + "\n", encoding="utf-8")
    register_store("arm_transit", "train_s266", [local_jsonl], want_hashes=h, pkg_root=fake_pkg, repo_root=REPO)

    archived_jsonl = archive / "data" / "arm_transit" / "train_s266" / "train.jsonl"
    archived_jsonl.parent.mkdir(parents=True, exist_ok=True)
    archived_jsonl.write_bytes(local_jsonl.read_bytes())
    local_jsonl.unlink()  # simulate fresh clone without worktree .jsonl

    _, files = resolve_store("arm_transit", "train_s266", want_hashes=h, pkg_root=fake_pkg, repo_root=REPO)
    assert files == [archived_jsonl]
