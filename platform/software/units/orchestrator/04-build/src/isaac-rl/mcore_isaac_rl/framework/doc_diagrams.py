"""Generate deterministic SVG diagrams for the RL training framework MkDocs section.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Produces clean, self-contained SVG diagrams (no PNG diagrams per docs conventions)
directly from live framework constants (``DEFAULT_STAGES``, ``p4_spec.GATES``,
``mcore_orc.timing.DEFAULT`` / ``POLICY_SLOT``). Run via ``mcore-rl docs generate``
or ``scripts/p4_render_all.py --cpu``.
"""
from __future__ import annotations

import html
from pathlib import Path

from .. import p4_spec as S
from .schema import DEFAULT_STAGES

SVG_HEAD = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
    'role="img" aria-label="{title}">\n'
    "  <style>\n"
    "    text {{ font-family: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }}\n"
    "    .title {{ font-size: 15px; font-weight: 700; fill: #1e293b; }}\n"
    "    .sub {{ font-size: 11px; fill: #475569; }}\n"
    "    .lbl {{ font-size: 12px; font-weight: 600; fill: #0f172a; }}\n"
    "    .small {{ font-size: 10.5px; fill: #334155; }}\n"
    "    .mono {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; fill: #1e3a8a; }}\n"
    "    .box {{ fill: #f8fafc; stroke: #334155; stroke-width: 1.5; rx: 8; }}\n"
    "    .box-accent {{ fill: #eef2ff; stroke: #4f46e5; stroke-width: 1.8; rx: 8; }}\n"
    "    .box-safe {{ fill: #ecfdf5; stroke: #059669; stroke-width: 1.8; rx: 8; }}\n"
    "    .box-warn {{ fill: #fffbeb; stroke: #d97706; stroke-width: 1.8; rx: 8; }}\n"
    "    .arrow {{ stroke: #475569; stroke-width: 1.6; fill: none; marker-end: url(#ah); }}\n"
    "  </style>\n"
    "  <defs>\n"
    '    <marker id="ah" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">\n'
    '      <polygon points="0 0, 8 3, 0 6" fill="#475569" />\n'
    "    </marker>\n"
    "  </defs>\n"
    '  <rect width="{w}" height="{h}" fill="#ffffff" rx="10" />\n'
)


def _esc(s: str) -> str:
    return html.escape(s, quote=True)


def render_pipeline_svg() -> str:
    """SVG diagram of the resumable 7-stage ``mcore-rl pipeline run`` graph."""
    w, h = 920, 220
    stage_notes = {
        "doctor": ("Check host", "venvs, GPU, twin"),
        "data": ("WSL native", "plan & stamp"),
        "train": ("RBPC GPU", "chunked PPO"),
        "gate": ("GPU + WSL", "interval proof"),
        "publish": ("Registry", "card & runs/p4"),
        "render": ("CI / CPU", "plots & GIFs"),
        "export": ("SW-ORC", "rl-policy slot"),
    }
    out = [SVG_HEAD.format(w=w, h=h, title="mcore-rl resumable stage-graph pipeline")]
    out.append('  <text x="24" y="30" class="title">mcore-rl Pipeline Stage Graph (resumable via stages.json)</text>')
    out.append(
        '  <text x="24" y="48" class="sub">'
        "Every stage verifies checkout (geometry, plan_rules) hashes and refuses stale inputs.</text>"
    )

    bw, bh, gap = 108, 76, 20
    x0, y0 = 24, 72
    for idx, st in enumerate(DEFAULT_STAGES):
        x = x0 + idx * (bw + gap)
        cx = x + bw / 2
        cls = "box-safe" if st in ("doctor", "gate", "export") else "box-accent"
        n1, n2 = stage_notes.get(st, ("", ""))
        out.append(f'  <rect x="{x}" y="{y0}" width="{bw}" height="{bh}" class="{cls}" />')
        out.append(f'  <text x="{cx:.1f}" y="{y0 + 24}" text-anchor="middle" class="lbl">{idx + 1}. {_esc(st)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y0 + 44}" text-anchor="middle" class="small">{_esc(n1)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y0 + 60}" text-anchor="middle" class="mono">{_esc(n2)}</text>')
        if idx < len(DEFAULT_STAGES) - 1:
            ax1 = x + bw + 2
            ax2 = x + bw + gap - 2
            ay = y0 + bh / 2
            out.append(f'  <line x1="{ax1}" y1="{ay:.1f}" x2="{ax2}" y2="{ay:.1f}" class="arrow" />')

    out.append('  <rect x="24" y="168" width="872" height="34" class="box" />')
    out.append(
        '  <text x="460" y="189" text-anchor="middle" class="small">'
        "Run dir: runs/&lt;task&gt;/&lt;experiment&gt;/&lt;run-id&gt;/  |  "
        "config.resolved.yaml · manifest.json · stages.json · events.log · checkpoints/ · gate/"
        "</text>"
    )
    out.append("</svg>\n")
    return "\n".join(out)


