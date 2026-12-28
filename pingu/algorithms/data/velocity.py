import os
import numpy as np
import sys
from concurrent.futures import ThreadPoolExecutor
from pingu.runtime.tasks import check_cancelled, current_cancellation_token, report_progress


def _venc3(value):
    result = np.asarray(value, dtype=np.float32).reshape(-1)
    if result.size == 1:
        result = np.repeat(result, 3)
    if result.size != 3 or not np.all(np.isfinite(result)) or np.any(result <= 0):
        raise ValueError("VENC must contain one or three positive finite values")
    return result.reshape(1, 3)


def _setting(name, default, minimum, maximum):
    try:
        return max(minimum, min(maximum, int(os.environ.get(name, default))))
    except (TypeError, ValueError):
        return default


def _rows(count, operation):
    check_cancelled()
    chunk = _setting("PINGU_POINTWISE_BLOCK_ROWS", 262144, 4096, 1048576)
    workers = min(_setting("PINGU_POINTWISE_WORKERS", 8, 1, 32), os.cpu_count() or 1)
    token = current_cancellation_token()

    def apply(bounds):
        if token is not None:
            token.check()
        operation(*bounds)
        if token is not None:
            token.check()

    bounds = [(start, min(start + chunk, count)) for start in range(0, count, chunk)]
    if count < 4 * chunk or workers == 1:
        for bound in bounds:
            apply(bound)
    else:
        with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="pingu-pointwise") as pool:
            for _ in pool.map(apply, bounds):
                check_cancelled()
    check_cancelled()


def wrapped_phase_from_flow(flow, venc):
    array = np.asarray(flow)
    if array.shape[-1:] != (3,):
        raise ValueError("flow must end in three velocity components")
    field = array.reshape(-1, 3)
    denominator = np.maximum(_venc3(venc), 1e-6)
    out = np.empty(field.shape, dtype=np.float32)

    def block(a, b):
        out[a:b] = np.angle(np.exp(1j * field[a:b] * np.pi / denominator)).astype(np.float32)

    _rows(len(field), block)
    return out.reshape(array.shape)


def synthetic_complex_from_mag_flow(mag, flow, venc):
    array = np.asarray(flow)
    field = array.reshape(-1, 3)
    ref = np.asarray(mag, dtype=np.float32).reshape(-1)
    if len(ref) != len(field):
        raise ValueError("magnitude and flow shapes do not match")
    denominator = _venc3(venc)
    out = np.empty((len(field), 4), dtype=np.complex64)

    def block(a, b):
        out[a:b, 0] = ref[a:b].astype(np.complex64)
        phase = np.pi * field[a:b] / denominator
        out[a:b, 1:4] = ref[a:b, None] * np.exp(1j * phase)

    _rows(len(field), block)
    return out.reshape(array.shape[:-1] + (4,))


def apply_complex_correction(array, correction):
    result = np.asarray(array, dtype=np.complex64).copy()
    corr = np.asarray(correction, dtype=np.float32)
    if corr.shape != result.shape[:-1] + (3,):
        check_cancelled()
        result[..., 1:4] *= np.exp(-1j * corr)
        check_cancelled()
        return result
    field = result.reshape(-1, 4)
    values = corr.reshape(-1, 3)

    def block(a, b):
        field[a:b, 1:4] *= np.exp(-1j * values[a:b])

    _rows(len(field), block)
    return result


def phase_from_complex_encodings(reference, encoded):
    ref = np.asarray(reference)
    flow = np.asarray(encoded)
    if flow.shape != ref.shape + (3,):
        raise ValueError("Three complex encodings must share the reference grid")
    flat_reference = ref.reshape(-1)
    flat_flow = flow.reshape(-1, 3)
    result = np.empty(flat_flow.shape, dtype=np.float32)

    def block(start, end):
        result[start:end] = np.angle(flat_flow[start:end] * np.conj(flat_reference[start:end, None]))

    _rows(len(flat_reference), block)
    return result.reshape(flow.shape)


def velocity_from_complex(array, venc):
    source = np.asarray(array)
    if source.shape[-1:] != (4,):
        raise ValueError("complex flow input must have four components")
    field = source.reshape(-1, 4)
    numerator = _venc3(venc)
    out = np.empty((len(field), 3), dtype=np.float32)

    def block(a, b):
        phase = np.angle(field[a:b, 1:4] * np.conj(field[a:b, 0:1]))
        out[a:b] = (phase / np.pi) * numerator

    _rows(len(field), block)
    return out.reshape(source.shape[:-1] + (3,))


