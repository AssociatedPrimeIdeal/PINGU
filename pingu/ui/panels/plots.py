from functools import lru_cache, partial
import hashlib

from PySide6 import QtCore, QtGui, QtWidgets
from matplotlib import font_manager, ticker
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from scipy.interpolate import make_interp_spline
import numpy as np

from pingu.algorithms import _plot_plane_flowrate_axes, _plot_pwv_axes
from pingu.core.display_units import pressure_gradient_display
from pingu.core.models import StepId
from pingu.core.plane_state import metric_validity
from pingu.ui.panels.browser import ContextStack
from pingu.ui.panels.measurements import (
    MeasurementSummary,
    measurement_options,
    measurement_unavailable_reason,
    pinned_metric_keys,
    pinned_metric_rows,
    previous_curve_metric,
)
from pingu.ui.theme import THEMES, theme_colors


PANEL_BACKGROUND = THEMES["dark"]["panel"]
CURVE_COLOR = THEMES["dark"]["curve"]
CURSOR_COLOR = THEMES["dark"]["cursor"]


def analysis_palette(window):
    return theme_colors(window)


@lru_cache(maxsize=8)
def _chart_font(family):
    available = {entry.name for entry in font_manager.fontManager.ttflist}
    return next((name for name in (family, "Noto Sans", "Arial", "DejaVu Sans")
                 if name in available), "DejaVu Sans")


class _UiScalarFormatter(ticker.ScalarFormatter):
    @staticmethod
    def fix_minus(text):
        return str(text).replace("\N{MINUS SIGN}", "-")


def style_analysis_figure(window):
    colors = analysis_palette(window)
    figure = window.fig_pwv
    figure.set_facecolor(colors["panel"])
    family = _chart_font(window.font().family())
    for axes in figure.axes:
        axes.set_facecolor(colors["panel"])
        axes.spines["top"].set_visible(False)
        axes.spines["right"].set_visible(False)
        for side in ("left", "bottom"):
            axes.spines[side].set_color(colors["spine"])
            axes.spines[side].set_linewidth(.65)
        axes.grid(False)
        axes.yaxis.grid(True, color=colors["grid"], linewidth=.6, alpha=.65)
        for axis in (axes.xaxis, axes.yaxis):
            formatter = axis.get_major_formatter()
            if isinstance(formatter, ticker.ScalarFormatter) and not isinstance(formatter, _UiScalarFormatter):
                axis.set_major_formatter(_UiScalarFormatter(useOffset=formatter.get_useOffset(),
                                                           useLocale=formatter.get_useLocale(), useMathText=False))
        if axes.get_xlabel().lower() == "cardiac phase":
            axes.xaxis.set_major_locator(ticker.MaxNLocator(nbins="auto", integer=True))
        axes.tick_params(axis="both", colors=colors["detail_label"], labelsize=11, width=.6, length=3, pad=5)
        labels = [axes.title, axes.xaxis.label, axes.yaxis.label,
                  *axes.get_xticklabels(), *axes.get_yticklabels(),
                  axes.xaxis.get_offset_text(), axes.yaxis.get_offset_text(), *axes.texts]
        for label in labels:
            label.set_fontfamily(family)
            label.set_fontweight("normal")
        axes.title.set_fontsize(12)
        axes.title.set_color(colors["title"])
        for label in (axes.xaxis.label, axes.yaxis.label):
            label.set_fontsize(11)
            label.set_color(colors["detail_label"])
        for label in axes.texts:
            if label.get_color() in ("black", "#000000"):
                label.set_color(colors["secondary"])
        legend = axes.get_legend()
        if legend is not None:
            legend.get_frame().set_facecolor(colors["panel"])
            legend.get_frame().set_edgecolor("none")
            for label in legend.get_texts():
                label.set_fontfamily(family)
                label.set_fontsize(10)
                label.set_color(colors["detail_label"])
    figure.tight_layout(pad=1.6)


def _capture_curve_background(window, event):
    cache = getattr(window, "_plane_curve_artists", None)
    if not cache or cache["axes"] not in window.fig_pwv.axes or not event.canvas.supports_blit:
        return
    if event.canvas.is_saving():
        cache.pop("background", None)
        return
    axes = cache["axes"]
    cache["background"] = event.canvas.copy_from_bbox(axes.bbox)
    axes.draw_artist(cache["cursor"])
    axes.draw_artist(cache["point"])


def _position_cursor(window, cache, phase):
    axes = cache["axes"]
    canvas = window.canvas_pwv
    if cache.get("phase") == phase:
        return
    cache["phase"] = phase
    cache["cursor"].set_xdata([phase, phase])
    cache["point"].set_offsets([[phase, cache["values"][phase]]])
    background = cache.get("background")
    if background is None or window.fig_pwv.stale:
        canvas.draw_idle()
        return
    canvas.restore_region(background)
    axes.draw_artist(cache["cursor"])
    axes.draw_artist(cache["point"])
    canvas.blit(axes.bbox)


