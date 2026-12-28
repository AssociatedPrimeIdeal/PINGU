import copy
import math
import json
import os
import stat
from pathlib import Path
import tempfile
from functools import lru_cache

from pingu.runtime.paths import default_config_dir


SMOOTHING_DEFAULTS = {
    'smoothing_method': 'radius_adaptive',
    'smoothing_radius_factor': 2.0,
    'smoothing_max_displacement_ratio': 0.15,
    'smoothing_sample_step_mm': 0.5,
    'smoothing_radius_sigma_mm': 3.0,
    'smoothing_backend': 'auto',
}


def smoothing_options(payload=None):
    payload = dict(payload or {})
    out = {key: payload.get(key, default) for key, default in SMOOTHING_DEFAULTS.items()}
    out['smoothing_method'] = str(out['smoothing_method']).lower()
    out['smoothing_backend'] = str(out['smoothing_backend']).lower()
    if out['smoothing_method'] not in {'radius_adaptive', 'savgol', 'none'}:
        raise ValueError('smoothing_method must be radius_adaptive, savgol or none')
    if out['smoothing_backend'] not in {'auto', 'cpu', 'gpu'}:
        raise ValueError('smoothing_backend must be auto, cpu or gpu')
    for key in ('smoothing_radius_factor', 'smoothing_sample_step_mm', 'smoothing_radius_sigma_mm',
                'smoothing_max_displacement_ratio'):
        out[key] = float(out[key])
        minimum = 0 if key in {'smoothing_radius_sigma_mm', 'smoothing_max_displacement_ratio'} else 1e-12
        if not math.isfinite(out[key]) or out[key] < minimum:
            raise ValueError(f'{key} must be finite and at least {minimum:g}')
    if out['smoothing_max_displacement_ratio'] > 1:
        raise ValueError('smoothing_max_displacement_ratio must be between 0 and 1')
    return out


def default_main_path(name):
    return "outflow" if str(name) in {"SV", "SMV", "SSS", "StrS", "LTS", "RTS", "LIJV", "RIJV", "LVenousOutflow", "RVenousOutflow"} else "inflow"


LABEL_LAYOUT_DEFAULTS = {
    "plane_mode": "fixed_step", "cross_section_distance": 5.0,
    "start_distance": 0.0, "end_distance": 0.0, "anchor": "center",
    "anchor_offset_mm": 5.0, "direction": "both", "spacing_mode": "fraction",
    "segmentation_filter": None, "fov_boundary_filter": None,
    "fov_boundary_max_fraction": None, "smoothing_window": None,
    "smoothing_polyorder": None, "inter_time": None,
    **{key: None for key in SMOOTHING_DEFAULTS},
}


LANDMARK_ANCHORS = {
    "label_branch", "label_reference_branch", "flow_inlet_branch", "flow_outlet_branch",
    "portal_branch", "portal_common_trunk", "portal_inlet", "pca_medial_inlet",
    "mca_ica_exit", "mpa_connected_trunk", "label_connections",
}
FH_BRANCH_POLICIES = {"hf_longest", "longest_fh_span"}
FLOW_PATH_ANCHORS = {"label_branch", "flow_inlet_branch", "flow_outlet_branch"}
PATH_SELECTION_ANCHORS = FLOW_PATH_ANCHORS | {"label_reference_branch", "mca_ica_exit", "portal_branch"}


QUERY_ANCHORS = {
    "interval": "label_branch",
    "endpoint": "flow_inlet_branch",
    "connection": "label_reference_branch",
    "connected_trunk": "mpa_connected_trunk",
    "confluence": "portal_common_trunk",
}


def placement_anchor(spec):
    if "anchor" in spec:
        return spec["anchor"]
    if "trace_anchor" in spec:
        return spec["trace_anchor"]
    query = spec["query"]
    kind = query["kind"]
    if kind == "endpoint" and query.get("direction") == "out":
        return "flow_outlet_branch"
    if kind == "connection" and query.get("connection_policy") == "observed":
        return "label_connections"
    if kind == "confluence":
        return {"trunk": "portal_common_trunk", "inlet": "portal_inlet", "arm": "portal_branch"}[query["part"]]
    return QUERY_ANCHORS[kind]