def _cuda():
    if sys.platform == "win32":
        try:
            import torch
        except ImportError:
            pass
    import cupy as cp
    if cp.cuda.runtime.getDeviceCount() < 1:
        raise RuntimeError("CUDA device unavailable")
    return cp


def _coerce_venc_array(group, *fallback_scopes):
    from .h5_index import _coerce_h5_numeric_array, _read_h5_value_from_scopes
    venc_value = _read_h5_value_from_scopes((group, *fallback_scopes), "VENC")
    if venc_value is not None:
        arr = _coerce_h5_numeric_array(venc_value, np.array([150.0, 150.0, 150.0], dtype=float))
        if arr.size == 1:
            return np.full(3, float(arr[0]), dtype=float)
        return np.asarray(arr, dtype=float)
    return np.array([150.0, 150.0, 150.0], dtype=float)


def _split_dual_venc_triplets(venc):
    venc = np.asarray(venc, dtype=np.float32).reshape(-1)
    if venc.size != 6:
        raise ValueError(f"dual-venc Nv=7 expects 6 venc entries, got {venc.shape}")
    if not np.all(np.isfinite(venc)) or np.any(venc <= 0.0):
        raise ValueError(f"dual-venc Nv=7 expects positive finite venc entries, got {venc.tolist()}")

    first = np.asarray(venc[:3], dtype=np.float32)
    second = np.asarray(venc[3:6], dtype=np.float32)
    equal = np.isclose(first, second, rtol=1e-5, atol=1e-6)
    first_is_low = bool(np.all((first < second) | equal) and np.any(first < second))
    second_is_low = bool(np.all((second < first) | equal) and np.any(second < first))
    if first_is_low:
        return first, second, 0, 1
    if second_is_low:
        return second, first, 1, 0
    raise ValueError(
        "dual-venc Nv=7 cannot determine low/high groups from VENC triplets: "
        f"first={first.tolist()}, second={second.tolist()}"
    )


def _coerce_dual_venc_mode(value):
    token = str(value or "dv").strip().lower().replace("_", "-").replace(" ", "-")
    aliases = {
        "lv": "lv",
        "low": "lv",
        "low-venc": "lv",
        "hv": "hv",
        "high": "hv",
        "high-venc": "hv",
        "dv": "dv",
        "dual": "dv",
        "dual-venc": "dv",
    }
    mode = aliases.get(token)
    if mode is None:
        raise ValueError(f"dual_venc_mode must be one of 'lv', 'hv', or 'dv', got {value!r}")
    return mode


def _dual_venc_triplet_ratio(lv, hv):
    lv = np.asarray(lv, dtype=np.float32)
    hv = np.asarray(hv, dtype=np.float32)
    return np.divide(
        hv,
        np.clip(lv, 1e-12, None),
        out=np.ones_like(hv, dtype=np.float32),
        where=np.abs(lv) > 1e-12,
    ).astype(np.float32)


def _odv_grid(lv, hv):
    units = np.rint(np.stack((lv, hv)) * 1000).astype(np.int64)
    if np.any(units <= 0) or not np.allclose(units / 1000, [lv, hv], atol=1e-7, rtol=1e-7):
        raise ValueError("ODV requires VENC values representable to 0.001 cm/s")
    common = np.gcd(*units)
    step, count = units // common
    inverse = [pow(int(s), -1, int(n)) for s, n in zip(step, count)]
    return np.array([2 * common / 1000, inverse, count], dtype=np.float64)


def _dual_venc_correct_alias(low, high, period, grid, xp):
    delta = high.astype(xp.float64) - low
    if grid is None:
        turns = xp.rint(delta / period)
    else:
        spacing, inverse, count = grid
        nearest = xp.rint(delta / spacing)
        turns = (nearest * inverse) % count
        turns -= count * xp.floor((turns + low / period) / count + 0.5)
    return (low + period * turns).astype(xp.float32)


