from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import math
import os

import numpy as np
import pyvista as pv

from ..config import (
    BACKGROUND_COLOR,
    DEFAULT_METRIC_RENDER_STYLES,
    DEFAULT_PLANE_RENDER_CFG,
    DEFAULT_RENDER_STYLE_CFG,
    DEFAULT_SCALAR_BAR_STYLE,
    METRIC_DATA_KEYS,
)


def render_style_settings(workspace=None):
    settings = getattr(workspace, "render_settings", {}) or {}
    return settings.get("render_style_cfg") or DEFAULT_RENDER_STYLE_CFG


def group_wireframe_color(color):
    neutral = np.array([153, 159, 172])
    try:
        rgb = np.asarray(pv.Color(color).int_rgb)
    except ValueError:
        rgb = neutral
    softened = np.rint(.42 * rgb + .58 * neutral).astype(int)
    return '#' + ''.join(f'{channel:02x}' for channel in softened)


def configured_metric_style(workspace, data_key):
    key = METRIC_DATA_KEYS[data_key]
    return {**deepcopy(DEFAULT_METRIC_RENDER_STYLES[key]),
            **deepcopy(render_style_settings(workspace)["metrics"].get(key, {}))}


def metric_colormap(workspace, data_key, cmap=None):
    from matplotlib import colormaps
    from matplotlib.colors import ListedColormap
    style = configured_metric_style(workspace, data_key)
    name = cmap or style["cmap"]
    gamma = style["color_gamma"]
    if gamma == 1.0:
        return name
    x = np.linspace(0., 1., 256)
    if data_key in {"relative_pressure_volume", "q_criterion_volume"}:
        x = .5 + .5*np.sign(2*x-1)*np.abs(2*x-1)**gamma
    else:
        x = x**gamma
    return ListedColormap(colormaps[name](x))


def rounded_display_clim(clim):
    lo, hi = map(float, clim)
    magnitude = max(abs(lo), abs(hi), 1.)
    step = max(1., 5.*10.**(np.floor(np.log10(magnitude))-1))
    return (float(np.floor(lo/step)*step), float(max(np.ceil(hi/step)*step, np.floor(lo/step)*step+step)))


def foreground_color(background, workspace=None):
    rgb = np.asarray(pv.Color(background).float_rgb, dtype=float)
    key = "dark" if float(rgb @ [0.2126, 0.7152, 0.0722]) >= 0.5 else "light"
    return render_style_settings(workspace)["text"][key]


def configure_plotter(plotter, background=BACKGROUND_COLOR, workspace=None):
    plotter.set_background(background)
    if callable(getattr(plotter, "enable_lightkit", None)):
        plotter.enable_lightkit()
    mode = render_style_settings(workspace)["anti_aliasing"]
    try:
        if mode == "none":
            plotter.disable_anti_aliasing()
        else:
            if mode == "auto":
                backend = plotter.render_window.GetClassName()
                mode = "msaa" if "EGL" in backend or "OSOpenGL" in backend else "fxaa"
            plotter.enable_anti_aliasing(mode)
    except (AttributeError, TypeError, RuntimeError):
        pass


def plane_display_size(workspace=None):
    settings = getattr(workspace, "render_settings", {}) or {}
    cfg = settings.get("plane_render_cfg", {}) or {}
    value = float(cfg.get("plane_size_mm", DEFAULT_PLANE_RENDER_CFG["plane_size_mm"]))
    if not np.isfinite(value) or not 1.0 <= value <= 200.0:
        raise ValueError("plane display size must be between 1 and 200 mm")
    return value

def surface_style(quantitative=False, workspace=None):
    key = "quantitative" if quantitative else "anatomical"
    return dict(render_style_settings(workspace)["surfaces"][key])


def scene_object(workspace, data_key):
    return next((obj for obj in getattr(workspace, "scene_objects", {}).values()
                 if obj.data_key == data_key), None)


def pcmra_colormap(workspace):
    obj = scene_object(workspace, "pcmra_volume")
    settings = getattr(workspace, "render_settings", {}) or {}
    saved = settings.get("content_renders", {}).get("pcmra_volume", {})
    return getattr(obj, "cmap", None) or saved.get("cmap") or "gray"


