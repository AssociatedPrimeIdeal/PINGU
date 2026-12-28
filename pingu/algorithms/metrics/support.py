import numpy as np
import os
from pingu.runtime.tasks import TaskCancelled, check_cancelled, current_cancellation_token


def _ensure_mask4d(mask4d):
    mask4d = np.asarray(mask4d, dtype=bool)
    if mask4d.ndim == 3:
        mask4d = mask4d[..., np.newaxis]
    if mask4d.ndim != 4:
        raise ValueError(f"mask4d must be XYZ or XYZT, got {mask4d.shape}")
    return mask4d


def _ensure_flow5d(flow):
    flow = np.asarray(flow, dtype=np.float32)
    if flow.ndim != 5 or flow.shape[-1] != 3:
        raise ValueError(f"flow must be XYZTV, got {flow.shape}")
    return flow


class _PlaneProcessToken:
    def __init__(self, progress_path):
        self.path = f"{progress_path}.cancel" if progress_path else ""

    def check(self):
        if self.path and os.path.exists(self.path):
            raise TaskCancelled("Cancelled by user")


def _mark_plane_process_progress(progress_path):
    check_cancelled()
    if progress_path:
        fd = os.open(progress_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(fd, b"1\n")
        finally:
            os.close(fd)


def _wait_plane_processes(calculate, progress_path, total, progress_callback, *, stage="plane_metric"):
    if progress_callback is None and current_cancellation_token() is None:
        return calculate()
    import threading
    state = {"result": None, "error": None}
    def run():
        try:
            state["result"] = calculate()
        except BaseException as exc:
            state["error"] = exc
    runner = threading.Thread(target=run, name="pingu-plane-processes")
    runner.start()
    offset = completed = 0
    def emit_completion():
        nonlocal completed
        completed += 1
        if progress_callback is not None:
            progress_callback({"stage": stage, "current": completed, "total": total,
                "message": (f"Computed WSS phase {completed}/{total}" if stage == "wss" else
                    f"{'Sampled derived' if stage == 'plane_derived' else 'Calculated'} plane metrics ({completed}/{total})")})
    def update():
        nonlocal offset, completed
        with open(progress_path, "rb") as handle:
            handle.seek(offset)
            events = handle.readlines()
            offset = handle.tell()
        for _event in events:
            if completed < total:
                emit_completion()
    try:
        while runner.is_alive():
            check_cancelled()
            update()
            runner.join(timeout=0.05)
        check_cancelled()
        update()
        if state["error"] is not None:
            raise state["error"]
        while completed < total:
            emit_completion()
        return state["result"]
    except BaseException:
        open(f"{progress_path}.cancel", "ab").close()
        runner.join()
        raise