def render_safety_boundary_svg() -> str:
    """SVG diagram of the ADR-0025 safety boundary and SW-ORC timing clamp."""
    w, h = 880, 260
    out = [SVG_HEAD.format(w=w, h=h, title="ADR-0025 RL safety boundary and SW-ORC timing clamp")]
    out.append('  <text x="24" y="30" class="title">ADR-0025 Safety Boundary: RL Policy as Timing Aid Only</text>')
    out.append(
        '  <text x="24" y="48" class="sub">'
        "SW-ORC twin and ELC-PWR / SAF-HAZ hardware interlocks stay sole safety authorities.</text>"
    )

    boxes = [
        (24, 74, 180, 96, "box-accent", "Exported RL Policy", "mcore-rl export",
         "slot: rl-policy (NumPy)", "opt-in; classic = default"),
        (234, 74, 190, 96, "box-safe", "Speed-Class Clamp", "mcore_orc.timing",
         "d = max(d_rl, d_classic)", "never faster than caps"),
        (454, 74, 190, 96, "box-safe", "Authoritative Twin", "mcore_twin_native",
         "SIM_EXCLUSIONS = ()", "whole-path check + fallback"),
        (674, 74, 182, 96, "box-warn", "Hardware Chain", "ELC-PWR / SAF-HAZ",
         "Cat 1 stop · door lock", "independent of SW-ORC"),
    ]
    for idx, (x, y, bw, bh, cls, t1, t2, t3, t4) in enumerate(boxes):
        out.append(f'  <rect x="{x}" y="{y}" width="{bw}" height="{bh}" class="{cls}" />')
        cx = x + bw / 2
        out.append(f'  <text x="{cx:.1f}" y="{y + 24}" text-anchor="middle" class="lbl">{_esc(t1)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 44}" text-anchor="middle" class="mono">{_esc(t2)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 64}" text-anchor="middle" class="small">{_esc(t3)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 82}" text-anchor="middle" class="small">{_esc(t4)}</text>')
        if idx < len(boxes) - 1:
            nx = boxes[idx + 1][0]
            ay = y + bh / 2
            out.append(f'  <line x1="{x + bw + 2}" y1="{ay:.1f}" x2="{nx - 2}" y2="{ay:.1f}" class="arrow" />')

    out.append('  <rect x="24" y="194" width="832" height="44" class="box" />')
    out.append(
        '  <text x="440" y="213" text-anchor="middle" class="lbl">'
        "Invariant: policy adjusts segment timing only — never alters path or bypasses twin/interlocks"
        "</text>"
    )
    out.append(
        '  <text x="440" y="230" text-anchor="middle" class="small">'
        "Stale (geometry, plan_rules) hash on policy_export.json is refused at registration time."
        "</text>"
    )
    out.append("</svg>\n")
    return "\n".join(out)