def metric_style(workspace, data_key):
    obj = scene_object(workspace, data_key)
    configured = configured_metric_style(workspace, data_key)
    opacity = configured["opacity"]
    if data_key == "pressure_gradient_volume":
        opacity = workspace.derived_params.pressure_gradient_layer_opacity
    elif data_key == "relative_pressure_volume":
        opacity = workspace.derived_params.relative_pressure_layer_opacity
    return dict(surface_style(quantitative=True, workspace=workspace),
                cmap=metric_colormap(workspace, data_key, (obj.cmap if obj is not None else None) or configured["cmap"]),
                opacity=float(obj.opacity if obj is not None else opacity))


def scalar_bar_args(title, feature_cfg=None, shared_cfg=None, background=BACKGROUND_COLOR, workspace=None):
    title = str(title or "").replace("s⁻¹", "1/s").replace("s⁻²", "1/s²")
    title = title.replace("Swirling Strength λci", "Swirling Strength")
    cfg = dict(DEFAULT_SCALAR_BAR_STYLE, title=title.replace(" (", "\n("))
    for override in (feature_cfg, shared_cfg):
        cfg.update({k: v for k, v in (override or {}).items() if k != "stack_gap"})
    vertical = bool(cfg.get("vertical", True))
    if not vertical and cfg["title"] == title.replace(" (", "\n("):
        cfg["title"] = title
    width_limits, height_limits = ((.02, .4), (.15, .95)) if vertical else ((.15, .95), (.02, .4))
    cfg["width"] = min(max(float(cfg["width"]), width_limits[0]), width_limits[1])
    cfg["height"] = min(max(float(cfg["height"]), height_limits[0]), height_limits[1])
    cfg["position_x"] = min(max(float(cfg["position_x"]), 0.0), 0.98 - cfg["width"])
    cfg["position_y"] = min(max(float(cfg["position_y"]), 0.0), 0.98 - cfg["height"])
    cfg.setdefault("color", foreground_color(background, workspace))
    return cfg


@lru_cache(maxsize=1)
def render_font_file():
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    candidates = (
        fonts / "segoeui.ttf",
        Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    )
    return next((str(path) for path in candidates if path.is_file()), None)


def style_scalar_bar(bar):
    if bar is None:
        return
    font_file = render_font_file()
    for prop in (bar.GetTitleTextProperty(), bar.GetLabelTextProperty(), bar.GetAnnotationTextProperty()):
        if font_file and prop.GetFontFamilyAsString() == "Arial":
            prop.SetFontFamilyAsString("File")
            prop.SetFontFile(font_file)
    if bar.GetOrientation() == 0:
        bar.SetBarRatio(0.17)
        bar.SetTextPad(5)


def wss_display_surface(surface):
    if surface is None or "wss" not in surface.point_data:
        return surface
    values = np.asarray(surface.point_data["wss"], dtype=float)
    valid = np.isfinite(values)
    if "wss_valid" in surface.point_data:
        valid &= np.asarray(surface.point_data["wss_valid"], dtype=bool)
    if np.all(valid):
        return surface
    display = surface.copy(deep=False)
    display.point_data["wss"] = np.where(valid, values, np.nan)
    return display


def wss_scalar_range(surfaces):
    maximum = 0.0
    for surface in surfaces or []:
        if surface is None or "wss" not in surface.point_data:
            continue
        values = np.asarray(surface.point_data["wss"], dtype=float)
        valid = np.isfinite(values)
        if "wss_valid" in surface.point_data:
            valid &= np.asarray(surface.point_data["wss_valid"], dtype=bool)
        if np.any(valid):
            maximum = max(maximum, float(np.max(values[valid])))
    return (0.0, maximum if maximum > 0.0 else 1.0)


def metric_volume_kwargs(workspace, data_key, clim):
    style = metric_style(workspace, data_key)
    volume = configured_metric_style(workspace, data_key)["volume"]
    alpha = float(np.clip(style['opacity'], 0.0, 1.0))
    positions, values = zip(*volume["opacity_points"])
    opacity = alpha * np.interp(np.linspace(0, 1, 256), positions, values)
    return dict(cmap=style['cmap'], clim=clim, opacity=np.rint(opacity * 255).astype(np.uint8),
                shade=volume['shade'], blending=volume['blending'],
                opacity_unit_distance=max(float(np.mean(workspace.resolution)), .1)
                * volume['opacity_unit_distance_scale'])