def update_plane_curve(window, index, metric, key, label, smooth, *, historical=False):
    colors = analysis_palette(window)
    values = np.asarray(metric.get(key, []), dtype=float).reshape(-1).copy()
    if str(key).startswith("pressure_gradient_"):
        values = pressure_gradient_display(values)
    valid = metric.get("sample_valid_t", [])
    if key not in {'area_mm2', 'roi_area_mm2', 'effective_area_mm2'} and len(valid) == len(values):
        values[~np.asarray(valid, dtype=bool)] = np.nan
    color = colors["secondary"] if historical else colors["curve"]
    linestyle = "--" if historical else "-"
    token = (window.workspace.planes[index].plane_id, key, historical, hashlib.sha256(values.tobytes()).digest(),
             int(window._flowrate_spline_order()))
    cache = getattr(window, "_plane_curve_artists", None)
    phase = int(np.clip(window.workspace.current_t, 0, max(0, len(values)-1)))
    current = cache is not None and cache["axes"] in window.fig_pwv.axes
    if current and cache["token"] == token:
        _position_cursor(window, cache, phase)
    else:
        phases = np.arange(len(values), dtype=float)
        style = (key, label, color, linestyle, colors["panel"], colors["cursor"], len(values))
        if len(values) > 1:
            x, y = smooth(values, order=window._flowrate_spline_order())
        if current and cache.get("style") == style and len(values) > 1:
            axes = cache["axes"]
            line, markers = cache["line"], cache["markers"]
            cursor, point = cache["cursor"], cache["point"]
            line.set_data(x, y)
            markers.set_data(phases, values)
            cursor.set_xdata([phase, phase])
            point.set_offsets([[phase, values[phase]]])
            axes.relim()
            axes.autoscale_view(scalex=False)
            window.fig_pwv.tight_layout(pad=1.6)
        else:
            window.fig_pwv.clear()
            axes = window.fig_pwv.add_subplot(111)
            line = None
            if len(values) > 1:
                line, = axes.plot(x, y, color=color, linestyle=linestyle, linewidth=1.65)
            markers, = axes.plot(phases, values, color=color, marker="o",
                                 linestyle="none" if line is not None else linestyle, linewidth=1.65,
                                 markersize=2.5, markerfacecolor=colors["panel"], markeredgewidth=.8)
            animated = bool(getattr(window.canvas_pwv, "supports_blit", False))
            cursor = axes.axvline(phase, color=colors["cursor"], linestyle=(0, (2, 4)), linewidth=.8,
                                  animated=animated)
            point = axes.scatter([phase], [values[phase]], color=color, s=24, animated=animated,
                                 edgecolors=colors["panel"], linewidths=.9, zorder=4)
            axes.set(xlabel="Cardiac phase", ylabel=label)
            axes.xaxis.set_major_formatter(ticker.FuncFormatter(lambda phase, _: f"{phase + 1:g}"))
            if len(values) > 1:
                axes.set_xlim(0, len(values)-1)
            style_analysis_figure(window)
        window._plane_curve_artists = dict(token=token, style=style, axes=axes, line=line, markers=markers,
                                           cursor=cursor, point=point, phase=phase, values=values)
        window.canvas_pwv.draw_idle()
    counts = metric.get("wss_wall_valid_sample_count_t") if key.startswith("wss_wall_") else None
    window._plane_curve_artists["axes"]._pingu_wall_counts = counts
    return values


def wall_sample_tooltip(event):
    counts = getattr(event.inaxes, "_pingu_wall_counts", None)
    hint = ""
    if counts is not None and event.xdata is not None:
        phase = round(event.xdata)
        if 0 <= phase < len(counts) and counts[phase] is not None:
            count = int(counts[phase])
            detail = f"{count} valid wall samples" if count else "No valid wall samples"
            hint = f"Phase {phase + 1}/{len(counts)} · {detail}"
    if event.canvas.toolTip() != hint:
        event.canvas.setToolTip(hint)


def move_phase_cursor(window):
    cache = getattr(window, "_plane_curve_artists", None)
    if cache is None or not window.canvas_pwv.isVisible() or cache["axes"] not in window.fig_pwv.axes:
        return
    values = cache["values"]
    phase = int(np.clip(window.workspace.current_t, 0, max(0, len(values)-1)))
    _position_cursor(window, cache, phase)


_ANALYSIS_MODE_ITEMS = [
    ("PWV", "pwv"),
    ("Plane Curve", "plane_curve"),
    ("Centerline Pressure", "centerline_pressure"),
    ("Plane Pressure Difference", "plane_pressure_difference"),
]


