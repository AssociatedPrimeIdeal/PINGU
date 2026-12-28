import math
from collections.abc import Mapping


METHOD_OPTIONS = (
    ("Masked FD", "masked_fd"),
    ("Local WLS", "local_wls"),
    ("Green–Gauss", "gauss"),
    ("Adaptive", "adaptive"),
)
METHOD_FIELDS = {
    "masked_fd": ("center_order", "boundary_order"),
    "local_wls": ("wls_radius", "wls_degree", "wls_weight_power"),
    "gauss": ("gauss_min_cells",),
    "adaptive": (),
}
DEFAULT_SPATIAL_GRADIENT = {
    "method": "masked_fd",
    "center_order": 2,
    "boundary_order": 2,
    "wls_radius": 1,
    "wls_degree": 1,
    "wls_weight_power": 2.0,
    "gauss_min_cells": 1,
}
INTEGER_OPTIONS = {
    "center_order": (2, 4),
    "boundary_order": (1, 2),
    "wls_radius": (1, 2),
    "wls_degree": (1, 2),
    "gauss_min_cells": tuple(range(1, 9)),
}


def normalize_spatial_gradient(settings=None):
    if settings is not None and not isinstance(settings, Mapping):
        raise ValueError("spatial_gradient must be a mapping")
    parameters = {**DEFAULT_SPATIAL_GRADIENT, **(settings or {})}
    unknown = parameters.keys() - DEFAULT_SPATIAL_GRADIENT.keys()
    if unknown:
        raise ValueError(f"Unknown spatial_gradient options: {', '.join(sorted(unknown))}")
    parameters["method"] = str(parameters["method"]).strip().lower()
    if parameters["method"] not in METHOD_FIELDS:
        raise ValueError("spatial_gradient.method must be masked_fd, local_wls, gauss or adaptive")
    for key, allowed in INTEGER_OPTIONS.items():
        value = parameters[key]
        if isinstance(value, bool) or value not in allowed:
            raise ValueError(f"spatial_gradient.{key} must be one of {allowed}")
        parameters[key] = int(value)
    try:
        weight_power = float(parameters["wls_weight_power"])
    except (ValueError, TypeError) as exc:
        raise ValueError("spatial_gradient.wls_weight_power must be between 0 and 8") from exc
    if not math.isfinite(weight_power) or not 0 <= weight_power <= 8:
        raise ValueError("spatial_gradient.wls_weight_power must be between 0 and 8")
    parameters["wls_weight_power"] = weight_power
    return parameters


def active_spatial_gradient(settings=None):
    settings = normalize_spatial_gradient(settings)
    method = settings["method"]
    return {"method": method, **{key: settings[key] for key in METHOD_FIELDS[method]}}