_LEGACY_REFERENCE_LABELS = {
    'MPA': ('LPA', 'RPA'), 'LPA': ('MPA',), 'RPA': ('MPA',),
    'PV': ('SMV', 'SV'), 'SMV': ('PV',), 'SV': ('PV',),
    'LTS': ('SSS', 'StrS'), 'RTS': ('SSS', 'StrS'),
    'SSS': ('LTS', 'RTS', 'StrS', 'LVenousOutflow', 'RVenousOutflow'),
    'StrS': ('LTS', 'RTS', 'SSS', 'LVenousOutflow', 'RVenousOutflow'),
    'LMCA': ('LICA', 'LCarotid'), 'RMCA': ('RICA',),
    'LPCA': ('BA', 'LICA', 'LCarotid'), 'RPCA': ('BA', 'RICA'), 'ACA': ('LMCA', 'RMCA', 'LICA', 'RICA', 'LCarotid'),
    **{name: ('AAO', 'ARCH', 'DAO') for name in ('RBCT', 'CCA', 'LBCT', 'BCT', 'LCarotid', 'LSA', 'LRA', 'RRA', 'HA', 'SMA')},
    'ARCH': ('AAO', 'DAO'),
}


def legacy_arterial_patterns(name):
    result = []
    for mca, pca in (("LMCA", "LPCA"), ("RMCA", "RPCA")):
        if name not in {mca, "ACA"}:
            continue
        carotid = list(_LEGACY_REFERENCE_LABELS[mca])
        result.append([
            {"roles": [{"labels": carotid, "direction": "in"}, {"labels": [mca], "direction": "out"},
                       {"labels": [other], "direction": "out"}],
             "arm": 1 if name == mca else 2,
             "reference_role": 0,
             "evidence": "ica_mca_mixed_junction_exit" if name == mca else "ica_aca_junction_exit"}
            for other in (("ACA", pca) if name == mca else ("ACA",))
        ])
    return result


def placement_query(name, spec):
    if "query" in spec:
        return spec["query"]
    anchor = spec["anchor"]
    references = list(spec.get("reference_labels", _LEGACY_REFERENCE_LABELS.get(name, ())))
    if anchor == "label_branch":
        if name == "BA" and spec.get("path_selection") == "hf_longest":
            return {"kind": "interval", "patterns": [[{"roles": [
                {"labels": ["LVA"], "direction": "in"}, {"labels": ["RVA"], "direction": "in"},
                {"labels": ["BA"], "direction": "out"}], "arm": 2, "evidence": "vertebral_confluence"}]]}
        return {"kind": "interval"}
    if anchor in {"flow_inlet_branch", "flow_outlet_branch", "pca_medial_inlet"}:
        query = {"kind": "endpoint", "direction": "out" if anchor == "flow_outlet_branch" else "in"}
        if anchor == "pca_medial_inlet":
            query["rank"] = "x_high" if name == "LPCA" else "x_low"
        if name == "ACA" and anchor == "flow_inlet_branch":
            query["terminal"] = True
        return query
    if anchor in {"label_reference_branch", "mca_ica_exit"}:
        query = {"kind": "connection", "references": references}
        if name == "ACA" or anchor == "mca_ica_exit":
            query.update(patterns=legacy_arterial_patterns(name),
                         connection_policy="merge" if name == "ACA" else "prefer_junction")
        if name in {"SMV", "SV"}:
            query["fallback_direction"] = "out"
        return query
    if anchor == "mpa_connected_trunk":
        return {"kind": "connected_trunk", "references": ["LPA", "RPA"],
                "patterns": [[{"roles": [{"labels": ["MPA"], "direction": "in"},
                                        {"labels": ["LPA"], "direction": "out"},
                                        {"labels": ["RPA"], "direction": "out"}],
                               "arm": 0, "evidence": "mpa_pa_split"}]]}
    if anchor in {"portal_common_trunk", "portal_inlet", "portal_branch"}:
        return {"kind": "confluence", "trunk": "PV", "inlets": ["SMV", "SV"],
                "part": {"portal_common_trunk": "trunk", "portal_inlet": "inlet", "portal_branch": "arm"}[anchor]}
    if anchor == "label_connections":
        return {"kind": "connection", "connection_policy": "observed"}
    raise ValueError(f"{name}: unsupported plane query {anchor}")


