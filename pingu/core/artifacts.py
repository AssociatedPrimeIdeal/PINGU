import hashlib
import json

import numpy as np

from pingu.algorithms.geometry import measurement_segmentation
from pingu.algorithms.metrics.dissipation import DISSIPATION_FIELDS
from pingu.gradient_config import active_spatial_gradient


_DERIVED_ALGORITHM_VERSIONS = {
    "wss": "wss-wall-steps-v9",
    "tke": "tke-encoding-qc-v3",
    "pressure": "pressure-shared-spatial-v5",
    "vortex": "vortex-lumen-gradient-v3",
    "dissipation": "dissipation-integration-v2",
}


def _array_fingerprint(value):
    if value is None:
        return None
    arr = np.asarray(value)
    digest = hashlib.blake2b(digest_size=16)
    digest.update(str(arr.dtype).encode("ascii"))
    digest.update(json.dumps(list(arr.shape)).encode("ascii"))
    if arr.size:
        contiguous = np.ascontiguousarray(arr)
        digest.update(memoryview(contiguous).cast("B"))
    return digest.hexdigest()


def _payload_fingerprint(payload):
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.blake2b(encoded, digest_size=16).hexdigest()


def derived_artifact_signatures(ws):
    dp = ws.derived_params
    gradient = active_spatial_gradient(dp.spatial_gradient)
    gradient_signature = {} if gradient == active_spatial_gradient() else {"spatial_gradient": gradient}
    pressure_version = _DERIVED_ALGORITHM_VERSIONS['pressure']
    if str(dp.pressure_method) == 'ste':
        pressure_version += '-ste-direct-v4'
    elif str(dp.pressure_method) == 'wls':
        pressure_version += '-wls-uncertainty-v1'
    geometry = measurement_segmentation(ws)
    paths = ws.centerline_paths_smooth if len(ws.centerline_paths_smooth) > 0 else ws.centerline_paths
    common = {
        "flow": _array_fingerprint(ws.flow_raw),
        "mask": _array_fingerprint(ws.segmask_binary),
        "spacing": np.asarray(ws.resolution, dtype=float).reshape(3).tolist(),
        "origin": np.asarray(ws.origin, dtype=float).reshape(3).tolist(),
    }
    return {
        "wss": _payload_fingerprint({
            **common,
            "algorithm": _DERIVED_ALGORITHM_VERSIONS["wss"],
            "geometry_mask": _array_fingerprint(geometry.binary),
            "geometry_spacing": geometry.spacing.tolist(),
            "geometry_source": geometry.source,
            "steps": dp.wss_steps,
            **(gradient_signature if dp.wss_steps["derivative"] == "spatial_gradient" else {}),
            "params": {
                "smoothing_iteration": int(dp.wss_smoothing_iteration),
                "viscosity": float(dp.wss_viscosity),
                "inward_distance": None if dp.wss_inward_distance is None else float(dp.wss_inward_distance),
                "parabolic_fitting": bool(dp.wss_parabolic_fitting),
                "no_slip_condition": bool(dp.wss_no_slip_condition),
            },
        }),
        "tke": _payload_fingerprint({
            "mask": common["mask"],
            "spacing": common["spacing"],
            "origin": common["origin"],
            "source_tke": _array_fingerprint(ws.source_tke_array),
            "source": dp.tke_source, "estimator": dp.tke_estimator,
            "noise_sigma": dp.tke_noise_sigma, "qc": ws.input_state.metadata.get("encoding_qc"),
            "source_sigma": _array_fingerprint(ws.source_sigma),
            "algorithm": _DERIVED_ALGORITHM_VERSIONS["tke"],
            "rho": float(dp.tke_rho),
        }),
        "pressure": _payload_fingerprint({
            **common,
            "algorithm": pressure_version,
            "spatial_gradient": gradient,
            "rr_ms": float(ws.rr),
            "centerline_paths": [_array_fingerprint(path) for path in paths],
            "params": {
                "rho": float(dp.pressure_gradient_rho),
                "viscosity": float(dp.pressure_gradient_viscosity),
                "smoothing_sigma": float(dp.pressure_gradient_smoothing_sigma),
                "support_erosion_iters": int(dp.pressure_gradient_support_erosion_iters),
                "use_convective_acceleration": bool(dp.pressure_gradient_use_convective_acceleration),
                "method": str(dp.pressure_method),
            },
        }),
        "dissipation": _payload_fingerprint({
            **common,
            "algorithm": _DERIVED_ALGORITHM_VERSIONS["dissipation"],
            **gradient_signature,
            "rr_ms": float(ws.rr),
            "viscosity_mpa_s": float(dp.dissipation_viscosity),
            "options": dp.dissipation_options,
        }),
        "vortex": _payload_fingerprint({
            **common,
            "algorithm": _DERIVED_ALGORITHM_VERSIONS["vortex"],
            **gradient_signature,
            "params": {
                "smoothing_sigma": float(dp.vortex_smoothing_sigma),
                "support_erosion_iters": int(dp.vortex_support_erosion_iters),
            },
        }),
    }

def drop_stale_pixelwise_family(pixelwise, family):
    keys = {
        "wss": {"wss"},
        "tke": {"tke", "tke_time"},
        "pressure": {
            "pressure_gradient",
            "pressure_gradient_mag",
            "pressure_gradient_peak",
            "pressure_gradient_support_mask",
            "relative_pressure",
            "relative_pressure_peak",
        },
        "dissipation": DISSIPATION_FIELDS,
        "vortex": {
            "vorticity",
            "vorticity_magnitude",
            "vorticity_magnitude_peak",
            "q_criterion",
            "q_criterion_peak",
            "swirling_strength",
            "swirling_strength_peak",
            "vortex_support_mask",
        },
    }[family]
    for key in keys:
        pixelwise.pop(key, None)

def derived_artifact_validity(ws, signatures):
    stored = dict(ws.derived.artifact_signatures or {})
    return {
        "wss": (
            ws.derived.wss_volume is not None
            and np.size(ws.derived.wss_volume) > 0
            and stored.get("wss") == signatures["wss"]
        ),
        "tke": (
            (ws.derived.tke_array is not None or ws.derived.tke_volume is not None)
            and stored.get("tke") == signatures["tke"]
        ),
        "pressure": (
            ws.derived.pressure_gradient_array is not None
            and np.size(ws.derived.pressure_gradient_array) > 0
            and stored.get("pressure") == signatures["pressure"]
        ),
        "dissipation": (ws.derived.dissipation_density_w_m3 is not None
                        and stored.get("dissipation") == signatures["dissipation"]),
        "vortex": (
            all(
                getattr(ws.derived, name, None) is not None
                and np.size(getattr(ws.derived, name)) > 0
                for name in (
                    "vorticity_array",
                    "vorticity_magnitude",
                    "vorticity_magnitude_peak",
                    "q_criterion_array",
                    "q_criterion_peak",
                    "swirling_strength_array",
                    "swirling_strength_peak",
                    "vortex_support_mask",
                )
            )
            and stored.get("vortex") == signatures["vortex"]
        ),
    }