def render_gates_curriculum_svg() -> str:
    """SVG diagram of the Gen 0-4 curriculum exit bars read directly from ``p4_spec.GATES``."""
    w, h = 880, 230
    out = [SVG_HEAD.format(w=w, h=h, title="Gen 0 to Gen 4 curriculum gates from p4_spec")]
    out.append(
        '  <text x="24" y="30" class="title">'
        "Curriculum Generations and Native Exit Bars (live from p4_spec.py)</text>"
    )
    out.append(
        '  <text x="24" y="48" class="sub">'
        "Every generation requires 0 collisions and 0 drops under mcore_twin_native + 0.05 mm proof.</text>"
    )

    bw, bh, gap = 154, 114, 15
    x0, y0 = 24, 72
    for idx, g in enumerate(S.GENERATIONS):
        bar = S.GATES[g.gen]
        x = x0 + idx * (bw + gap)
        cls = "box-safe" if g.gen == 4 else "box-accent"
        mode_lbl = "residual 7D" if g.residual else "speed-only 1D"
        dr_lbl = "DR" if g.dr else "nominal"
        out.append(f'  <rect x="{x}" y="{y0}" width="{bw}" height="{bh}" class="{cls}" />')
        cx = x + bw / 2
        out.append(f'  <text x="{cx:.1f}" y="{y0 + 22}" text-anchor="middle" class="lbl">Gen {g.gen}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y0 + 39}" text-anchor="middle" class="small">{_esc(g.name[:22])}</text>')
        pct = f"&gt;= {bar['success'] * 100:.1f}% success"
        out.append(f'  <text x="{cx:.1f}" y="{y0 + 58}" text-anchor="middle" class="mono">{pct}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y0 + 75}" text-anchor="middle" class="small">0 coll · 0 drop</text>')
        out.append(
            f'  <text x="{cx:.1f}" y="{y0 + 93}" text-anchor="middle" class="small">'
            f"{_esc(mode_lbl)} · {dr_lbl}</text>"
        )
        ev_n = S.EVAL_EPISODES[g.gen]
        out.append(f'  <text x="{cx:.1f}" y="{y0 + 107}" text-anchor="middle" class="mono">eval={ev_n}</text>')
        if idx < len(S.GENERATIONS) - 1:
            ay = y0 + bh / 2
            x1, x2 = x + bw + 1, x + bw + gap - 1
            out.append(f'  <line x1="{x1}" y1="{ay:.1f}" x2="{x2}" y2="{ay:.1f}" class="arrow" />')

    out.append(
        '  <text x="24" y="210" class="small">'
        "Gen 4 exit additionally requires: both split gates passed, mean cycle &lt;= TOPP-RA, 0 policy-only failures."
        "</text>"
    )
    out.append("</svg>\n")
    return "\n".join(out)


def render_registries_svg() -> str:
    """SVG diagram of the Task, Data Store, and Model registries with hash provenance."""
    w, h = 880, 230
    out = [SVG_HEAD.format(w=w, h=h, title="mcore-rl Task, Data Store, and Model Registries")]
    out.append('  <text x="24" y="30" class="title">Registries and Content-Addressed Hash Provenance</text>')
    out.append(
        '  <text x="24" y="48" class="sub">'
        "No file paths in experiment YAMLs: tasks, stores, and parent models are referenced by registry ID.</text>"
    )

    cols = [
        (24, "box-accent", "Task Registry", "register_task(name, ...)",
         "arm_transit (MCoreArmTransit-v0)", "env · spec · gates · report"),
        (312, "box-safe", "Data Store Registry", "data/<task>/<store-id>/",
         "manifest.json + content_hash", "geometry & plan_rules stamped"),
        (600, "box-warn", "Model Registry", "models/<task>/gen<N>/<v>/",
         "model_card.json (committed)", "gate metrics · parent · sha256"),
    ]
    for x, cls, title, path_t, detail1, detail2 in cols:
        bw, bh = 256, 128
        y = 72
        cx = x + bw / 2
        out.append(f'  <rect x="{x}" y="{y}" width="{bw}" height="{bh}" class="{cls}" />')
        out.append(f'  <text x="{cx:.1f}" y="{y + 28}" text-anchor="middle" class="lbl">{_esc(title)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 52}" text-anchor="middle" class="mono">{_esc(path_t)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 80}" text-anchor="middle" class="small">{_esc(detail1)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 102}" text-anchor="middle" class="small">{_esc(detail2)}</text>')

    out.append('  <line x1="282" y1="136" x2="310" y2="136" class="arrow" />')
    out.append('  <line x1="570" y1="136" x2="598" y2="136" class="arrow" />')
    out.append("</svg>\n")
    return "\n".join(out)