def independent_topology_labels(rules, label_map):
    values = set()
    for name, rule in rules.items():
        placements = [*rule.get("placements", ()), *rule.get("when_labels_present", {}).get("placements", ())]
        inherited = placements and all(p.get("anchor") == "pca_medial_inlet" and "query" not in p for p in placements)
        if name in label_map and (rule.get("topology") == "independent" or inherited):
            values.add(int(label_map[name]))
    return values


def validate_query(name, query):
    if not isinstance(query, dict) or not isinstance(query.get("kind"), str) or query["kind"] not in QUERY_ANCHORS:
        raise ValueError(f"{name}: unknown graph query kind")
    kind = query["kind"]
    allowed = {
        "interval": {"kind", "patterns"},
        "endpoint": {"kind", "direction", "rank", "terminal"},
        "connection": {"kind", "references", "patterns", "connection_policy", "fallback_direction", "proximal"},
        "connected_trunk": {"kind", "references", "patterns"},
        "confluence": {"kind", "trunk", "inlets", "part"},
    }[kind]
    if set(query) - allowed:
        raise ValueError(f"{name}: invalid fields for query {kind}")
    required = {
        "connection": () if query.get("connection_policy") == "observed" else ("references",),
        "connected_trunk": ("references",), "confluence": ("inlets",),
    }.get(kind, ())
    for key in required:
        _validate_label_names(name, f"query.{key}", query.get(key))
    if kind == "confluence" and (not isinstance(query.get("trunk"), str)
            or not query["trunk"] or query["trunk"] in query["inlets"]
            or query.get("part") not in {"trunk", "inlet", "arm"}
            or (query["part"] == "inlet" and name not in query["inlets"])
            or (query["part"] != "inlet" and name != query["trunk"])):
        raise ValueError(f"{name}: confluence needs a trunk distinct from its inlets and a matching target")
    if kind == "endpoint" and (query.get("direction") not in {"in", "out"}
            or query.get("rank") not in {None, "x_low", "x_high"} or
            (query.get("rank") is not None and query["direction"] != "in")
            or not isinstance(query.get("terminal", False), bool)):
        raise ValueError(f"{name}: invalid endpoint direction or rank")
    if (query.get("connection_policy", "interface") not in {"interface", "prefer_junction", "merge", "observed"}
            or query.get("fallback_direction", "in") not in {"in", "out"}):
        raise ValueError(f"{name}: invalid connection policy or fallback direction")
    if "proximal" in query:
        options = query["proximal"]
        if (not isinstance(options, dict) or set(options) - {
                "min_length_voxels", "rank", "reference_origin", "fallback_references", "inlet_rank"}
                or query.get("connection_policy") == "observed" or query.get("fallback_direction", "in") != "in"):
            raise ValueError(f"{name}: invalid proximal connection options")
        minimum = options.get("min_length_voxels")
        if (type(minimum) not in (int, float) or not math.isfinite(minimum) or minimum <= 0
                or options.get("rank") not in (None, "headward", "anterior")):
            raise ValueError(f"{name}: proximal connection needs a positive minimum length and a supported rank")
        if options.get("rank") is None and len(options) != 1:
            raise ValueError(f"{name}: proximal inlet preferences require an inlet rank")
        if "reference_origin" in options and (options["reference_origin"] != "lowest_fh" or len(query["references"]) != 1):
            raise ValueError(f"{name}: reference_origin requires lowest_fh and one reference label")
        if "fallback_references" in options:
            _validate_label_names(name, "query.proximal.fallback_references", options["fallback_references"])
        if options.get("inlet_rank") not in (None, "x_low", "x_high"):
            raise ValueError(f"{name}: invalid proximal inlet ranking")
    patterns = query.get("patterns", [])
    if not isinstance(patterns, list):
        raise ValueError(f"{name}: query.patterns must be a list of priority groups")
    for alternatives in patterns:
        if not isinstance(alternatives, list) or not alternatives:
            raise ValueError(f"{name}: junction groups need at least one alternative")
        for pattern in alternatives:
            if not isinstance(pattern, dict) or set(pattern) - {"roles", "arm", "reference_role", "evidence"}:
                raise ValueError(f"{name}: invalid junction pattern")
            roles = pattern.get("roles")
            if not isinstance(roles, list) or len(roles) < 2:
                raise ValueError(f"{name}: a junction needs at least two roles")
            for key in ("arm", "reference_role"):
                if key not in pattern and key != "arm":
                    continue
                index = pattern.get(key)
                if type(index) is not int or not 0 <= index < len(roles):
                    raise ValueError(f"{name}: invalid selected junction role")
            if not isinstance(pattern.get("evidence", "matched_junction"), str):
                raise ValueError(f"{name}: junction evidence must be text")
            for role in roles:
                if not isinstance(role, dict) or set(role) != {"labels", "direction"} or role["direction"] not in {"in", "out"}:
                    raise ValueError(f"{name}: invalid junction role")
                _validate_label_names(name, "junction role labels", role["labels"])
            if name not in roles[pattern["arm"]]["labels"]:
                raise ValueError(f"{name}: selected junction role must include the target label")