def apply_metric_volume_opacity(actor, clim, opacity, spacing, *, workspace=None, data_key="tke_volume"):
    lookup = actor.GetMapper().lookup_table
    colors = lookup.values.copy()
    colors[:, 3] = 255
    lookup.values = colors
    volume = configured_metric_style(workspace, data_key)["volume"]
    prop = actor.GetProperty()
    transfer = prop.GetScalarOpacity(0)
    transfer.RemoveAllPoints()
    lo, hi = map(float, clim)
    width = max(hi - lo, 1e-6)
    alpha = float(np.clip(opacity, 0.0, 1.0))
    for fraction, value in volume["opacity_points"]:
        transfer.AddPoint(lo + width * fraction, alpha * value)
    transfer.AddPoint(0., 0.)
    if volume["interpolation"] == "nearest":
        prop.SetInterpolationTypeToNearest()
    else:
        prop.SetInterpolationTypeToLinear()
    prop.SetScalarOpacityUnitDistance(max(float(np.mean(spacing)), .1)
                                     * volume["opacity_unit_distance_scale"])


def metric_clim(workspace, data_key, explicit=None, fallback=(0.0, 1.0)):
    if explicit is not None:
        return tuple(explicit)
    obj = scene_object(workspace, data_key)
    if obj is not None and obj.clim is not None:
        return tuple(obj.clim)
    key = {'wss_surface_live': 'wss_clim', 'tke_volume': 'tke_clim',
           'pressure_gradient_volume': 'pressure_gradient_clim',
           'relative_pressure_volume': 'relative_pressure_clim',
           'streamlines_live': 'streamline_clim'}[data_key]
    configured = (getattr(workspace, 'render_settings', {}) or {}).get(key)
    return tuple(configured if configured is not None else fallback)


class VideoOverlay:

    def __init__(self, plotter, workspace, title):
        self._plotter = plotter
        self.title = str(title)
        try:
            rr_ms = float(getattr(workspace, "rr", None))
        except (TypeError, ValueError, OverflowError):
            rr_ms = float("nan")
        self._rr_ms = rr_ms if math.isfinite(rr_ms) and rr_ms > 0 else None

        width, height = (int(value) for value in plotter.window_size)
        scale = min(1.0, width / 1600.0, height / 1200.0)
        padding = max(1, round(28 * scale))
        header_size = max(1, round(26 * scale))
        footer_size = max(1, round(18 * scale))
        color = foreground_color(plotter.background_color, workspace)
        self._header = self._add_text(
            plotter, (padding, height - padding), color, header_size, "video_header", top=True
        )
        self._footer = self._add_text(
            plotter, (padding, padding), color, footer_size, "video_footer", top=False
        )
        self._header_text = None
        self._footer_text = None

    @staticmethod
    def _add_text(plotter, position, color, font_size, name, *, top):
        actor = plotter.add_text(
            "", position=position, color=color, font_size=font_size,
            font="arial", viewport=False, name=name, render=False,
        )
        actor.SetTextScaleModeToNone()
        prop = actor.GetTextProperty()
        prop.SetFontSize(font_size)
        prop.SetJustificationToLeft()
        if top:
            prop.SetVerticalJustificationToTop()
        else:
            prop.SetVerticalJustificationToBottom()
        return actor

    def update(self, *, frame_index, total_frames, phase_index=None,
               phase_count=None, azimuth_deg=None):
        for bar in self._plotter.scalar_bars.values():
            style_scalar_bar(bar)
        header = self.title
        if phase_index is not None and phase_count is not None and phase_count > 0:
            count = int(phase_count)
            phase = int(phase_index)
            width = max(2, len(str(count)))
            phase_text = f"Phase {phase + 1:0{width}d}/{count:0{width}d}"
            if phase_index != phase:
                phase_text += f" + {phase_index - phase:.2f} (interpolated)"
            if self._rr_ms is not None:
                phase_text += f"  |  {phase_index * self._rr_ms / count:.0f} ms"
            header += "\n" + phase_text

        total = int(total_frames)
        width = max(3, len(str(total)))
        footer = f"Export frame {int(frame_index) + 1:0{width}d}/{total:0{width}d}"
        if azimuth_deg is not None:
            angle = float(azimuth_deg)
            if math.isfinite(angle):
                footer = f"Rotation {angle % 360.0:05.1f} deg  |  " + footer

        if header != self._header_text:
            self._header.SetInput(header)
            self._header_text = header
        if footer != self._footer_text:
            self._footer.SetInput(footer)
            self._footer_text = footer