def render_model_lifecycle_svg() -> str:
    """SVG diagram of Phase 5 model lifecycle, append-only promotion/rollback, and reproducibility."""
    w, h = 920, 275
    out = [SVG_HEAD.format(w=w, h=h, title="Model registry lifecycle, promotion guardrails, rollback, and reproduce")]
    out.append(
        '  <text x="24" y="30" class="title">'
        "Model Lifecycle, Append-Only Registry &amp; Reproducibility (MCORE-267)</text>"
    )
    out.append(
        '  <text x="24" y="48" class="sub">'
        "Validated against model_manifest.schema.json in CI; production is a registry state only "
        "(mcore_orc.timing.DEFAULT stays 'classic').</text>"
    )

    stages = [
        (24, 72, 190, 96, "box-accent", "1. staging", "mcore-rl publish",
         "schema + SHA-256 card", "archive copies .pt safely"),
        (254, 72, 200, 96, "box-safe", "2. candidate", "models promote --to candidate",
         "fresh twin hashes + P4 gate", "NumPy export + probe SHA"),
        (494, 72, 200, 96, "box-safe", "3. production", "models promote --to production",
         "requires Phase 6 scorecard", "registry state only (no switch)"),
        (734, 72, 162, 96, "box-warn", "retired", "models promote --to retired",
         "stale geometry / superseded", "kept for parent lineage"),
    ]
    for idx, (x, y, bw, bh, cls, t1, t2, t3, t4) in enumerate(stages):
        out.append(f'  <rect x="{x}" y="{y}" width="{bw}" height="{bh}" class="{cls}" />')
        cx = x + bw / 2
        out.append(f'  <text x="{cx:.1f}" y="{y + 24}" text-anchor="middle" class="lbl">{_esc(t1)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 44}" text-anchor="middle" class="mono">{_esc(t2)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 64}" text-anchor="middle" class="small">{_esc(t3)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 82}" text-anchor="middle" class="small">{_esc(t4)}</text>')
        if idx < 2:
            nx = stages[idx + 1][0]
            ay = y + bh / 2
            out.append(f'  <line x1="{x + bw + 2}" y1="{ay:.1f}" x2="{nx - 2}" y2="{ay:.1f}" class="arrow" />')

    # Rollback arrow underneath candidate <-> production
    out.append('  <path d="M 594 170 L 594 188 L 354 188 L 354 172" class="arrow" />')
    out.append(
        '  <text x="474" y="184" text-anchor="middle" class="mono">'
        "models rollback (appends to registry_state.json; never rewrites history)</text>"
    )

    out.append('  <rect x="24" y="204" width="872" height="52" class="box" />')
    out.append(
        '  <text x="460" y="224" text-anchor="middle" class="lbl">'
        "Verification &amp; Reproducibility: mcore-rl models validate  |  mcore-rl reproduce --verify-only (CI)  "
        "|  --execute (manual RBPC)</text>"
    )
    out.append(
        '  <text x="460" y="243" text-anchor="middle" class="small">'
        "Durable archive (MCORE_RL_ARTIFACTS_DIR) stores .pt/runs/stores; pure-NumPy weights.npz (&lt; 5 MB) "
        "committed for zero-PyTorch SW-ORC inference.</text>"
    )
    out.append("</svg>\n")
    return "\n".join(out)