def _fusion_blocks(low, high, period, grid, xp, chunk_bytes):
    row_bytes = int(np.prod(low.shape[1:])) * low.itemsize
    if xp is not np and chunk_bytes < row_bytes:
        raise RuntimeError("Insufficient free CUDA memory for dual-VENC reconstruction")
    rows = max(1, chunk_bytes // max(row_bytes, 1))
    result = np.empty_like(low, order="K")
    period = xp.asarray(period)
    if grid is not None:
        grid = xp.asarray(grid)
    for first in range(0, low.shape[0], rows):
        check_cancelled()
        last = min(first + rows, low.shape[0])
        block = slice(first, last)
        fused = _dual_venc_correct_alias(xp.asarray(low[block]), xp.asarray(high[block]), period, grid, xp)
        result[block] = fused if xp is np else xp.asnumpy(fused)
        report_progress({"stage": "dual_venc", "current": last, "total": low.shape[0],
                         "message": "Reconstructing dual-VENC velocity"})
    return result


def reconstruct_dual_venc_cuda(low, high, period, grid, *, chunk_bytes=32 * 1024**2):
    cp = _cuda()
    free, _ = cp.cuda.runtime.memGetInfo()
    with cp.cuda.Stream(non_blocking=True):
        return _fusion_blocks(low, high, period, grid, cp, min(chunk_bytes, int(free) // 24))


def _temporal_difference(result, low, lv, preserve_lv):
    frames = result.shape[3]
    if frames < 2:
        return
    for iteration in range(2):
        for component, venc in enumerate(lv):
            previous = result[..., -1, component].copy()
            for t in range(frames):
                check_cancelled()
                dest = result[..., t, component]
                frame = dest.copy()
                candidates = np.abs(frame - previous) > venc
                previous = frame
                if preserve_lv is not None:
                    candidates &= ~preserve_lv[..., t]
                if not candidates.any():
                    continue
                indices = np.nonzero(candidates)
                windows = np.lib.stride_tricks.sliding_window_view(
                    np.pad(frame, 1, mode="symmetric"), (3, 3, 3))
                for start in range(0, len(indices[0]), 65536):
                    check_cancelled()
                    where = tuple(axis[start:start + 65536] for axis in indices)
                    neighbors = np.delete(windows[where].reshape(-1, 27), 13, axis=1)
                    median = np.median(neighbors, axis=1, overwrite_input=True)
                    base = low[..., t, component][where]
                    turns = np.rint((median.astype(np.float64) - base) / (2 * venc))
                    dest[where] = np.where(np.isfinite(turns), base + 2 * venc * turns, frame[where])
            report_progress({"stage": "dual_venc_temporal_difference", "current": 3 * iteration + component + 1,
                             "total": 6, "message": "Correcting dual-VENC temporal jumps"})


def _dual_alias_shift_unique_values(result, low, period):
    shifts = set()
    for component, step in enumerate(period):
        for first in range(0, len(low), 16):
            check_cancelled()
            block = slice(first, first + 16)
            delta = result[block, ..., component] - low[block, ..., component]
            turns = np.unique(np.rint(delta / np.float32(step)))
            shifts.update(round(float(n) * float(step), 6) for n in turns if np.isfinite(n))
    return sorted(shifts)


def _reconstruct_dual_venc(low, high, venc, high_venc, *, method="sdv", temporal_difference=False,
                           preserve_lv=None, backend="auto"):
    from pingu.case_types import normalize_dual_venc_settings
    from pingu.runtime.tasks import TaskCancelled

    method, temporal_difference = normalize_dual_venc_settings(method, temporal_difference)
    if backend not in {"auto", "cpu", "cuda"}:
        raise ValueError("Dual-VENC backend must be auto, cpu or cuda")
    low, high = np.asarray(low, np.float32), np.asarray(high, np.float32)
    if low.shape != high.shape or low.ndim != 5 or low.shape[-1] != 3:
        raise ValueError("LV/HV velocity must have matching XYZT3 dimensions")
    if preserve_lv is not None:
        preserve_lv = np.asarray(preserve_lv, dtype=bool)
        if preserve_lv.shape != low.shape[:-1]:
            raise ValueError("The recovered LV mask must match the XYZT velocity grid")
    lv, hv = (_venc3(value).reshape(3).astype(np.float64) for value in (venc, high_venc))
    if np.any(hv < lv):
        raise ValueError("High VENC must be at least low VENC in each direction")
    period = 2 * lv
    grid = _odv_grid(lv, hv) if method == "odv" else None
    check_cancelled()
    result = None
    if backend == "cuda" or (backend == "auto" and low.size >= 262_144):
        try:
            result = reconstruct_dual_venc_cuda(low, high, period, grid)
            backend = "cuda"
        except TaskCancelled:
            raise
        except Exception:
            if backend == "cuda":
                raise
    if result is None:
        result = _fusion_blocks(low, high, period, grid, np, 8 * 1024**2)
        backend = "cpu"
    if preserve_lv is not None:
        np.copyto(result, low, where=preserve_lv[..., None])
    if temporal_difference:
        _temporal_difference(result, low, lv, preserve_lv)
    shifts = _dual_alias_shift_unique_values(result, low, period)
    check_cancelled()
    return result, shifts, backend
