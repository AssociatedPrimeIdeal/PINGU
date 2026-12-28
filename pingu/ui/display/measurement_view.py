from pingu.core.models import ObjectKind

GROUP_COLORS = {
    "aorta_systemic_branches": "#DA7C73",
    "pulmonary_arteries": "#67A4D8",
    "portal_splenic_venous": "#64B39A",
}
GROUP_OPACITY = .82
CONTEXT_OPACITY = .19
PLANE_COLOR = "#FFBA57"


def initialize_review(ws):
    settings = ws.render_settings
    settings.setdefault("focus_active_group", True)
    settings.setdefault("selected_layer_on_top", False)
    settings.pop("active_group", None)
    cfg = settings.setdefault("plane_render_cfg", {})
    cfg.setdefault("size_from_mean_mask", not cfg.get("fit_lumen") and
                   cfg.get("outline_style", "ring") == "ring" and cfg.get("plane_size_mm", 24.) == 24.)


def _default_group_style(obj):
    obj.color = GROUP_COLORS.get(obj.group_name, obj.color)
    obj.opacity = GROUP_OPACITY


class GroupAppearance:

    def __init__(self, ws):
        self.styles = {}
        self.show_raw = False
        self.sync(ws, restored=True)

    def remember(self, obj):
        self.styles[obj.data_key] = (obj.uid, obj.color, obj.opacity, obj.visible)

    def sync(self, ws, *, restored=False):
        replaced = False
        grouped = False
        raw = None
        for obj in ws.scene_objects.values():
            if obj.data_key == "segmask_raw_surface":
                raw = obj
            if not obj.data_key.startswith("segmask_group_"):
                continue
            grouped = True
            previous = self.styles.get(obj.data_key)
            if previous is None:
                if not restored and "focus_active_group" in ws.render_settings:
                    _default_group_style(obj)
            elif previous[0] != obj.uid:
                _, obj.color, obj.opacity, obj.visible = previous
                replaced = True
            self.remember(obj)
        if raw is not None and replaced and self.show_raw and ws.segmentation.visible:
            raw.visible = True
        self.show_raw = bool(raw and raw.visible and grouped)


def style_generated_objects(ws, existing, *, generated_planes):
    if "focus_active_group" not in ws.render_settings:
        return
    for obj in ws.scene_objects.values():
        if generated_planes and ws.planes and obj.data_key.startswith(
                ("skeleton_", "graph_", "forks_", "smooth_path_", "path_")):
            obj.visible = False
        if obj.uid in existing:
            continue
        if obj.data_key.startswith("segmask_group_"):
            _default_group_style(obj)
        elif obj.kind == ObjectKind.PLANE:
            obj.color = PLANE_COLOR
            obj.opacity = 1.


def compact_planes(ws):
    cfg = ws.render_settings.get("plane_render_cfg", {})
    return (cfg.get("size_from_mean_mask", False) and not cfg.get("fit_lumen")
            and cfg.get("outline_style", "ring") == "ring"
            and any(x is not None for x in (ws.segmask_binary, ws.segmask_raw, ws.segmentation_analysis_binary)))


def review_group(ws, name=None):
    settings = ws.render_settings
    if "focus_active_group" not in settings:
        return None
    groups = dict.fromkeys(p.group_name for p in ws.planes if p.group_name)
    groups.update(dict.fromkeys(ws.multilabel_groups))
    if name in groups:
        settings["active_group"] = name
    elif settings.get("active_group") not in groups:
        settings["active_group"] = next(iter(groups), None)
    return settings["active_group"] if settings["focus_active_group"] else None