def _flowrate_display_curve(values, order=3):
    values = np.asarray(values, dtype=float).reshape(-1)
    phases = np.arange(values.size, dtype=float)
    if values.size < 2 or int(order) <= 1:
        return phases, values
    dense_phases = np.linspace(0.0, values.size - 1, (values.size - 1) * 16 + 1)
    dense_values = np.full(dense_phases.shape, np.nan)
    finite_indices = np.flatnonzero(np.isfinite(values))
    for run in np.split(finite_indices, np.flatnonzero(np.diff(finite_indices) > 1) + 1):
        if run.size == 0:
            continue
        start, stop = int(run[0]) * 16, int(run[-1]) * 16 + 1
        if run.size == 1:
            dense_values[start] = values[run[0]]
            continue
        degree = min(max(1, int(order)), 3, run.size - 1)
        spline = make_interp_spline(phases[run], values[run], k=degree)
        dense_values[start:stop] = spline(dense_phases[start:stop])
    return dense_phases, dense_values


class MeasurementPlotsMixin:
    def _configure_pwv(self):
        self._open_action_settings(StepId.COMPUTE_PWV, partial(self._run_single_step, StepId.COMPUTE_PWV))

    def _build_pwv_dock(self):
        self.pwv_dock = QtWidgets.QDockWidget("Measurements", self)
        self.pwv_dock.setObjectName("PWVDock")
        panel = QtWidgets.QWidget(self)
        layout = QtWidgets.QVBoxLayout(panel)
        layout.setContentsMargins(12, 12, 12, 10)
        layout.setSpacing(10)
        self.measurements_panel = panel

        mode_row = QtWidgets.QHBoxLayout()
        mode_row.addWidget(QtWidgets.QLabel("Display"))
        self.combo_analysis_mode = QtWidgets.QComboBox()
        for label, value in _ANALYSIS_MODE_ITEMS:
            self.combo_analysis_mode.addItem(label, value)
        self.combo_analysis_mode.setCurrentIndex(self.combo_analysis_mode.findData("plane_curve"))
        self.combo_analysis_mode.currentIndexChanged.connect(self._on_analysis_mode_changed)
        mode_row.addWidget(self.combo_analysis_mode, 1)
        layout.addLayout(mode_row)

        self.analysis_controls_stack = ContextStack()

        pwv_controls = QtWidgets.QWidget(self)
        pwv_row = QtWidgets.QHBoxLayout(pwv_controls)
        pwv_row.setContentsMargins(0, 0, 0, 0)
        pwv_row.addWidget(QtWidgets.QLabel("PWV Group"))
        self.combo_pwv_group = QtWidgets.QComboBox()
        self.combo_pwv_group.currentIndexChanged.connect(self._on_pwv_group_changed)
        pwv_row.addWidget(self.combo_pwv_group, 1)
        self.btn_configure_pwv = QtWidgets.QPushButton("Set up PWV…")
        self.btn_configure_pwv.clicked.connect(self._configure_pwv)
        pwv_row.addWidget(self.btn_configure_pwv)
        self.analysis_controls_stack.addWidget(pwv_controls)

        curve_controls = QtWidgets.QWidget(self)
        curve_layout = QtWidgets.QVBoxLayout(curve_controls)
        curve_layout.setContentsMargins(0, 0, 0, 0)
        curve_row = QtWidgets.QHBoxLayout()
        curve_row.addWidget(QtWidgets.QLabel("Metric"))
        self.combo_plane_curve_metric = QtWidgets.QComboBox()
        self.combo_plane_curve_metric.currentIndexChanged.connect(self._on_plane_curve_metric_changed)
        curve_row.addWidget(self.combo_plane_curve_metric, 1)
        curve_layout.addLayout(curve_row)
        self.btn_recompute_curve = QtWidgets.QPushButton()
        self.btn_recompute_curve.clicked.connect(self._recompute_curve)
        self.btn_recompute_curve.hide()
        curve_layout.addWidget(self.btn_recompute_curve)
        self.analysis_controls_stack.addWidget(curve_controls)

        pressure_controls = QtWidgets.QWidget(self)
        pressure_row = QtWidgets.QHBoxLayout(pressure_controls)
        pressure_row.setContentsMargins(0, 0, 0, 0)
        pressure_row.addWidget(QtWidgets.QLabel("Path"))
        self.combo_centerline_pressure_path = QtWidgets.QComboBox()
        self.combo_centerline_pressure_path.currentIndexChanged.connect(self._on_centerline_pressure_path_changed)
        pressure_row.addWidget(self.combo_centerline_pressure_path, 1)
        self.analysis_controls_stack.addWidget(pressure_controls)
        pair_controls = QtWidgets.QWidget(self)
        pair_row = QtWidgets.QFormLayout(pair_controls)
        pair_row.setContentsMargins(0, 0, 0, 0)
        self.combo_pressure_pair = QtWidgets.QComboBox()
        self.combo_pressure_pair.setToolTip("Saved pressure comparisons: first plane minus second plane")
        self.combo_pressure_pair.currentIndexChanged.connect(self._on_pressure_pair_changed)
        pair_row.addRow("Plane pair", self.combo_pressure_pair)
        self.combo_pressure_method = QtWidgets.QComboBox()
        from pingu.ui.panels.pressure_comparisons import PAIR_METHODS, PAIR_METHOD_HELP
        for key, title in PAIR_METHODS.items():
            self.combo_pressure_method.addItem(title, key)
            self.combo_pressure_method.setItemData(self.combo_pressure_method.count() - 1,
                                                   PAIR_METHOD_HELP[key], QtCore.Qt.ToolTipRole)
        self.combo_pressure_method.currentIndexChanged.connect(self._on_pressure_method_changed)
        pair_row.addRow("Pressure method", self.combo_pressure_method)
        pair_row.setRowWrapPolicy(QtWidgets.QFormLayout.WrapAllRows)
        self.analysis_controls_stack.addWidget(pair_controls)

        for combo in (self.combo_analysis_mode, self.combo_pwv_group, self.combo_plane_curve_metric,
                      self.combo_centerline_pressure_path, self.combo_pressure_pair, self.combo_pressure_method):
            combo.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)

        self.analysis_controls_stack.add_to(layout)

        self.label_pwv_status = MeasurementSummary()
        self.label_pwv_status.parametersRequested.connect(lambda: self._open_action_settings("measurements"))
        layout.addWidget(self.label_pwv_status)

        self.fig_pwv = Figure(figsize=(4.2, 5.4), dpi=90, facecolor=analysis_palette(self)["panel"])
        self.canvas_pwv = FigureCanvas(self.fig_pwv)
        from pingu.ui.panels.plots import wall_sample_tooltip
        self.canvas_pwv.mpl_connect("motion_notify_event", wall_sample_tooltip)
        self.canvas_pwv.mpl_connect("draw_event", partial(_capture_curve_background, self))
        self.canvas_pwv.setMinimumHeight(230)
        self.canvas_pwv.setMaximumHeight(280)
        for target in (panel, self.canvas_pwv, self.btn_measurements):
            target.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
            target.customContextMenuRequested.connect(lambda _pos: self._open_action_settings("measurements"))
        panel._settings_shortcut = QtGui.QShortcut(QtGui.QKeySequence("Shift+F10"), panel)
        panel._settings_shortcut.setContext(QtCore.Qt.WidgetWithChildrenShortcut)
        panel._settings_shortcut.activated.connect(lambda: self._open_action_settings("measurements"))
        self.btn_measurements.setToolTip("Open measurements; right-click for curve parameters")
        self.canvas_pwv.mpl_connect(
            "resize_event", lambda event: style_analysis_figure(self)
            if event.width >= 160 and event.height >= 160 else None)
        layout.addWidget(self.label_pwv_status.pinned)
        layout.addWidget(self.canvas_pwv, 1)

        self.pwv_dock.setFeatures(QtWidgets.QDockWidget.DockWidgetClosable)
        self.pwv_dock.visibilityChanged.connect(self._on_measurement_visibility_changed)
        self.pwv_dock.setWidget(panel)
        self._sync_analysis_controls()

    def _on_measurement_visibility_changed(self, visible):
        if visible:
            self._refresh_analysis_panel()
        self.btn_measurements.setVisible(not visible and not self.selection_tabs.isHidden()
                                         and self.selection_tabs.currentIndex() in {0, 1})
        self._queue_detail_refresh()

    def _analysis_mode(self):
        value = self.combo_analysis_mode.currentData() if hasattr(self, "combo_analysis_mode") else "pwv"
        return str(value or "pwv")

    def _sync_analysis_controls(self):
        if not hasattr(self, "analysis_controls_stack"):
            return
        index_map = {value: idx for idx, (_label, value) in enumerate(_ANALYSIS_MODE_ITEMS)}
        self.analysis_controls_stack.setCurrentIndex(index_map.get(self._analysis_mode(), 0))

    def _on_analysis_mode_changed(self, _index=None):
        self._queue_detail_refresh()
        self._sync_analysis_controls()
        self._refresh_analysis_panel()

    def _on_pwv_group_changed(self, _index=None):
        self._refresh_analysis_panel()

    def _flowrate_spline_order(self):
        cfg = (getattr(self.workspace, "render_settings", {}) or {}).get("measurements", {}) or {}
        if not isinstance(cfg, dict):
            return 3
        try:
            return min(3, max(1, int(cfg.get("flowrate_spline_order", 3))))
        except (TypeError, ValueError):
            return 3

    def _on_plane_curve_metric_changed(self, _index=None):
        self._refresh_analysis_panel()

    def _on_centerline_pressure_path_changed(self, _index=None):
        self._refresh_analysis_panel()

    def _refresh_centerline_pressure_path_selector(self):
        if not hasattr(self, "combo_centerline_pressure_path"):
            return
        current = self.combo_centerline_pressure_path.currentData()
        profiles = list(self.workspace.derived.centerline_pressure_profiles or [])
        self.combo_centerline_pressure_path.blockSignals(True)
        self.combo_centerline_pressure_path.clear()
        for idx, item in enumerate(profiles):
            path_index = int(item.get("path_index", idx))
            peak = item.get("pressure_drop_peak_Pa")
            peak_text = f'{float(peak):.3g} Pa' if peak is not None and np.isfinite(peak) else 'drop unavailable'
            self.combo_centerline_pressure_path.addItem(f"Path {path_index} ({peak_text})", path_index)
        self.combo_centerline_pressure_path.setEnabled(bool(profiles))
        if profiles:
            target = 0
            for idx, item in enumerate(profiles):
                if int(item.get("path_index", idx)) == int(current if current is not None else -1):
                    target = idx
                    break
            self.combo_centerline_pressure_path.setCurrentIndex(target)
        self.combo_centerline_pressure_path.blockSignals(False)

    def _selected_centerline_pressure_profile(self):
        path_index = self.combo_centerline_pressure_path.currentData() if hasattr(self, "combo_centerline_pressure_path") else None
        profiles = list(self.workspace.derived.centerline_pressure_profiles or [])
        if path_index is None and profiles:
            return profiles[0]
        for item in profiles:
            if int(item.get("path_index", -1)) == int(path_index):
                return item
        return None

    def _plot_centerline_pressure(self):
        profile = self._selected_centerline_pressure_profile()
        if profile is None:
            self.label_pwv_status.setText("No centerline pressure profile available.")
            self._clear_pwv_axes("Run relative pressure to populate centerline pressure drop.", title="Centerline Pressure")
            return
        distances = np.asarray(profile.get("distances_mm", []), dtype=float).reshape(-1)
        pressure_t = list(profile.get("relative_pressure_Pa_t", []) or [])
        drop_t = np.asarray(profile.get("pressure_drop_Pa_t", []), dtype=float).reshape(-1)
        current_t = int(np.clip(self.workspace.current_t, 0, max(0, len(pressure_t) - 1)))
        values = np.asarray(pressure_t[current_t] if current_t < len(pressure_t) else [], dtype=float).reshape(-1)
        self.fig_pwv.clear()
        ax = self.fig_pwv.add_subplot(211)
        ax_drop = self.fig_pwv.add_subplot(212)
        if distances.size and values.size == distances.size:
            ax.plot(distances, values, color=analysis_palette(self)["curve"], linewidth=1.65)
            ax.scatter([distances[0], distances[-1]], [values[0], values[-1]], color=analysis_palette(self)["curve"], s=20, zorder=4)
            ax.set_xlabel("Distance Along Centerline (mm)")
            ax.set_ylabel("Relative Pressure (Pa)")
            ax.set_title(f"Path {int(profile.get('path_index', -1))}: Relative Pressure at t={current_t}")
            ax.grid(True, alpha=0.25)
        else:
            ax.text(0.5, 0.5, "No centerline samples", ha="center", va="center", transform=ax.transAxes)
            ax.set_xticks([])
            ax.set_yticks([])
        phases = np.arange(drop_t.size, dtype=float)
        if drop_t.size:
            ax_drop.plot(phases, drop_t, color=analysis_palette(self)["curve"], marker="o", linewidth=1.65, markersize=2.5, markerfacecolor=analysis_palette(self)["panel"])
            ax_drop.axvline(current_t, color=analysis_palette(self)["cursor"], linestyle=(0, (2, 4)), linewidth=.8)
            ax_drop.scatter([current_t], [drop_t[min(current_t, drop_t.size - 1)]], color=analysis_palette(self)["curve"], s=24, zorder=4)
            ax_drop.set_xlabel("Cardiac Phase")
            ax_drop.set_ylabel("Pressure Drop (Pa)")
            ax_drop.set_title("Centerline Pressure Drop")
            ax_drop.grid(True, alpha=0.25)
        else:
            ax_drop.text(0.5, 0.5, "No pressure-drop series", ha="center", va="center", transform=ax_drop.transAxes)
            ax_drop.set_xticks([])
            ax_drop.set_yticks([])
        style_analysis_figure(self)
        self.canvas_pwv.draw_idle()
        def pressure_text(value):
            return f'{float(value):.4g} Pa' if value is not None and np.isfinite(value) else 'Unavailable'
        current_drop = drop_t[min(current_t, drop_t.size - 1)] if drop_t.size else None
        lines = [
            f"Path {int(profile.get('path_index', -1))}   Current phase: {current_t}",
            f"Current drop: {pressure_text(current_drop)}   Mean drop: {pressure_text(profile.get('pressure_drop_mean_Pa'))}   Peak |drop|: {pressure_text(profile.get('pressure_drop_peak_Pa'))}",
        ]
        self.label_pwv_status.set_measurement(
            f"Path {int(profile.get('path_index', -1))}", f"Phase {current_t} · Pressure drop",
            pressure_text(current_drop).removesuffix(" Pa"), "Pa",
            [("Mean", pressure_text(profile.get("pressure_drop_mean_Pa"))),
             ("Peak |drop|", pressure_text(profile.get("pressure_drop_peak_Pa")))],
            plain_text="\n".join(lines))

    def _selected_pwv_result(self):
        idx = self.combo_pwv_group.currentData()
        results = list(self.workspace.derived.pwv_results or [])
        if idx is None:
            return None
        try:
            idx = int(idx)
        except Exception:
            return None
        if not (0 <= idx < len(results)):
            return None
        return results[idx]

    def _selected_plane_metric(self):
        plane_idx = int(getattr(self, "_selected_plane_index", -1))
        if not (0 <= plane_idx < len(self.workspace.planes)):
            return -1, None
        metric = self._plane_display_metric(plane_idx)
        if not metric:
            return plane_idx, None
        return plane_idx, dict(metric)

    def _available_plane_curve_series(self, metric):
        return measurement_options(metric)

    def _refresh_plane_curve_metric_options(self):
        current_key = self.combo_plane_curve_metric.currentData() if hasattr(self, "combo_plane_curve_metric") else None
        plane_idx, metric = self._selected_plane_metric()
        previous = previous_curve_metric(self.workspace, plane_idx)
        options = self._available_plane_curve_series(dict(previous, **{
            key: value for key, value in (metric or {}).items() if value is not None}))
        if not hasattr(self, "combo_plane_curve_metric"):
            return options
        self.combo_plane_curve_metric.blockSignals(True)
        self.combo_plane_curve_metric.clear()
        for key, label in options:
            self.combo_plane_curve_metric.addItem(label, key)
            reason = measurement_unavailable_reason(self.workspace, plane_idx, metric, key)
            self.combo_plane_curve_metric.setItemData(self.combo_plane_curve_metric.count()-1, reason or label, QtCore.Qt.ToolTipRole)
        self.combo_plane_curve_metric.setEnabled(bool(options))
        if options:
            target_idx = 0
            for idx, (key, _label) in enumerate(options):
                if key == current_key:
                    target_idx = idx
                    break
            self.combo_plane_curve_metric.setCurrentIndex(target_idx)
        self.combo_plane_curve_metric.blockSignals(False)
        return options

    def _clear_pwv_axes(self, message="No analysis available.", title="Analysis"):
        from textwrap import fill
        width = max(26, min(64, int(self.canvas_pwv.width()/7.5)))
        token = (str(message), str(title), width)
        if getattr(self, "_empty_analysis_token", None) == token and len(self.fig_pwv.axes) == 1 and not self.fig_pwv.axes[0].lines:
            return
        self._empty_analysis_token = token
        self.fig_pwv.clear()
        ax = self.fig_pwv.add_subplot(111)
        ax.set_title(str(title))
        ax.set_xticks([])
        ax.set_yticks([])
        wrapped = "\n".join(fill(line, width=width) for line in str(message).splitlines())
        ax.text(0.5, 0.5, wrapped, ha="center", va="center", transform=ax.transAxes)
        style_analysis_figure(self)
        self.canvas_pwv.draw_idle()

    def _plot_pwv_result(self, result):
        if result is None:
            self.label_pwv_status.setText("No PWV results.")
            self._clear_pwv_axes("Compute PWV\nto populate this view.", title="PWV")
            return
        self.fig_pwv.clear()
        self.ax_pwv = self.fig_pwv.add_subplot(211)
        self.ax_pwv_flow = self.fig_pwv.add_subplot(212)
        plot_color = str(self.workspace.pwv_params.plot_color or "#2b8a3e")
        fit_color = str(self.workspace.pwv_params.fit_color or "#f08c00")
        _plot_pwv_axes(self.ax_pwv, result, color=plot_color, fit_color=fit_color)
        _plot_plane_flowrate_axes(self.ax_pwv_flow, result, color=plot_color)

        status = str(result.get("status", "") or "unknown")
        valid_count = int(result.get("valid_plane_count", 0) or 0)
        plane_count = int(result.get("plane_count", 0) or 0)
        longest_path = result.get("longest_path_length_mm")
        pwv = result.get("pwv_m_s")
        fit_r2 = result.get("fit_r2")
        tt_method = str(result.get("transit_time_method", "") or "")
        foot_method = str(result.get("foot_method", "") or "")
        lines = [f"Status: {status}   Valid planes: {valid_count}/{plane_count}"]
        extras = []
        if pwv is not None:
            extras.append(f"PWV: {float(pwv):.4g} m/s")
        if tt_method:
            extras.append(f"TT: {tt_method}")
        if foot_method and tt_method == "foot_to_foot":
            extras.append(f"Foot: {foot_method}")
        if fit_r2 is not None:
            extras.append(f"R2: {float(fit_r2):.3f}")
        if longest_path is not None:
            extras.append(f"Path length: {float(longest_path):.1f} mm")
        if extras:
            lines.append("   ".join(extras))
        message = str(result.get("message", "") or "")
        if message:
            lines.append(message)
        plot_file = str(result.get("plot_file", "") or "")
        if plot_file:
            lines.append(f"Plot file: {plot_file}")
        plot_error = str(result.get("plot_error", "") or "")
        if plot_error:
            lines.append(f"Plot error: {plot_error}")
        flags = [str(flag).replace("_", " ") for flag in result.get("quality_flags", [])]
        timing = []
        for key, title in (("fitted_delay_ms", "Fitted delay"), ("original_sample_interval_ms", "Acquired interval")):
            value = result.get(key)
            if value is not None and np.isfinite(value):
                timing.append((title, f"{value:.2g} ms"))
        lines.extend(f"{title}: {value}" for title, value in timing)
        lines.extend(flags)
        self.label_pwv_status.set_measurement(
            "", f"{status} · {valid_count}/{plane_count} valid planes",
            f"{float(pwv):.4g}" if pwv is not None and np.isfinite(pwv) else "—", "m/s",
            [("Fit R²", f"{float(fit_r2):.3f}" if fit_r2 is not None and np.isfinite(fit_r2) else "—"),
             ("Path length", f"{float(longest_path):.1f} mm" if longest_path is not None else "—"), *timing],
            notes="\n".join(value for value in (message, *flags, plot_error) if value), plain_text="\n".join(lines))
        style_analysis_figure(self)
        self.canvas_pwv.draw_idle()

    def _recompute_curve(self):
        index, metric = self._selected_plane_metric()
        if index < 0 or self._edit_mode or self._plane_edit_session or self.workspace.needs_dual_venc_reconstruction():
            return
        action = "recalculating plane measurements"
        if self._pipeline_running_guard(action) or self._dicom_conversion_guard(action) or self._pathline_running_guard(action):
            return
        ws = self.workspace
        previous = previous_curve_metric(ws, index, self.combo_plane_curve_metric.currentData())
        velocity_changed = previous.get("velocity_revision", 0) != ws.input_state.metadata.get("velocity_revision", 0)
        from pingu.core.plane_state import metric_family
        stale = set(ws.input_state.metadata.get("stale_metric_families", []))
        family = metric_family(str(self.combo_plane_curve_metric.currentData()))
        families = stale if velocity_changed else stale.intersection([family])
        if not velocity_changed and not families:
            self._schedule_plane_calculation(index)
            return
        self._sync_params_to_ws()
        steps, options = [], {}
        if families and ws.has_segmentation():
            steps.append(StepId.COMPUTE_DERIVED_METRICS)
            options[steps[0]] = {"selected_families": sorted(families)}
        if not steps or not families.intersection({"wss", "pressure", "tke"}):
            steps.append(StepId.COMPUTE_PLANE_METRICS)
        if velocity_changed and ws.pwv_params.enabled and any(
                result.get("validity") == "stale" for result in ws.derived.pwv_results):
            steps.append(StepId.COMPUTE_PWV)
        self._start_pipeline_task(steps, "Recalculate affected metrics", step_options=options)

    def _plot_plane_curve(self):
        self.btn_recompute_curve.hide()
        plane_idx, metric = self._selected_plane_metric()
        if plane_idx < 0:
            self.label_pwv_status.setText("No plane selected.")
            self._clear_pwv_axes("Select a plane to inspect a cardiac-phase curve.", title="Plane Curve")
            return
        plane = self.workspace.planes[plane_idx]
        plane_name = plane.display_name or f"Plane {plane_idx}"
        options = self._refresh_plane_curve_metric_options()
        if not options:
            self.label_pwv_status.setText(f"{plane_name} has no time-resolved metric series.")
            self._clear_pwv_axes("Run plane metrics to populate plane curves.", title="Plane Curve")
            return
        series_key = self.combo_plane_curve_metric.currentData()
        label_map = dict(options)
        series_label = label_map.get(str(series_key), str(series_key or "Metric"))
        reason = measurement_unavailable_reason(self.workspace, plane_idx, metric, series_key)
        if reason:
            from pingu.core.plane_state import metric_family
            previous = previous_curve_metric(self.workspace, plane_idx, series_key)
            family = metric_family(str(series_key))
            stale_field = (family in self.workspace.input_state.metadata.get("stale_metric_families", [])
                           or previous.get("field_validity", {}).get(family) == "stale")
            stale = bool(previous) and (previous.get("_historical_curve") or metric_validity(plane, previous) == "stale" or stale_field)
            if stale:
                reason = previous.get("stale_reason") or (reason if stale_field else "Plane geometry or contour changed")
                if self._plane_edit_session:
                    reason = "Plane edit in progress. Preview updates after the gesture."
                else:
                    velocity_changed = previous.get("velocity_revision", 0) != self.workspace.input_state.metadata.get("velocity_revision", 0)
                    stale_volume = family in self.workspace.input_state.metadata.get("stale_metric_families", [])
                    self.btn_recompute_curve.setText("Recalculate affected metrics" if velocity_changed or stale_volume else "Recalculate this plane")
                    self.btn_recompute_curve.show()
                series = previous.get(series_key)
                if series is not None and np.asarray(series).size:
                    update_plane_curve(self, plane_idx, previous, series_key, series_label, _flowrate_display_curve, historical=True)
                    self.label_pwv_status.setText(f"{plane_name} · Previous result\n{reason}")
                    return
            self.label_pwv_status.setText(f"{plane_name} · {series_label}\n{reason}")
            self._clear_pwv_axes(reason, title=series_label)
            return
        values = update_plane_curve(self, int(plane_idx), metric, series_key, series_label, _flowrate_display_curve)
        current_t = int(np.clip(self.workspace.current_t, 0, max(0, values.size-1)))
        if not np.any(np.isfinite(values)):
            self.label_pwv_status.setText("Not assessable: no valid ROI samples.")
            self._clear_pwv_axes("No valid ROI samples for this measurement.", title="Plane Curve")
            return

        path_idx = int(metric.get("path_index", getattr(plane, "path_index", -1)))
        path_dir = str(metric.get("path_direction", "") or "")
        finite = values[np.isfinite(values)]
        def display_number(value):
            return "—" if value is None or not np.isfinite(float(value)) else f"{float(value):.4g}"
        complete = bool(np.all(np.isfinite(values)))
        parts = series_label.rsplit(" (", 1)
        unit = parts[1].rstrip(")") if len(parts) == 2 else ""
        context = f"Path {path_idx}" + (f" · {path_dir}" if path_dir else "")
        context += f" · Phase {current_t + 1}/{values.size}"
        if metric.get('_preview'):
            context += ' · Flow preview'
        note = "" if complete else "Incomplete cycle · unavailable phases remain gaps."
        counts = metric.get("wss_wall_valid_sample_count_t")
        if series_key.startswith("wss_wall_") and counts is not None and len(counts) == values.size:
            note = (f"{int(counts[current_t])} valid wall samples in this phase · "
                    f"{finite.size}/{values.size} phases available")
        self.label_pwv_status.set_measurement(
            "", "", display_number(values[current_t]), unit,
            [("Min", display_number(np.min(finite))),
             ("Mean", display_number(np.mean(finite))),
             ("Max", display_number(np.max(finite)))],
            notes=note,
            plain_text="\n".join([
                f"{plane_name} | Path {path_idx}", context, f"Metric: {series_label}",
                f"Current: {display_number(values[current_t])} {unit}",
                f"Min: {display_number(np.min(finite))} | Mean: {display_number(np.mean(finite))} | Max: {display_number(np.max(finite))}",
            ]),
        )

    def _refresh_pwv_group_selector(self):
        results = list(self.workspace.derived.pwv_results or [])
        current_name = ""
        current = self._selected_pwv_result()
        if current is not None:
            current_name = str(current.get("name", "") or "")
        self.combo_pwv_group.blockSignals(True)
        self.combo_pwv_group.clear()
        for idx, result in enumerate(results):
            name = str(result.get("name", f"group_{idx}") or f"group_{idx}")
            status = str(result.get("status", "") or "")
            pwv = result.get("pwv_m_s")
            label = name
            if pwv is not None:
                label = f"{name} ({float(pwv):.3g} m/s)"
            elif status:
                label = f"{name} [{status}]"
            self.combo_pwv_group.addItem(label, int(idx))
        self.combo_pwv_group.setEnabled(bool(results))
        if results:
            target_idx = 0
            if current_name:
                for idx, result in enumerate(results):
                    if str(result.get("name", "") or "") == current_name:
                        target_idx = idx
                        break
            self.combo_pwv_group.setCurrentIndex(target_idx)
        self.combo_pwv_group.blockSignals(False)

    def _refresh_analysis_panel(self):
        self._refresh_pressure_comparisons()
        if hasattr(self, "pwv_dock") and not self.pwv_dock.isVisible():
            return
        self._sync_analysis_controls()
        self._refresh_pwv_group_selector()
        self._refresh_centerline_pressure_path_selector()
        mode = self._analysis_mode()
        if mode == "pwv":
            self._plot_pwv_result(self._selected_pwv_result())
        elif mode == "plane_curve":
            self._plot_plane_curve()
        elif mode == "centerline_pressure":
            self._plot_centerline_pressure()
        elif mode == "plane_pressure_difference":
            self._plot_plane_pressure_difference()
        else:
            self._plot_plane_curve()
        plane_index, metric = self._selected_plane_metric()
        keys = pinned_metric_keys(self.workspace)
        rows = pinned_metric_rows(metric, keys) if mode == "plane_curve" or plane_index >= 0 else []
        heading = "Cycle summary"
        if mode != "plane_curve" and 0 <= plane_index < len(self.workspace.planes):
            name = self.workspace.planes[plane_index].display_name or f"Plane {plane_index}"
            heading = f"{name} · Cycle summary"
        self.label_pwv_status.set_pinned_metrics(heading, [] if mode == "plane_pressure_difference" else rows)
        self._queue_detail_refresh()

    def _refresh_pwv_plot(self):
        self._refresh_plane_curve_metric_options()
        self._refresh_analysis_panel()
