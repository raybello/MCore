"""SW-ORC, the MCore cell orchestrator (Plane: MCORE-54). Headless engine on the cell PC.

Layers (design.md §3): devices (drivers + simulators) -> cell model and interlocks -> PackML engine and scheduler
-> twin (motion validation) -> API (REST + WebSocket). Real and simulated runs share every layer above the drivers.
"""
__version__ = "0.1.0"