def render_phase6_validation_svg() -> str:
    """SVG diagram of the zero-trust Phase 6 independent validation harness and C++ parity flow (MCORE-268)."""
    w, h = 920, 270
    out = [SVG_HEAD.format(w=w, h=h, title="Phase 6 independent validation harness and C++ twin parity")]
    out.append(
        '  <text x="24" y="30" class="title">'
        "Phase 6 Independent Validation Harness (Zero-Trust · Decoupled from Training Reward)</text>"
    )
    out.append(
        '  <text x="24" y="48" class="sub">'
        "Loads pure-NumPy weights.npz only (no rsl_rl / p4_train / cmdp_spec); AST-verified in CI.</text>"
    )

    cols = [
        (24, 74, 195, 102, "box-accent", "1. Pure-NumPy Export", "weights.npz + json",
         "arm_transit/gen4/v1", "0 training reward imports"),
        (247, 74, 205, 102, "box-accent", "2. Reward-Free PhysX", "p6_rollout.py (GPU)",
         "Canonical + 10k MC", "1-to-1 paired TOPP-RA"),
        (480, 74, 205, 102, "box-safe", "3. Option A C++ Parity", "mcore_twin_native (WSL)",
         "100% 20Hz + 240Hz proof", "0 coll, 0 drop, 0 breach"),
        (713, 74, 183, 102, "box-safe", "4. Schema Scorecard", "phase6_scorecard.schema",
         "validate record -> card", "DEFAULT stays 'classic'"),
    ]
    for idx, (x, y, bw, bh, cls, t1, t2, t3, t4) in enumerate(cols):
        out.append(f'  <rect x="{x}" y="{y}" width="{bw}" height="{bh}" class="{cls}" />')
        cx = x + bw / 2
        out.append(f'  <text x="{cx:.1f}" y="{y + 24}" text-anchor="middle" class="lbl">{_esc(t1)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 44}" text-anchor="middle" class="mono">{_esc(t2)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 66}" text-anchor="middle" class="small">{_esc(t3)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 84}" text-anchor="middle" class="small">{_esc(t4)}</text>')
        if idx < len(cols) - 1:
            nx = cols[idx + 1][0]
            ay = y + bh / 2
            out.append(f'  <line x1="{x + bw + 2}" y1="{ay:.1f}" x2="{nx - 2}" y2="{ay:.1f}" class="arrow" />')

    out.append('  <rect x="24" y="196" width="872" height="54" class="box" />')
    out.append(
        '  <text x="460" y="217" text-anchor="middle" class="lbl">'
        "10,000-Episode Stress Stratification (Fresh Unseen Seed + Canonical Suite)</text>"
    )
    out.append(
        '  <text x="460" y="237" text-anchor="middle" class="small">'
        "6,000 full-DR · 1,500 mu_s=0.12 · 1,000 combined extreme corners · "
        "750 mid-transit vac-loss (feasible vs vac_limit) · 750 door Cat 1 + closing shutter</text>"
    )
    out.append("</svg>\n")
    return "\n".join(out)