def supports_connection_flow_fallback(name, anchor, query=None):
    if query is not None:
        return query["kind"] in {"connection", "connected_trunk", "confluence"} and query.get("connection_policy") != "observed"
    return (name == "PV" and anchor in {"portal_branch", "portal_common_trunk"}
            or name in {"SMV", "SV"} and anchor in {"label_reference_branch", "portal_inlet"}
            or name in {"LPA", "RPA", "BCT", "LCarotid", "LSA", "LRA", "RRA", "ACA"} and anchor == "label_reference_branch"
            or name == "MPA" and anchor == "mpa_connected_trunk"
            or name in {"LMCA", "RMCA"} and anchor == "mca_ica_exit")


def _shipped_plane_plan():
    relative = Path("plane_plans") / "default.json"
    path = default_config_dir() / relative
    if not path.is_file():
        path = default_config_dir(prefer_portable=False) / relative
    return _read_shipped_plane_plan(path)


@lru_cache(maxsize=4)
def _read_shipped_plane_plan(path):
    with path.open(encoding="utf-8-sig") as handle:
        return json.load(handle)


def default_label_placements(name):
    plan = _shipped_plane_plan()
    placements = plan["label_rules"].get(name, {}).get("placements")
    if placements is None:
        legacy = plan["legacy_templates"]
        placements = legacy.get(name, legacy["*"])
    return [normalized_placement(spec) for spec in placements]


def default_label_plane_rules():
    return normalize_label_plane_rules(_shipped_plane_plan()["label_rules"])


def _validate_label_names(name, field, labels):
    if (not isinstance(labels, list) or not labels
            or any(not isinstance(label, str) or not label or label.strip() != label for label in labels)
            or len(set(labels)) != len(labels)):
        raise ValueError(f"{name}.{field} must contain distinct, non-empty label names")


def placement_count(spec):
    if spec["position"] == "fractions":
        return len(spec["fractions"])
    if spec["position"] == "fixed_spacing":
        return spec["count"]
    return 1


