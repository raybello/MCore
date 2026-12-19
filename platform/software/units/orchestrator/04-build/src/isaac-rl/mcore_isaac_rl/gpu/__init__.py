"""GPU (torch + NVIDIA Warp) parts of the Phase 3 clearance evaluator and CMDP core (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Imported only on RBPC (``C:\\venvs\\mcore-isaac``): torch and warp are not dependencies of the package, so CI (numpy +
PyYAML) never imports this subpackage and the coverage gate counts the GPU-free code only. The numerical rules these
modules apply live in the GPU-free modules (``twin_rules``, ``surface_samples``, ``safety_spec``, ``cmdp_spec``) and
are unit-tested there; ``scripts/verify_p3_clearance.py`` checks this code against ``mcore_twin_native``.

Training aid only: the authoritative shield is ``mcore_orc.twin`` / ``mcore_twin_native`` (ADR-0025).
"""
