"""Unified CLI for the MCore RL training framework (``mcore-rl`` / ``python -m mcore_isaac_rl.cli``).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .framework.commissioning import blank_template, write_commissioning_outputs
from .framework.data_ops import band_store, near_store, plan_store, reprove_store, summarize_store
from .framework.doc_diagrams import sync_architecture_phase_status, write_all_diagrams
from .framework.doctor import doctor_passed, format_doctor_report, run_doctor
from .framework.export import export_checkpoint, verify_exported_policy
from .framework.hashes import current_twin_hashes
from .framework.lifecycle import (
    archive_model,
    promote_model,
    reproduce_model,
    rollback_model,
    validate_model_card,
    validate_registry,
)
from .framework.phase6_validator import check_scorecard_file, record_phase6_validation
from .framework.pipeline import (
    _stage_gate,
    _stage_publish,
    _stage_render,
    _stage_train,
    format_status,
    get_run_status,
    init_or_resume_run,
    list_runs,
    run_dir_for,
    run_pipeline,
)
from .framework.registries import list_models, list_stores, resolve_model, resolve_store
from .framework.runtime import EventLogger
from .framework.schema import load_experiment, render_model_schema_markdown, render_schema_markdown
from .framework.study import expand_sweep
from .sources import find_repo_root

PKG_ROOT = Path(__file__).resolve().parents[1]


class _FixedHelpFormatter(argparse.HelpFormatter):
    """Deterministic help formatter independent of terminal width and OS."""

    def __init__(self, prog: str) -> None:
        super().__init__(prog, width=128)


def build_parser() -> argparse.ArgumentParser:
    """Construct the ``mcore-rl`` CLI parser (also used to auto-generate CLI Reference docs)."""
    ap = argparse.ArgumentParser(
        prog="mcore-rl",
        description=(
            "MCore RL training framework: doctor, data stores, resumable training, "
            "gates, publishing, rendering, SW-ORC export, and pipelines."
        ),
        formatter_class=_FixedHelpFormatter,
    )
    sub = ap.add_subparsers(dest="command", required=True)
    _fc = {"formatter_class": _FixedHelpFormatter}

    # doctor
    p_doc = sub.add_parser(
        "doctor",
        help="Check venvs, lock hash, GPU, WSL native twin stamp, runner idle, disk, hashes, and vendor meshes.",
        **_fc,
    )
    p_doc.add_argument("--json", action="store_true", help="Print structured JSON instead of a human report.")
    p_doc.add_argument("--cpu-only", action="store_true", help="Run CPU/checkout checks only (skip GPU and WSL).")

    # data
    p_data = sub.add_parser(
        "data",
        help="Plan, filter, reprove, summarize, or inspect content-addressed stores (calls WSL safely).",
        **_fc,
    )
    dsub = p_data.add_subparsers(dest="data_cmd", required=True)

    p_plan = dsub.add_parser(
        "plan",
        help="Plan a training or held-out store in WSL using the verified native twin.",
        **_fc,
    )
    p_plan.add_argument("--task", default="arm_transit", help="Registered task name (default: arm_transit).")
    p_plan.add_argument("--store-id", required=True, help="Registry ID under data/<task>/<store-id>/.")
    p_plan.add_argument("--split", choices=["train", "heldout"], default="train", help="Dataset split.")
    p_plan.add_argument("--mode", choices=["plan", "gen0"], default="plan", help="Planning mode.")
    p_plan.add_argument("--n", type=int, default=1200, help="Number of pairs to draw.")
    p_plan.add_argument("--seed", type=int, default=266, help="Planning RNG seed.")
    p_plan.add_argument("--workers", type=int, default=2, help="WSL native twin workers (1..3).")
    p_plan.add_argument("--for-gen", type=int, default=None, help="Filter planned pairs for generation 1..4.")
    p_plan.add_argument("--no-stored", action="store_true", help="Held-out only: skip stored transit legs.")
    p_plan.add_argument("--no-recipe", action="store_true", help="Held-out only: skip recipe transit legs.")
    p_plan.add_argument("--band", action="store_true", help="Run shutter-band filtering after planning.")

    p_near = dsub.add_parser("near", help="Plan near-station training starts staying clear of a held-out store.", **_fc)
    p_near.add_argument("--task", default="arm_transit")
    p_near.add_argument("--store-id", required=True)
    p_near.add_argument("--heldout", type=Path, required=True, help="Held-out JSONL file to keep clear of.")
    p_near.add_argument("--seed", type=int, default=1266)
    p_near.add_argument("--per-anchor", type=int, default=6)
    p_near.add_argument("--workers", type=int, default=2)
    p_near.add_argument("--no-band", action="store_true", help="Skip shutter-band filter after planning.")

    p_band = dsub.add_parser("band", help="Apply shutter-band filtering in place on store JSONL files.", **_fc)
    p_band.add_argument("files", nargs="+", type=Path)

    p_rep = dsub.add_parser("reprove", help="Re-run the native interval proof in place on planned store files.", **_fc)
    p_rep.add_argument("files", nargs="+", type=Path)

    p_sum = dsub.add_parser("summary", help="Summarize store files (groups, CPU-hours, margins, hashes).", **_fc)
    p_sum.add_argument("files", nargs="+", type=Path)
    p_sum.add_argument("--json", type=Path, default=None, help="Optional output JSON path.")

    p_dlist = dsub.add_parser("list", help="List registered data stores and their twin hashes.", **_fc)
    p_dlist.add_argument("--task", default=None)

    p_dver = dsub.add_parser(
        "verify",
        help="Verify a registered store's manifest, file SHA-256, and row twin hashes.",
        **_fc,
    )
    p_dver.add_argument("--task", default="arm_transit")
    p_dver.add_argument("--store-id", required=True)

    # train
    p_tr = sub.add_parser("train", help="Run resumable chunked training for an experiment YAML.", **_fc)
    p_tr.add_argument("experiment", type=Path, help="Path to experiment YAML.")
    p_tr.add_argument("--run-id", default=None, help="Existing or new run ID.")
    p_tr.add_argument("--set", dest="overrides", action="append", default=[], help="Override key=value (repeatable).")

    # gate
    p_gate = sub.add_parser("gate", help="Run a GPU, native, or paired split gate.", **_fc)
    p_gate.add_argument("mode", choices=["gpu", "native", "split"], help="Gate mode.")
    p_gate.add_argument("experiment", type=Path, help="Path to experiment YAML.")
    p_gate.add_argument("--run-id", default=None)
    p_gate.add_argument("--ckpt", type=Path, default=None, help="Explicit checkpoint path (else run ckpt/parent).")
    p_gate.add_argument("--model", dest="model_id", default=None, help="Model registry ID to gate.")
    p_gate.add_argument("--set", dest="overrides", action="append", default=[])

    # publish
    p_pub = sub.add_parser(
        "publish",
        help="Publish a run summary into runs/p4/ and optionally register a model card.",
        **_fc,
    )
    p_pub.add_argument("experiment", type=Path)
    p_pub.add_argument("--run-id", required=True)
    p_pub.add_argument("--set", dest="overrides", action="append", default=[])

    # render
    p_ren = sub.add_parser("render", help="Regenerate Phase 4 plots, SVG diagrams, reports, and rollout GIFs.", **_fc)
    p_ren.add_argument("--cpu", action="store_true", help="Run CPU plots, SVG diagrams, and reports.")
    p_ren.add_argument("--gifs", action="store_true", help="Run rollout GIF renders.")

    # export
    p_exp = sub.add_parser(
        "export",
        help="Export a trained policy into SW-ORC's mcore_orc.timing rl-policy slot.",
        **_fc,
    )
    src_g = p_exp.add_mutually_exclusive_group(required=True)
    src_g.add_argument("--model", dest="model_id", default=None, help="Registered model ID (<task>/gen<N>/<version>).")
    src_g.add_argument("--ckpt", type=Path, default=None, help="Direct checkpoint path.")
    p_exp.add_argument("--out", type=Path, required=True, help="Output directory for policy_export.json + weights.npz.")
    p_exp.add_argument("--slot", default="rl-policy", help="SW-ORC timing slot name (never 'classic').")
    p_exp.add_argument("--verify", action="store_true", help="Register in mcore_orc.timing and verify clamp.")

    # status
    p_st = sub.add_parser(
        "status",
        help="Show stage status, iteration, ETA, and last metrics for a run or all runs.",
        **_fc,
    )
    p_st.add_argument("run_dir", nargs="?", type=Path, default=None, help="Run directory path.")
    p_st.add_argument("--task", default=None)
    p_st.add_argument("--experiment", default=None)
    p_st.add_argument("--run-id", default=None)
    p_st.add_argument("--all", action="store_true", help="List all framework runs.")
    p_st.add_argument("--json", action="store_true")

    # pipeline
    p_pipe = sub.add_parser("pipeline", help="Run or inspect the full stage-graph pipeline.", **_fc)
    psub = p_pipe.add_subparsers(dest="pipe_cmd", required=True)
    p_prun = psub.add_parser("run", help="Run an experiment end-to-end, resuming from the last finished stage.", **_fc)
    p_prun.add_argument("experiment", type=Path, help="Path to experiment YAML.")
    p_prun.add_argument("--run-id", default=None, help="Run ID (re-use to resume an interrupted run).")
    p_prun.add_argument("--from", dest="from_stage", default=None, help="Start at this stage.")
    p_prun.add_argument("--to", dest="to_stage", default=None, help="Stop after this stage.")
    p_prun.add_argument("--set", dest="overrides", action="append", default=[], help="Override key=value (repeatable).")

    # study
    p_study = sub.add_parser("study", help="Run a declarative parameter sweep YAML.", **_fc)
    p_study.add_argument("sweep", type=Path, help="Path to sweep YAML.")
    p_study.add_argument("--dry-run", action="store_true", help="Validate and list variants without running.")

    # models
    p_mod = sub.add_parser(
        "models",
        help="Inspect, validate, promote, roll back, or archive registered model cards.",
        **_fc,
    )
    p_mod.add_argument("--task", default=None, help="Filter by task when listing models.")
    p_mod.add_argument("--json", action="store_true", help="Print structured JSON.")
    msub = p_mod.add_subparsers(dest="models_cmd", required=False)

    p_mlist = msub.add_parser("list", help="List committed model cards and their lifecycle stages.", **_fc)
    p_mlist.add_argument("--task", default=None)
    p_mlist.add_argument("--json", action="store_true")

    p_mval = msub.add_parser(
        "validate",
        help="Validate model cards against model_manifest.schema.json, lineage, exports, and registry_state.json.",
        **_fc,
    )
    p_mval.add_argument("--task", default=None, help="Optional task filter.")
    p_mval.add_argument("--model", dest="model_id", default=None, help="Validate one model ID (<task>/gen<N>/<ver>).")
    p_mval.add_argument(
        "--verify-weights",
        action="store_true",
        help="Also verify raw .pt checkpoint SHA-256 on disk or in MCORE_RL_ARTIFACTS_DIR.",
    )
    p_mval.add_argument("--json", action="store_true", help="Print structured JSON.")

    p_mprom = msub.add_parser(
        "promote",
        help=(
            "Promote (staging -> candidate -> production) or retire a model card. "
            "Registry state only: never changes mcore_orc.timing.DEFAULT ('classic') or what SW-ORC runs."
        ),
        **_fc,
    )
    p_mprom.add_argument("model_id", help="Registered model ID (<task>/gen<N>/<version>).")
    p_mprom.add_argument(
        "--to",
        dest="target_stage",
        required=True,
        choices=["candidate", "production", "retired"],
        help="Target lifecycle stage (production requires verified Phase 6 scorecard).",
    )
    p_mprom.add_argument("--reason", default="", help="Audit reason appended to registry_state.json.")
    p_mprom.add_argument("--actor", default="operator", help="Actor name recorded in registry_state.json.")
    p_mprom.add_argument("--verify-weights", action="store_true", help="Also verify raw .pt checkpoint SHA-256.")

    p_mroll = msub.add_parser(
        "rollback",
        help=(
            "Roll back candidate or production to the previous model. Appends an entry to "
            "registry_state.json without rewriting history; never changes mcore_orc.timing.DEFAULT ('classic')."
        ),
        **_fc,
    )
    p_mroll.add_argument("--task", default="arm_transit", help="Registered task name (default: arm_transit).")
    p_mroll.add_argument(
        "--stage",
        required=True,
        choices=["candidate", "production"],
        help="Lifecycle stage pointer to roll back.",
    )
    p_mroll.add_argument("--to", dest="to_model_id", default=None, help="Explicit model ID to restore.")
    p_mroll.add_argument("--reason", default="", help="Audit reason appended to registry_state.json.")
    p_mroll.add_argument("--actor", default="operator", help="Actor name recorded in registry_state.json.")
    p_mroll.add_argument("--verify-weights", action="store_true", help="Also verify raw .pt checkpoint SHA-256.")

    p_march = msub.add_parser(
        "archive",
        help=(
            "Copy and SHA-256 verify a model checkpoint and optional run logs into MCORE_RL_ARTIFACTS_DIR. "
            "Never deletes files and stops with an error if a destination exists with a different SHA-256."
        ),
        **_fc,
    )
    p_march.add_argument("model_id", help="Registered model ID (<task>/gen<N>/<version>).")
    p_march.add_argument("--ckpt", type=Path, default=None, help="Explicit local checkpoint path to archive.")
    p_march.add_argument("--run-dir", type=Path, default=None, help="Optional run directory logs/configs to archive.")
    p_march.add_argument("--archive-root", type=Path, default=None, help="Override durable archive root.")
    p_march.add_argument(
        "--no-update-card",
        action="store_true",
        help="Do not update weights_uri in model_card.json after archiving.",
    )

    # reproduce
    p_repro = sub.add_parser(
        "reproduce",
        help=(
            "Verify (--verify-only, CI-safe) or rebuild (--execute, manual RBPC only; typical cost "
            "1.1-3.9 GPU-h train, ~0.8 GPU-h + ~2.0 WSL CPU-h split gate, up to ~60 CPU-h if re-planning stores) "
            "a registered model card from its manifest and check hashes."
        ),
        **_fc,
    )
    p_repro.add_argument("model_id", help="Registered model ID (<task>/gen<N>/<version>).")
    mode_g = p_repro.add_mutually_exclusive_group()
    mode_g.add_argument(
        "--verify-only",
        action="store_true",
        help="CPU-only CI verification of schema, hashes, lineage, stores, and deterministic export probe (default).",
    )
    mode_g.add_argument(
        "--execute",
        action="store_true",
        help="Manual RBPC command (refused in CI): re-run pipeline or export from manifest and check hashes.",
    )
    p_repro.add_argument(
        "--export-only",
        action="store_true",
        help="With --execute on RBPC: rebuild pure-NumPy export from archived .pt checkpoint and verify hashes.",
    )
    p_repro.add_argument(
        "--require-checkpoint",
        action="store_true",
        help="Fail --verify-only if the raw .pt checkpoint is not present on this host.",
    )
    p_repro.add_argument("--run-id", default=None, help="Optional run ID when executing full reproduction.")

    # validate (Phase 6 independent validation, MCORE-268)
    p_val = sub.add_parser(
        "validate",
        help=(
            "Phase 6 independent validation (MCORE-268): check or record schema-validated scorecards "
            "into model_card.json phase6_validation (never modifies stage or mcore_orc.timing.DEFAULT)."
        ),
        **_fc,
    )
    vsub = p_val.add_subparsers(dest="validate_cmd", required=True)

    p_vchk = vsub.add_parser(
        "check",
        help="CPU-only CI validation of a Phase 6 scorecard JSON against phase6_scorecard.schema.json.",
        **_fc,
    )
    p_vchk.add_argument("scorecard", type=Path, help="Path to Phase 6 scorecard JSON.")
    p_vchk.add_argument("--json", action="store_true", help="Print structured JSON.")

    p_vrec = vsub.add_parser(
        "record",
        help=(
            "Validate a Phase 6 scorecard and record phase6_validation on model_card.json. "
            "Leaves model stage unchanged and never modifies mcore_orc.timing.DEFAULT ('classic')."
        ),
        **_fc,
    )
    p_vrec.add_argument("model_id", help="Registered model ID (<task>/gen<N>/<version>).")
    p_vrec.add_argument("scorecard", type=Path, help="Path to Phase 6 scorecard JSON.")
    p_vrec.add_argument("--json", action="store_true", help="Print structured JSON.")

    # commission (Phase 7 sim-to-real commissioning protocol, MCORE-269)
    p_comm = sub.add_parser(
        "commission",
        help=(
            "Sim-to-real commissioning protocol for B601-DM + ARM-WEE (MCORE-269): generate measurement "
            "templates, analyze bench measurements (FLANGE_Z6, friction, backlash, latency, 10/25/50/100%% "
            "wafer speed ramps, vacuum leak-down), and emit calibrated mcore-rl DR overrides."
        ),
        **_fc,
    )
    csub = p_comm.add_subparsers(dest="commission_cmd", required=True)
    p_ctpl = csub.add_parser("template", help="Write a blank bench measurement JSON template.", **_fc)
    p_ctpl.add_argument("--out", type=Path, required=True, help="Output JSON template path.")
    p_cana = csub.add_parser(
        "analyze",
        help="Validate bench measurements and generate DR override YAML + report.",
        **_fc,
    )
    p_cana.add_argument("measurements", type=Path, help="Input bench measurements JSON or YAML.")
    p_cana.add_argument("--out-dr", type=Path, default=None, help="Output calibrated DR override YAML path.")
    p_cana.add_argument("--out-report", type=Path, default=None, help="Output Markdown commissioning report path.")
    p_cana.add_argument("--json", action="store_true", help="Print structured JSON result.")

    # docs
    p_docs = sub.add_parser(
        "docs",
        help="Generate live Config Reference, Model Manifest Reference, CLI Reference, and SVG diagrams.",
        **_fc,
    )
    d2sub = p_docs.add_subparsers(dest="docs_cmd", required=True)
    p_dgen = d2sub.add_parser(
        "generate",
        help="Regenerate config-reference.md, model-manifest-reference.md, cli-reference.md, and SVG diagrams.",
        **_fc,
    )
    p_dgen.add_argument("--out-dir", type=Path, default=None, help="Target docs/simulation/framework directory.")

    return ap


def _subparsers_map(parser: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return dict(action.choices)
    return {}


def render_cli_markdown(parser: argparse.ArgumentParser | None = None) -> str:
    """Render the CLI Reference Markdown directly from the ``mcore-rl`` argparse parser."""
    ap = build_parser() if parser is None else parser
    lines = [
        "---",
        "title: CLI reference",
        "description: Command-line subcommands and flags for mcore-rl, generated from the live parser.",
        "---",
        "",
        "# CLI reference (`mcore-rl`)",
        "",
        "<!-- Generated directly from mcore_isaac_rl.cli.build_parser() via `mcore-rl docs generate`. -->",
        "",
        "Run every RL training framework stage from a single command line.",
        "",
        "## Before you start",
        "",
        "Invoke as `mcore-rl <command>` (console script) or without installing into RBPC preset venvs via:",
        "",
        "```powershell",
        r"C:\venvs\mcore-isaac\Scripts\python.exe -m mcore_isaac_rl.cli <command>",
        "```",
        "",
        "## Top-level help",
        "",
        "```text",
        ap.format_help().rstrip(),
        "```",
        "",
    ]
    for name, sub in _subparsers_map(ap).items():
        lines.extend([
            f"## `mcore-rl {name}`",
            "",
            "```text",
            sub.format_help().rstrip(),
            "```",
            "",
        ])
        nested = _subparsers_map(sub)
        for sub_name, sub_p in nested.items():
            lines.extend([
                f"### `mcore-rl {name} {sub_name}`",
                "",
                "```text",
                sub_p.format_help().rstrip(),
                "```",
                "",
            ])
    lines.extend(["Continue to [Data stores](data-stores.md).", ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    root = find_repo_root()

    if args.command == "doctor":
        results = run_doctor(repo_root=root, pkg_root=PKG_ROOT, cpu_only=args.cpu_only)
        if args.json:
            print(json.dumps({"passed": doctor_passed(results), "checks": [r.to_dict() for r in results]}, indent=2))
        else:
            print(format_doctor_report(results))
        return 0 if doctor_passed(results) else 1

    if args.command == "data":
        if args.data_cmd == "plan":
            target, manifest = plan_store(
                task=args.task,
                store_id=args.store_id,
                split=args.split,
                mode=args.mode,
                n=args.n,
                seed=args.seed,
                workers=args.workers,
                for_gen=args.for_gen,
                no_stored=args.no_stored,
                no_recipe=args.no_recipe,
                apply_band=args.band,
                repo_root=root,
            )
            print(json.dumps({"file": str(target), "manifest": manifest.to_dict() if manifest else None}, indent=2))
            return 0
        if args.data_cmd == "near":
            target, manifest = near_store(
                task=args.task,
                store_id=args.store_id,
                heldout_file=args.heldout,
                seed=args.seed,
                per_anchor=args.per_anchor,
                workers=args.workers,
                apply_band=not args.no_band,
                repo_root=root,
            )
            print(json.dumps({"file": str(target), "manifest": manifest.to_dict() if manifest else None}, indent=2))
            return 0
        if args.data_cmd == "band":
            band_store(args.files, repo_root=root)
            return 0
        if args.data_cmd == "reprove":
            reprove_store(args.files, repo_root=root)
            return 0
        if args.data_cmd == "summary":
            res = summarize_store(args.files, json_out=args.json, repo_root=root)
            print(json.dumps(res, indent=2))
            return 0
        if args.data_cmd == "list":
            stores = [s.to_dict() for s in list_stores(args.task)]
            print(json.dumps({"current_hashes": current_twin_hashes(root), "stores": stores}, indent=2))
            return 0
        if args.data_cmd == "verify":
            sm, files = resolve_store(args.task, args.store_id, repo_root=root)
            print(json.dumps({"ok": True, "store": sm.to_dict(), "files": [str(f) for f in files]}, indent=2))
            return 0

    if args.command == "train":
        resolved = load_experiment(args.experiment, overrides=args.overrides, repo_root=root)
        rdir, manifest, _ = init_or_resume_run(resolved, run_id=args.run_id, repo_root=root)
        ev = EventLogger(rdir / "events.log")
        res = _stage_train(rdir, resolved, manifest, ev, PKG_ROOT, root)
        print(json.dumps({"run_dir": str(rdir), "train": res}, indent=2))
        return 0

    if args.command == "gate":
        resolved = load_experiment(args.experiment, overrides=args.overrides, repo_root=root)
        rdir, manifest, _ = init_or_resume_run(resolved, run_id=args.run_id, repo_root=root)
        ev = EventLogger(rdir / "events.log")
        ckpt = args.ckpt
        if args.model_id:
            allow_p = bool(resolved.get("allow_prior_parent_hash"))
            _, ckpt = resolve_model(args.model_id, allow_prior_hash=allow_p, repo_root=root)
        verdict = _stage_gate(rdir, resolved, manifest, ev, PKG_ROOT, root, ckpt_override=ckpt, mode_override=args.mode)
        print(json.dumps({"run_dir": str(rdir), "gate": verdict}, indent=2))
        return 0 if verdict["passed"] else 1

    if args.command == "publish":
        resolved = load_experiment(args.experiment, overrides=args.overrides, repo_root=root)
        resolved["publish"]["enabled"] = True
        rdir, manifest, _ = init_or_resume_run(resolved, run_id=args.run_id, repo_root=root)
        ev = EventLogger(rdir / "events.log")
        res = _stage_publish(rdir, resolved, manifest, ev, PKG_ROOT, root)
        print(json.dumps(res, indent=2))
        return 0

    if args.command == "render":
        if not args.cpu and not args.gifs:
            args.cpu = True
        resolved: dict[str, Any] = {"render": {"cpu": args.cpu, "gifs": args.gifs}}
        manifest = {"run_id": "render"}
        ev = EventLogger(root / ".work" / "render_events.log")
        res = _stage_render(root / ".work", resolved, manifest, ev, PKG_ROOT, root)
        print(json.dumps(res, indent=2))
        return 0

    if args.command == "export":
        ckpt = args.ckpt
        mid = args.model_id
        if mid:
            _, ckpt = resolve_model(mid, repo_root=root)
        if ckpt is None:
            raise FileNotFoundError(f"No checkpoint resolved for model={mid!r}")
        mpath = export_checkpoint(ckpt, args.out, model_id=mid, slot=args.slot, repo_root=root)
        out: dict[str, Any] = {"manifest": str(mpath)}
        if args.verify:
            out["verification"] = verify_exported_policy(args.out, repo_root=root)
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "status":
        if args.all:
            items = [get_run_status(d) for d in list_runs()]
            if args.json:
                print(json.dumps(items, indent=2))
            else:
                for st in items:
                    print(format_status(st))
                    print("-" * 40)
            return 0
        if args.run_dir:
            rdir = args.run_dir
        elif args.task and args.experiment and args.run_id:
            rdir = run_dir_for(args.task, args.experiment, args.run_id)
        else:
            runs = list_runs()
            if not runs:
                print("No framework runs found.")
                return 0
            rdir = runs[-1]
        st = get_run_status(rdir)
        print(json.dumps(st, indent=2) if args.json else format_status(st))
        return 0

    if args.command == "pipeline" and args.pipe_cmd == "run":
        res = run_pipeline(
            args.experiment,
            run_id=args.run_id,
            overrides=args.overrides,
            from_stage=args.from_stage,
            to_stage=args.to_stage,
            repo_root=root,
        )
        summary = {
            "run_dir": res["run_dir"],
            "run_id": res["run_id"],
            "stages": {k: v["status"] for k, v in res["stages"].items()},
        }
        print(json.dumps(summary, indent=2))
        return 0

    if args.command == "study":
        variants = expand_sweep(args.sweep)
        if args.dry_run:
            print(json.dumps([{"label": v["label"], "overrides": v["overrides"]} for v in variants], indent=2))
            return 0
        results = []
        for v in variants:
            out = run_pipeline(Path(v["base_experiment"]), overrides=v["overrides"], repo_root=root)
            results.append({"label": v["label"], "run_id": out["run_id"], "run_dir": out["run_dir"]})
        print(json.dumps(results, indent=2))
        return 0

    if args.command == "models":
        mcmd = getattr(args, "models_cmd", None)
        if mcmd in (None, "list"):
            cards = [c.to_dict() for c in list_models(args.task)]
            if args.json:
                print(json.dumps(cards, indent=2))
            else:
                for c in cards:
                    print(
                        f"{c['model_id']:24s} stage={c['stage']:10s} gen={c['generation']} "
                        f"geom={c['geometry']} rules={c['plan_rules']} ckpt={c['checkpoint_name']}"
                    )
            return 0
        if mcmd == "validate":
            if args.model_id:
                res = validate_model_card(
                    args.model_id,
                    verify_weights=args.verify_weights,
                    pkg_root=PKG_ROOT,
                    repo_root=root,
                )
            else:
                res = validate_registry(
                    args.task,
                    verify_weights=args.verify_weights,
                    pkg_root=PKG_ROOT,
                    repo_root=root,
                )
            print(json.dumps(res, indent=2))
            return 0 if res["ok"] else 1
        if mcmd == "promote":
            res = promote_model(
                args.model_id,
                args.target_stage,
                reason=args.reason,
                actor=args.actor,
                verify_weights=args.verify_weights,
                pkg_root=PKG_ROOT,
                repo_root=root,
            )
            print(json.dumps(res, indent=2))
            return 0
        if mcmd == "rollback":
            res = rollback_model(
                args.task,
                args.stage,
                to_model_id=args.to_model_id,
                reason=args.reason,
                actor=args.actor,
                verify_weights=args.verify_weights,
                pkg_root=PKG_ROOT,
                repo_root=root,
            )
            print(json.dumps(res, indent=2))
            return 0
        if mcmd == "archive":
            res = archive_model(
                args.model_id,
                checkpoint_path=args.ckpt,
                run_dir=args.run_dir,
                archive_root=args.archive_root,
                update_card_uri=not args.no_update_card,
                pkg_root=PKG_ROOT,
                repo_root=root,
            )
            print(json.dumps(res, indent=2))
            return 0

    if args.command == "reproduce":
        res = reproduce_model(
            args.model_id,
            execute=bool(args.execute),
            export_only=bool(args.export_only),
            require_checkpoint=bool(args.require_checkpoint),
            run_id=args.run_id,
            pkg_root=PKG_ROOT,
            repo_root=root,
        )
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1

    if args.command == "validate":
        if args.validate_cmd == "check":
            res = check_scorecard_file(args.scorecard)
            print(json.dumps(res, indent=2))
            return 0 if res["ok"] and res["passed"] else 1
        if args.validate_cmd == "record":
            res = record_phase6_validation(
                args.model_id,
                args.scorecard,
                pkg_root=PKG_ROOT,
                repo_root=root,
            )
            print(json.dumps(res, indent=2))
            return 0 if res["ok"] else 1

    if args.command == "commission":
        if args.commission_cmd == "template":
            tpl = blank_template()
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(tpl, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"template": str(args.out)}, indent=2))
            return 0
        if args.commission_cmd == "analyze":
            res = write_commissioning_outputs(
                args.measurements,
                out_dr=args.out_dr,
                out_report=args.out_report,
                repo_root=root,
            )
            print(json.dumps(res, indent=2))
            return 0 if res["passed"] else 1

    if args.command == "docs" and args.docs_cmd == "generate":
        target_dir = args.out_dir or (root / "docs" / "simulation" / "framework")
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "config-reference.md").write_text(render_schema_markdown(), encoding="utf-8")
        (target_dir / "model-manifest-reference.md").write_text(render_model_schema_markdown(), encoding="utf-8")
        (target_dir / "cli-reference.md").write_text(render_cli_markdown(ap), encoding="utf-8")
        svgs = write_all_diagrams(target_dir / "img")
        arch_updated = None
        if args.out_dir is None and (root / "docs" / "software" / "architecture.md").is_file():
            arch_updated = str(sync_architecture_phase_status(root))
        print(json.dumps({
            "config_reference": str(target_dir / "config-reference.md"),
            "model_manifest_reference": str(target_dir / "model-manifest-reference.md"),
            "cli_reference": str(target_dir / "cli-reference.md"),
            "diagrams": [str(p) for p in svgs],
            "architecture_phase_status": arch_updated,
        }, indent=2))
        return 0

    ap.error(f"Unhandled command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