def _validate_placement(name, placement):
    fields = {"anchor","position","offset_mm","fractions","path_selection","scope",
              "fallback","when_connected_to","otherwise_level","fraction_reference","inlet_selection","outlet_selection","connection_fallback","fraction_range",
              "reference_labels", "count", "spacing_mm", "flow_direction_fallback", "query", "trace_anchor"}
    if not isinstance(placement,dict) or set(placement)-fields:
        raise ValueError(f"Invalid placement fields for {name}")
    query = placement.get("query")
    if "query" in placement:
        validate_query(name, query)
    anchor = placement.get("anchor") if query is None else placement_anchor(placement)
    if not isinstance(anchor,str) or anchor not in LANDMARK_ANCHORS:
        raise ValueError(f"Unknown placement anchor for {name}")
    if "reference_labels" in placement:
        if anchor != "label_reference_branch":
            raise ValueError(f"{name}.reference_labels requires label_reference_branch")
        _validate_label_names(name, "reference_labels", placement["reference_labels"])
    choice=placement.get("path_selection","unique")
    if not isinstance(choice,str) or choice not in {"unique","longest","hf_longest","longest_fh_span","lowest_fh_endpoint","all"}:
        raise ValueError(f"{name} has an unsupported placement path_selection")
    if choice == "lowest_fh_endpoint" and anchor != "label_branch":
        raise ValueError(f"{name}: lowest_fh_endpoint requires label_branch")
    if "path_selection" in placement and anchor not in PATH_SELECTION_ANCHORS:
        raise ValueError(f"{name} path_selection applies only to branch and connection anchors")
    if choice in FH_BRANCH_POLICIES and anchor not in {"label_branch", "label_reference_branch", "flow_inlet_branch", "flow_outlet_branch", "portal_branch"}:
        raise ValueError(f"{name}: {choice} requires a single-label branch anchor")
    spatial_endpoints = {"lowest_z", "highest_fh", "leftmost", "rightmost", "anterior"}
    for field, anchors in (("inlet_selection", {"flow_inlet_branch", "label_reference_branch"}),
                           ("outlet_selection", {"flow_outlet_branch"})):
        if field not in placement:
            continue
        allowed = spatial_endpoints | ({"any", "terminal"} if anchor != "label_reference_branch" else {"any"})
        selector = placement[field]
        if anchor not in anchors or not isinstance(selector, str) or selector not in allowed:
            raise ValueError(f"{name}: {field} requires a supported anchor and endpoint selector")
    if "connection_fallback" in placement and (not isinstance(placement["connection_fallback"],str) or placement["connection_fallback"] not in {"none", "flow_endpoint"} or
            not supports_connection_flow_fallback(name, anchor, query)):
        raise ValueError(f"{name}: connection_fallback is unavailable for this label and anchor")
    position=placement.get("position")
    if not isinstance(position,str) or position not in {"near","fractions","random","before_end","after_start","fixed_spacing"}:
        raise ValueError(f"{name} placement position must be near, fractions, random, before_end, after_start or fixed_spacing")
    if anchor == "portal_common_trunk" and ((query is None and name != "PV") or position not in {"fractions", "random", "fixed_spacing"}):
        raise ValueError(f"{name}: portal_common_trunk requires PV and fractions, random or fixed_spacing positioning")
    if anchor == "portal_inlet" and ((query is None and name not in {"SMV", "SV"}) or position not in {"near", "fractions"}):
        raise ValueError(f"{name}: portal_inlet requires SMV or SV and near or fractions positioning")
    if anchor == "pca_medial_inlet" and ((query is None and name not in {"LPCA", "RPCA"}) or position not in {"fractions", "random"}):
        raise ValueError(f"{name}: {anchor} requires PCA and fractions or random positioning")
    if anchor == "mca_ica_exit" and ((query is None and name not in {"LMCA", "RMCA"}) or position not in {"fractions", "random"}):
        raise ValueError(f"{name}: mca_ica_exit requires LMCA or RMCA and fractions or random positioning")
    if anchor == "mpa_connected_trunk" and ((query is None and name != "MPA") or position not in {"fractions", "random"}):
        raise ValueError(f"{name}: mpa_connected_trunk requires MPA and fractions or random positioning")
    if position in {"before_end","after_start"} and anchor not in FLOW_PATH_ANCHORS:
        raise ValueError(f"{name} {position} requires a label path-property anchor")
    if "scope" in placement and (anchor not in FLOW_PATH_ANCHORS
                                  or not isinstance(placement["scope"],str)
                                  or placement["scope"] not in {"component","label"}):
        raise ValueError(f"{name} scope must be component or label for path-property anchors")
    if query is not None and "proximal" in query and position != "fractions":
        raise ValueError(f"{name}: proximal connection requires fractional placement")
    if "fraction_reference" in placement and (position not in {"fractions", "random"} or
            anchor not in FLOW_PATH_ANCHORS or
            placement["fraction_reference"] not in {"flow_start", "flow_end"}):
        raise ValueError(f"{name} fraction_reference requires fractions or random on a label path and flow_start or flow_end")
    if "flow_direction_fallback" in placement and (placement["flow_direction_fallback"] != "midpoint"
            or (query is None and name != "BA") or position != "after_start" or anchor != "label_branch"
            or placement.get("path_selection") != "longest_fh_span"):
        raise ValueError(f"{name}: midpoint flow-direction fallback requires BA, after_start and longest_fh_span")
    if "fraction_range" in placement and position != "random":
        raise ValueError(f"{name}: fraction_range requires position=random")
    if position != "fixed_spacing" and {"count", "spacing_mm"} & placement.keys():
        raise ValueError(f"{name}: count and spacing_mm require position=fixed_spacing")
    if position == "fixed_spacing":
        count, spacing = placement.get("count"), placement.get("spacing_mm")
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 100000:
            raise ValueError(f"{name}: fixed spacing requires a plane count from 1 to 100000")
        if isinstance(spacing, bool) or not isinstance(spacing, (float, int)) or not math.isfinite(spacing) or spacing <= 0:
            raise ValueError(f"{name}: fixed spacing requires positive spacing in mm")
        if {"offset_mm", "fractions"} & placement.keys():
            raise ValueError(f"{name}: fixed spacing uses count and spacing_mm")
    elif position == "random":
        bounds = placement.get("fraction_range", [0.1, 0.9])
        if (not isinstance(bounds, list) or len(bounds) != 2
                or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in bounds)
                or not 0 < bounds[0] < bounds[1] < 1):
            raise ValueError(f"{name}.fraction_range must contain two increasing fractions inside (0, 1)")
        if "fractions" in placement:
            raise ValueError(f"{name}: random placements use fraction_range instead of fixed fractions")
        count = 1
    elif position=="fractions":
        values=placement.get("fractions")
        if not isinstance(values,list) or not values or any(isinstance(x,bool) or not isinstance(x,(int,float))
            or not math.isfinite(x) or not 0<x<1 for x in values):
            raise ValueError(f"{name} placement fractions must be inside (0, 1)")
        count=len(values)
    else:
        offset=placement.get("offset_mm",5.)
        if isinstance(offset,bool) or not isinstance(offset,(int,float)) or not math.isfinite(offset) or offset<0:
            raise ValueError(f"{name} placement offset_mm must be finite and non-negative")
        count=1
    if "fallback" in placement or "when_connected_to" in placement or "otherwise_level" in placement:
        raise ValueError(f"{name}: fallback placements and alternate levels are no longer supported; choose one explicit anchor/level")
    return count