def render_runtime_shield_svg() -> str:
    """SVG diagram of the Phase 7 deterministic runtime safety shield decision flow (MCORE-269)."""
    w, h = 940, 320
    out = [SVG_HEAD.format(w=w, h=h, title="Phase 7 deterministic runtime safety shield decision flow")]
    out.append(
        '  <text x="24" y="30" class="title">'
        "Deterministic Runtime Safety Shield Decision Flow (MCORE-269 · Pure-NumPy)</text>"
    )
    out.append(
        '  <text x="24" y="48" class="sub">'
        "Software verifier only (NOT an IEC/UL 61010-1 safety function); "
        "ELC-PWR / SAF-HAZ / ICD-09 stay independent.</text>"
    )

    # Row 1: Loader -> Policy Query -> Shield Verifier -> PASS
    boxes = [
        (24, 72, 190, 94, "box-accent", "1. Opt-In Registry", "policy_loader.py",
         "model_card + registry_state", "SHA-256 · v5/cert · stage"),
        (244, 72, 195, 94, "box-accent", "2. Pure-NumPy Query", "mcore-rl-numpy-mlp-v1",
         "p99 &lt; 1 ms CPU · timeout", "finite · d_pol &gt;= d_classic"),
        (469, 72, 225, 94, "box-safe", "3. Runtime Shield", "mcore_orc.shield",
         "twin/native · v5 11 deg · sigma", "vel/acc/jerk · tilt · fric cone"),
        (724, 72, 192, 94, "box-safe", "PASS -> ARM-INT", "timing = rl-policy",
         "verified segment durations", "logged + SW-UI telemetry"),
    ]
    for idx, (x, y, bw, bh, cls, t1, t2, t3, t4) in enumerate(boxes):
        out.append(f'  <rect x="{x}" y="{y}" width="{bw}" height="{bh}" class="{cls}" />')
        cx = x + bw / 2
        out.append(f'  <text x="{cx:.1f}" y="{y + 23}" text-anchor="middle" class="lbl">{_esc(t1)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 42}" text-anchor="middle" class="mono">{_esc(t2)}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 62}" text-anchor="middle" class="small">{t3}</text>')
        out.append(f'  <text x="{cx:.1f}" y="{y + 80}" text-anchor="middle" class="small">{t4}</text>')
        if idx < len(boxes) - 1:
            nx = boxes[idx + 1][0]
            ay = y + bh / 2
            out.append(f'  <line x1="{x + bw + 2}" y1="{ay:.1f}" x2="{nx - 2}" y2="{ay:.1f}" class="arrow" />')

    # Reject branch down to Classic Verifier -> Fallback or Cat 1 Safe Hold
    out.append('  <path d="M 581 166 L 581 200" class="arrow" />')
    out.append('  <text x="592" y="187" class="mono">any rejection / hash / timeout</text>')

    # Classic Verifier box
    out.append('  <rect x="24" y="202" width="290" height="76" class="box-warn" />')
    out.append('  <text x="169" y="224" text-anchor="middle" class="lbl">4. Hardware Safety Chain (Independent)</text>')
    out.append('  <text x="169" y="243" text-anchor="middle" class="mono">ELC-PWR · SAF-HAZ · Pilz PNOZmulti 2</text>')
    out.append(
        '  <text x="169" y="262" text-anchor="middle" class="small">'
        "K1/K2 MAIN · K5 Cat 1 · K3/K4 WET · non-overridable</text>"
    )

    out.append('  <rect x="344" y="202" width="275" height="76" class="box-warn" />')
    out.append('  <text x="481.5" y="224" text-anchor="middle" class="lbl">Fallback: Verify Classic Plan</text>')
    out.append('  <text x="481.5" y="243" text-anchor="middle" class="mono">timing = classic (DEFAULT)</text>')
    out.append(
        '  <text x="481.5" y="262" text-anchor="middle" class="small">'
        "If classic OK -&gt; FALLBACK (logged reason)</text>"
    )

    out.append('  <line x1="621" y1="240" x2="652" y2="240" class="arrow" />')
    out.append('  <rect x="654" y="202" width="262" height="76" class="box-warn" />')
    out.append('  <text x="785" y="224" text-anchor="middle" class="lbl">Classic Fails -&gt; Cat 1 Safe Hold</text>')
    out.append('  <text x="785" y="243" text-anchor="middle" class="mono">SHIELD_HOLD + PackML Held</text>')
    out.append(
        '  <text x="785" y="262" text-anchor="middle" class="small">'
        "arm.stop() · alarm raised · zero motion</text>"
    )

    out.append(
        '  <text x="470" y="302" text-anchor="middle" class="small">'
        "Candidate models (gen4/v1) run in sim/dry-run only behind explicit opt-in; "
        "real hardware requires stage=production.</text>"
    )
    out.append("</svg>\n")
    return "\n".join(out)


def write_all_diagrams(out_dir: Path) -> list[Path]:
    """Write all framework SVG diagrams into ``out_dir`` and return their paths."""
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    items = {
        "pipeline-stages.svg": render_pipeline_svg(),
        "safety-boundary.svg": render_safety_boundary_svg(),
        "curriculum-gates.svg": render_gates_curriculum_svg(),
        "registries-provenance.svg": render_registries_svg(),
        "model-lifecycle.svg": render_model_lifecycle_svg(),
        "phase6-validation.svg": render_phase6_validation_svg(),
        "runtime-safety-shield.svg": render_runtime_shield_svg(),
    }
    written: list[Path] = []
    for name, content in items.items():
        p = dest / name
        p.write_text(content, encoding="utf-8")
        written.append(p)
    return written


PHASE_STATUS_BEGIN = "<!-- BEGIN ISAAC_PHASE_STATUS -->"
PHASE_STATUS_END = "<!-- END ISAAC_PHASE_STATUS -->"


