__all__ = [
    "PINGUConfig",
    "build_workspace",
    "run_batch",
    "run_case",
    "launch_gui",
]

__version__ = "0.0.1"


def __getattr__(name):
    if name in {"PINGUConfig", "build_workspace", "run_batch", "run_case"}:
        from .api import PINGUConfig, build_workspace, run_batch, run_case

        return {
            "PINGUConfig": PINGUConfig,
            "build_workspace": build_workspace,
            "run_batch": run_batch,
            "run_case": run_case,
        }[name]
    if name == "launch_gui":
        from .ui.launcher import launch_gui

        return launch_gui
    raise AttributeError(f"module 'pingu' has no attribute {name!r}")