def normalized_placement(spec):
    normalized = dict(copy.deepcopy(spec), anchor=placement_anchor(spec))
    normalized.pop("trace_anchor", None)
    return normalized


def normalize_label_plane_rules(value):
    if not isinstance(value, dict):
        raise ValueError("planes.label_rules must be an object keyed by label name or numeric id")
    defaults = _shipped_plane_plan()["label_rules"]
    result = {}
    allowed = {"plane_count", "spacing_ratio", "main_path", "placements", "when_labels_present", "topology"} | set(LABEL_LAYOUT_DEFAULTS)
    for name, raw in value.items():
        name = str(name).strip()
        if isinstance(raw, int) and not isinstance(raw, bool):
            raw = {"plane_count": raw}
        if not name or not isinstance(raw, dict):
            raise ValueError("Each label plane rule needs a non-empty label and a count or object")
        raw = dict(raw)
        for obsolete in ("reason", "path_index", "segment_index", "require_pv_connection"):
            raw.pop(obsolete, None)
        unknown = set(raw) - allowed
        if unknown:
            raise ValueError(f"Unknown plane rule fields for {name}: {sorted(unknown)}")
        default = defaults.get(name, {})
        default_count = default.get("plane_count", 1)
        rule = {**LABEL_LAYOUT_DEFAULTS, "plane_count": default_count,
                "spacing_ratio": default.get("spacing_ratio", 1 / 3 if default_count == 2 else .3),
                "main_path": default_main_path(name)}
        if "placements" in raw:
            rule["plane_mode"] = "landmark"
        rule.update(raw)
        if rule.get("topology", "shared") not in {"shared", "independent", "whole_group"}:
            raise ValueError(f"{name}.topology must be shared, independent or whole_group")
        count = rule["plane_count"]
        if isinstance(count, bool) or not isinstance(count, int) or count < -1:
            raise ValueError(f"{name}.plane_count must be -1 (all that fit), 0 (disabled), or a positive integer")
        if "plane_count" in raw and "spacing_ratio" not in raw:
            rule["spacing_ratio"] = 1 / 3 if count == 2 else 0.3
        ratio = float(rule["spacing_ratio"])
        if not math.isfinite(ratio) or not 0 < ratio <= 1:
            raise ValueError(f"{name}.spacing_ratio must be finite and in (0, 1]")
        rule["spacing_ratio"] = ratio
        if rule["plane_mode"] != "landmark" and (not isinstance(rule["main_path"], str) or rule["main_path"] not in {"inflow", "outflow"}):
            raise ValueError(f"{name}.main_path must be inflow or outflow")
        for key, choices in {
            "plane_mode": {"fixed_step", "uniform", "anchored_offset", "count", "distance", "landmark"},
            "anchor": {"start", "center", "end", "junction"},
            "direction": {"toward_start", "toward_end", "both"},
            "spacing_mode": {"fraction", "distance"},
        }.items():
            if not isinstance(rule[key], str) or rule[key] not in choices:
                raise ValueError(f"{name}.{key} must be one of {sorted(choices)}")
        for key in ("cross_section_distance", "start_distance", "end_distance", "anchor_offset_mm",
                    "fov_boundary_max_fraction"):
            if rule[key] is None and key == "fov_boundary_max_fraction":
                continue
            number = float(rule[key])
            if not math.isfinite(number) or number < 0:
                raise ValueError(f"{name}.{key} must be finite and non-negative")
            if key == "cross_section_distance" and number <= 0:
                raise ValueError(f"{name}.{key} must be positive")
            if key == "fov_boundary_max_fraction" and number > 1:
                raise ValueError(f"{name}.{key} must be in [0, 1]")
            rule[key] = number
        for key in ("segmentation_filter", "fov_boundary_filter"):
            if rule[key] is not None and not isinstance(rule[key], bool):
                raise ValueError(f"{name}.{key} must be a boolean or null (inherit)")
        for key in ("smoothing_window", "smoothing_polyorder", "inter_time"):
            number = rule[key]
            if number is not None and (isinstance(number, bool) or not isinstance(number, int)
                                       or number < (0 if key == "smoothing_polyorder" else 1)):
                raise ValueError(f"{name}.{key} must be an integer or null (inherit)")
        custom_smoothing = {key: rule[key] for key in SMOOTHING_DEFAULTS if rule[key] is not None}
        if custom_smoothing:
            validated = smoothing_options(custom_smoothing)
            rule.update({key: validated[key] for key in custom_smoothing})
        if "when_labels_present" in rule:
            condition = rule["when_labels_present"]
            if (rule["plane_mode"] != "landmark" or not isinstance(condition, dict)
                    or set(condition) != {"labels", "plane_count", "placements"}):
                raise ValueError(f"{name}.when_labels_present requires a landmark rule with labels, plane_count and placements")
            _validate_label_names(name, "when_labels_present.labels", condition["labels"])
            placements = condition["placements"]
            alternate_count = condition["plane_count"]
            if (not isinstance(placements, list) or not placements
                    or isinstance(alternate_count, bool) or not isinstance(alternate_count, int)
                    or alternate_count != sum(_validate_placement(name, spec) for spec in placements)):
                raise ValueError(f"{name}.when_labels_present.plane_count must match the alternate placement positions")
            rule["when_labels_present"] = copy.deepcopy(condition)
            rule["when_labels_present"]["placements"] = [normalized_placement(spec) for spec in placements]
        if rule["plane_mode"] == "landmark":
            rule.pop("main_path", None)
            placements = rule["placements"] if "placements" in rule else default_label_placements(name)
            if not isinstance(placements, list) or (count != 0 and not placements):
                raise ValueError(f"{name}.placements must be an array with placements for enabled rules")
            total = sum(_validate_placement(name, placement) for placement in placements)
            if count not in (0, total):
                raise ValueError(f"{name}.plane_count must be 0 or match its {total} placement positions")
            rule["placements"] = [normalized_placement(spec) for spec in placements]
        result[name] = rule
    return result


def load_plane_rules_file(path):
    source = Path(path).expanduser().resolve()
    with source.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"Plane config must contain a JSON object: {source}")
    return normalize_label_plane_rules(payload.get("label_rules", payload))


def save_plane_rules_file(path, rules):
    rules = normalize_label_plane_rules(rules)
    destination = Path(path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent,
                                         prefix=".plane_rules_", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            json.dump({"label_rules": rules}, handle, indent=2)
            handle.write("\n")
        mode = stat.S_IMODE(destination.stat().st_mode) if destination.exists() else 0o644
        os.chmod(temporary, mode)
        os.replace(temporary, destination)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return str(destination)