def render_isaac_phase_status_markdown(repo_root: Path) -> str:
    """Generate the Isaac Sim & RL phase status table for ``docs/software/architecture.md`` (docs rec #3).

    Reads ``mcore_isaac_rl.manifest.PHASE_ROADMAP`` and checks live committed evidence files under
    ``isaac-rl/benchmarks/``, ``isaac-rl/runs/p4/``, and ``isaac-rl/models/``.
    """
    import json

    from ..manifest import PHASE_ROADMAP

    rl_rel = "platform/software/units/orchestrator/04-build/src/isaac-rl"
    rl_dir = repo_root / rl_rel
    doc_prefix = "../../" + rl_rel + "/"

    evidence_map: dict[str, tuple[str, str]] = {
        "P0": ("benchmarks/p0_rbpc_baseline.md", "p0_rbpc_baseline.md"),
        "P1": ("benchmarks/p1_fk_parity.md", "p1_fk_parity.md"),
        "P2": ("benchmarks/p2_physics_validation.md", "p2_physics_validation.md"),
        "P2b": ("benchmarks/p2b_cameras.md", "p2b_cameras.md"),
        "P3": ("benchmarks/p3_clearance_parity.md", "p3_clearance_parity.md"),
        "P4": ("benchmarks/p4_gates.md", "p4_gates.md"),
        "P5": ("mcore_isaac_rl/framework/model_manifest.schema.json", "model_manifest.schema.json"),
        "P6": ("benchmarks/p6_validation_gen4_v1.md", "p6_validation_gen4_v1.md"),
        "P7": ("benchmarks/p7_shield_validation.md", "p7_shield_validation.md"),
    }

    lines = [
        "### 1.2 Isaac Sim & RL phase status",
        "",
        "Generated from `mcore_isaac_rl.manifest.PHASE_ROADMAP` and live committed evidence "
        "by `mcore-rl docs generate` (never hand-edited).",
        "",
        "| Phase | Plane | Scope | Status | Latest evidence |",
        "|---|---|---|---|---|",
    ]
    for spec in PHASE_ROADMAP:
        plane_md = f"[{spec.plane_id}]({spec.plane_url})"
        ev_info = evidence_map.get(spec.phase)
        if ev_info is not None and (rl_dir / ev_info[0]).is_file():
            ev_rel, ev_lbl = ev_info
            ev_md = f"[`{ev_lbl}`]({doc_prefix}{ev_rel})"
            if spec.phase == "P4":
                gates_j = rl_dir / "benchmarks" / "p4_gates.json"
                passed = []
                if gates_j.is_file():
                    data = json.loads(gates_j.read_text(encoding="utf-8"))
                    passed = [f"Gen {r['gen']}" for r in data.get("gates", []) if r.get("status") == "PASS"]
                status = (
                    f"in progress ({', '.join(passed)} passed; `mcore-rl` framework ready)"
                    if passed
                    else "in progress (`mcore-rl` framework)"
                )
            elif spec.phase == "P5":
                status = "verified (schema, promotion/rollback CLI, archive & reproduce)"
            elif spec.phase == "P6":
                status = "verified (independent 10k MC stress suite, Option A C++ parity & scorecard)"
            elif spec.phase == "P7":
                status = "verified (deterministic runtime shield, pure-NumPy SW-ORC/SW-UI & commissioning)"
            else:
                status = "verified"
        else:
            status = "planned (04-build)"
            ev_md = "–"
        lines.append(f"| **{spec.phase}** | {plane_md} | {spec.title} | {status} | {ev_md} |")
    return "\n".join(lines)


def sync_architecture_phase_status(repo_root: Path) -> Path:
    """Replace the marked ``ISAAC_PHASE_STATUS`` block inside ``docs/software/architecture.md``."""
    arch = repo_root / "docs" / "software" / "architecture.md"
    text = arch.read_text(encoding="utf-8")
    if PHASE_STATUS_BEGIN not in text or PHASE_STATUS_END not in text:
        raise ValueError(f"{arch}: missing {PHASE_STATUS_BEGIN} / {PHASE_STATUS_END} markers")
    start = text.index(PHASE_STATUS_BEGIN) + len(PHASE_STATUS_BEGIN)
    end = text.index(PHASE_STATUS_END)
    block = "\n" + render_isaac_phase_status_markdown(repo_root) + "\n"
    updated = text[:start] + block + text[end:]
    arch.write_text(updated, encoding="utf-8")
    return arch
