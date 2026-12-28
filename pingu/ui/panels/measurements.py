from PySide6 import QtCore, QtGui, QtWidgets
import numpy as np

from pingu.core.plane_state import metric_family, metric_validity, selected_metric
from pingu.quality import _peak_flow_rate


_FLOW_CURVES = [
    ("flowrate_signed_mL_s", "Flowrate (mL/s)"),
    ("effective_area_mm2", "Effective Area (mm²)"),
    ("meanv_signed_cm_s_t", "Mean Velocity (cm/s)"),
    ("peakv_cm_s_t", "Peak Velocity (cm/s)"),
]
_DERIVED_CURVES = [
    ("wss_wall_mean_Pa_t", "WSS Mean (Pa)"),
    ("tke_mean_J_m3_t", "TKE Mean (J/m³)"),
    ("pressure_gradient_mag_mean_Pa_m_t", "Pressure Gradient Mean (kPa/m)"),
    ("relative_pressure_mean_Pa_t", "Relative Pressure Mean (Pa)"),
]


PLANE_CYCLE_OPTIONS = [
    ('netflow_mL_beat', 'Net Flow Magnitude (mL/beat)'),
    ('netflow_forward_mL_beat', 'Forward Volume (mL/beat)'),
    ('netflow_reverse_mL_beat', 'Reverse Volume (mL/beat)'),
    ('net_netflow_signed_mL_beat', 'Signed Net Volume (mL/beat)'),
    ('reflux_fraction', 'Reflux Fraction'),
]


def remember_unsampled_curves(workspace, index, updated, reason):
    plane = workspace.planes[index]
    previous = selected_metric(workspace, index, current_only=False) or {}
    history = dict(getattr(plane, "_previous_display_curves", {}))
    for key, _label in _DERIVED_CURVES:
        if updated.get(key) is not None:
            history.pop(key, None)
        elif previous.get(key) is not None:
            history[key] = {
                key: previous[key],
                "stale_reason": previous.get("stale_reason") or reason,
                "velocity_revision": previous.get("velocity_revision", 0),
                "sample_valid_t": previous.get("sample_valid_t", []),
                "wss_wall_valid_sample_count_t": previous.get("wss_wall_valid_sample_count_t"),
            }
    plane._previous_display_curves = history


def previous_curve_metric(workspace, index, key=None):
    previous = selected_metric(workspace, index, current_only=False) or {}
    if not 0 <= index < len(workspace.planes):
        return previous
    history = getattr(workspace.planes[index], "_previous_display_curves", {})
    if key is not None:
        if previous.get(key) is None and key in history:
            return dict(history[key], _historical_curve=True)
        return previous
    return {**{k: record[k] for k, record in history.items()},
            **{k: value for k, value in previous.items() if value is not None}}


def measurement_options(metric):
    metric = metric or {}
    return _FLOW_CURVES + [(key, label) for key, label in _DERIVED_CURVES if metric.get(key) is not None]


def measurement_unavailable_reason(workspace, plane_index, metric, key):
    if not 0 <= int(plane_index) < len(workspace.planes):
        return 'Select a plane in the Browser or 3D View.'
    plane = workspace.planes[int(plane_index)]
    preview = bool(metric and metric.get('_preview'))
    original = metric if preview else plane.metrics or metric or {}
    if not metric or (not preview and original and metric_validity(plane, original) != 'current'):
        return 'Flow preview is updating. Apply fixes the plane and updates its measurements.'
    family = metric_family(key)
    if preview and family:
        return 'Derived plane measurements update after applying the draft.'
    stale = workspace.input_state.metadata.get('stale_metric_families', [])
    if family and (family in stale or original.get('field_validity', {}).get(family) == 'stale'):
        return f'{family.upper()} results are stale. Run Hemodynamics → Advanced Metrics, then update plane metrics.'
    value = metric.get(key)
    if key in dict(PLANE_CYCLE_OPTIONS) and not metric.get('cycle_integral_assessable', True):
        return 'Some cardiac phases have no retained samples. Review the ROI and measurement noise settings.'
    if value is None:
        fields = {'pressure': workspace.derived.pressure_gradient_array if key.startswith('pressure_gradient_')
                  else workspace.derived.relative_pressure_array,
                  'wss': workspace.derived.wss_surfaces, 'tke': workspace.derived.tke_array}
        field = fields.get(family)
        exists = bool(len(field)) if isinstance(field, (list, tuple)) else field is not None
        if family and not exists:
            return f'{family.upper()} is unavailable. Run Hemodynamics → Advanced Metrics for this family if supported by the input.'
        if family:
            return f'Volume {family.upper()} exists; Apply ROI or run plane metrics to sample it on this plane.'
        return 'Calculate plane metrics for this plane.'
    values = np.asarray(value, dtype=float).reshape(-1)
    if values.size and np.any(np.isfinite(values)):
        return ''
    if family == 'wss' and 'wss_wall_valid_sample_count_t' in metric:
        return 'No valid wall samples on this plane in any phase. Check the contour and WSS surface coverage.'
    if family == 'pressure':
        counts = metric.get('relative_pressure_valid_cell_count_t' if key.startswith('relative_pressure_')
                            else 'pressure_gradient_valid_cell_count_t', [])
        if len(counts) and not np.any(np.asarray(counts) > 0):
            return 'The plane ROI has no valid pressure support. Check the contour and the pressure support region.'
    return 'This plane has no finite samples for this measurement. Check the ROI in each phase.'


DEFAULT_PINNED_METRICS = ("net_flow", "signed_net_flow", "forward_flow", "reverse_flow", "mean_velocity", "peak_velocity", "peak_flow")

PINNED_METRICS = (
    ("net_flow", "Net flow", "mL/beat", "netflow_mL_beat"),
    ("signed_net_flow", "Signed net flow", "mL/beat", "net_netflow_signed_mL_beat"),
    ("forward_flow", "Forward flow", "mL/beat", "netflow_forward_mL_beat"),
    ("reverse_flow", "Reverse flow", "mL/beat", "netflow_reverse_mL_beat"),
    ("mean_velocity", "Mean velocity", "cm/s", "meanv_signed_cm_s"),
    ("peak_velocity", "Peak velocity", "cm/s", "peakv_cm_s"),
    ("peak_flow", "Peak flow", "mL/s", None),
    ("mean_area", "Mean area", "mm²", "area_mm2"),
    ("reflux_fraction", "Reflux fraction", "%", "reflux_fraction"),
    ("mean_wss", "Mean WSS", "Pa", "wss_wall_mean_Pa"),
    ("peak_wss", "Peak WSS", "Pa", "wss_wall_peak_Pa_t"),
    ("mean_tke", "Mean TKE", "J/m³", "tke_mean_J_m3"),
    ("peak_tke", "Peak TKE", "J/m³", "tke_peak_J_m3_t"),
    ("mean_pg", "Mean pressure gradient", "kPa/m", "pressure_gradient_mag_mean_Pa_m"),
    ("peak_pg", "Peak pressure gradient", "kPa/m", "pressure_gradient_mag_peak_Pa_m_t"),
    ("mean_relative_pressure", "Mean relative pressure", "Pa", "relative_pressure_mean_Pa"),
    ("peak_relative_pressure", "Peak |relative pressure|", "Pa", "relative_pressure_peak_Pa_t"),
)


def pinned_metric_keys(workspace):
    cfg = (getattr(workspace, "render_settings", {}) or {}).get("measurements", {})
    value = cfg.get("pinned_metrics", DEFAULT_PINNED_METRICS) if isinstance(cfg, dict) else DEFAULT_PINNED_METRICS
    if not isinstance(value, (list, tuple)):
        value = DEFAULT_PINNED_METRICS
    allowed = {item[0] for item in PINNED_METRICS}
    return list(dict.fromkeys(key for key in value if isinstance(key, str) and key in allowed))


def pinned_metric_rows(metric, keys):
    metric = metric or {}
    valid = metric.get("sample_valid_t")
    complete = metric.get("sampling_status") not in {"partial", "not_assessable"}
    if valid is not None:
        complete = complete and bool(np.all(np.asarray(valid, dtype=bool)))
    catalog = {item[0]: item[1:] for item in PINNED_METRICS}
    rows = []
    for key in keys:
        if key not in catalog:
            continue
        name, unit, field = catalog[key]
        value = None
        counts = metric.get("wss_wall_valid_sample_count_t") if key in {"mean_wss", "peak_wss"} else None
        if counts is not None and complete:
            series_key = "wss_wall_peak_Pa_t" if key == "peak_wss" else "wss_wall_mean_Pa_t"
            series = np.asarray(metric.get(series_key, []), dtype=float).reshape(-1)
            finite = series[np.isfinite(series)]
            if finite.size:
                value = np.max(finite) if key == "peak_wss" else np.mean(finite)
            if finite.size < len(counts):
                name = f"{name} ({finite.size}/{len(counts)} phases)"
        elif complete:
            if key == "peak_flow":
                value = _peak_flow_rate(metric)
            elif key == "mean_velocity" and field not in metric and metric.get("meanv_cm_s") is not None:
                value = float(metric["meanv_cm_s"]) * float(metric.get("forward_sign", 1))
            elif field in metric and metric[field] is not None:
                try:
                    values = np.asarray(metric[field], dtype=float).reshape(-1)
                    if values.size and np.all(np.isfinite(values)):
                        value = float(np.max(np.abs(values))) if key.startswith("peak_") else float(np.mean(values))
                        if key == "reflux_fraction":
                            value *= 100.0
                except (TypeError, ValueError):
                    pass
        if value is not None and field and field.startswith("pressure_gradient_"):
            value *= 1e-3
        text = f"{float(value):.4g}" if value is not None and np.isfinite(value) else "—"
        rows.append((name, text, unit))
    return rows


class MeasurementSummary(QtWidgets.QFrame):
    parametersRequested = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("measurementSummary")
        self._text = ""
        self._base_text = ""
        self._pinned_keys = None
        self.pinned_labels = []
        self.parameters_action = QtGui.QAction("Parameters…", self)
        self.parameters_action.triggered.connect(lambda _checked=False: self.parametersRequested.emit())
        self.copy_action = QtGui.QAction("Copy summary", self)
        self.copy_action.triggered.connect(lambda: QtWidgets.QApplication.clipboard().setText(self._text))
        self.addActions([self.parameters_action, self.copy_action])
        self.setContextMenuPolicy(QtCore.Qt.ActionsContextMenu)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(9, 9, 9, 6)
        layout.setSpacing(7)
        self.heading = self._label("heading")
        self.context = self._label("secondary")
        layout.addWidget(self.heading)
        layout.addWidget(self.context)
        self.reading = QtWidgets.QWidget(self)
        reading_layout = QtWidgets.QHBoxLayout(self.reading)
        reading_layout.setContentsMargins(0, 2, 0, 2)
        reading_layout.setSpacing(7)
        self.value = self._label("reading")
        self.unit = self._label("secondary")
        reading_layout.addWidget(self.value)
        reading_layout.addWidget(self.unit, alignment=QtCore.Qt.AlignBottom)
        reading_layout.addStretch(1)
        layout.addWidget(self.reading)
        self.statistics = QtWidgets.QWidget(self)
        stats_layout = QtWidgets.QGridLayout(self.statistics)
        stats_layout.setContentsMargins(0, 6, 0, 3)
        stats_layout.setHorizontalSpacing(18)
        stats_layout.setVerticalSpacing(4)
        self.stat_labels = []
        for column in range(3):
            name = self._label("secondary")
            value = self._label("statValue")
            stats_layout.addWidget(name, 0, column)
            stats_layout.addWidget(value, 1, column)
            stats_layout.setColumnStretch(column, 1)
            self.stat_labels.append((name, value))
        layout.addWidget(self.statistics)
        self.pinned = QtWidgets.QWidget(self)
        pinned_layout = QtWidgets.QVBoxLayout(self.pinned)
        pinned_layout.setContentsMargins(0, 10, 0, 3)
        pinned_layout.setSpacing(9)
        self.pinned_heading = self._label("secondary")
        pinned_layout.addWidget(self.pinned_heading)
        self.pinned_grid = QtWidgets.QGridLayout()
        self.pinned_grid.setContentsMargins(0, 0, 0, 0)
        self.pinned_grid.setHorizontalSpacing(18)
        self.pinned_grid.setVerticalSpacing(12)
        self.pinned_grid.setColumnStretch(0, 1)
        self.pinned_grid.setColumnStretch(1, 1)
        pinned_layout.addLayout(self.pinned_grid)
        layout.addWidget(self.pinned)
        self.note = self._label("secondary")
        layout.addWidget(self.note)
        self.details_button = QtWidgets.QToolButton()
        self.details_button.setText("Distance details")
        self.details_button.setCheckable(True)
        self.details_button.setArrowType(QtCore.Qt.RightArrow)
        self.details_button.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.details_button.toggled.connect(self._toggle_details)
        layout.addWidget(self.details_button, alignment=QtCore.Qt.AlignLeft)
        self.details = self._label("secondary")
        layout.addWidget(self.details)
        self.setText("No analysis available.")

    def _label(self, role):
        label = QtWidgets.QLabel(self)
        label.setProperty("measurementRole", role)
        label.setTextFormat(QtCore.Qt.PlainText)
        label.setWordWrap(True)
        label.setMinimumWidth(0)
        label.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse | QtCore.Qt.TextSelectableByKeyboard)
        label.addActions([self.parameters_action, self.copy_action])
        label.setContextMenuPolicy(QtCore.Qt.ActionsContextMenu)
        return label

    def setText(self, text):
        self._text = self._base_text = str(text)
        for widget in (self.heading, self.context, self.reading, self.statistics, self.pinned):
            widget.hide()
        self.note.setText(self._text)
        self.note.setVisible(bool(text))
        self._set_details("")

    def text(self):
        return self._text

    def set_measurement(self, heading, context, value, unit, statistics, *, notes="", plain_text="", details=""):
        self._text = self._base_text = plain_text or "\n".join([heading, context, f"{value} {unit}", *[f"{name}: {number}" for name, number in statistics], notes, details])
        self.heading.setText(heading)
        self.heading.setVisible(bool(heading))
        self.context.setText(context)
        self.context.setVisible(bool(context))
        self.value.setText(value)
        self.unit.setText(unit)
        self.unit.setVisible(bool(unit))
        self.reading.show()
        for index, (name_label, value_label) in enumerate(self.stat_labels):
            populated = index < len(statistics)
            self.statistics.layout().setColumnStretch(index, int(populated))
            if populated:
                name, number = statistics[index]
                name_label.setText(name)
                value_label.setText(number)
            name_label.setVisible(populated)
            value_label.setVisible(populated)
        self.statistics.setVisible(bool(statistics))
        self.note.setText(notes)
        self.note.setVisible(bool(notes))
        self._set_details(details)

    def _set_details(self, details):
        self.details.setText(details)
        self.details_button.setVisible(bool(details))
        if not details:
            self.details_button.setChecked(False)
        self._toggle_details(self.details_button.isChecked())

    def _toggle_details(self, expanded):
        self.details_button.setArrowType(QtCore.Qt.DownArrow if expanded else QtCore.Qt.RightArrow)
        self.details.setVisible(expanded and bool(self.details.text()))

    def set_pinned_metrics(self, heading, rows):
        keys = tuple((name, unit) for name, _value, unit in rows)
        if keys != self._pinned_keys:
            while self.pinned_grid.count():
                item = self.pinned_grid.takeAt(0)
                if item.widget() is not None:
                    item.widget().hide()
                    item.widget().deleteLater()
            self.pinned_labels.clear()
            for index, (name, _value, unit) in enumerate(rows):
                cell = QtWidgets.QWidget(self)
                cell_layout = QtWidgets.QVBoxLayout(cell)
                cell_layout.setContentsMargins(0, 0, 0, 0)
                cell_layout.setSpacing(4)
                name_label = self._label("secondary")
                name_label.setText(name)
                cell_layout.addWidget(name_label)
                reading = QtWidgets.QHBoxLayout()
                reading.setContentsMargins(0, 0, 0, 0)
                reading.setSpacing(5)
                value_label = self._label("secondary" if name in ("Forward flow", "Reverse flow") else "statValue")
                unit_label = self._label("secondary")
                unit_label.setText(unit)
                reading.addWidget(value_label)
                reading.addWidget(unit_label)
                reading.addStretch(1)
                cell_layout.addLayout(reading)
                self.pinned_grid.addWidget(cell, index // 2, index % 2)
                self.pinned_labels.append(value_label)
            self._pinned_keys = keys
        for label, (_name, value, _unit) in zip(self.pinned_labels, rows):
            label.setText(value)
        self.pinned_heading.setText(heading)
        self.pinned.setVisible(bool(rows))
        self.pinned_grid.activate()
        self.pinned.layout().activate()
        self._text = self._base_text
        if rows:
            self._text += "\n" + heading + "\n" + "\n".join(f"{name}: {value} {unit}" for name, value, unit in rows)


def consistency_rows(workspace, path_index, metric=None):
    import math
    qc = getattr(workspace.derived, "plane_qc", {}) or {}
    metric = metric or {}
    path_scores = qc.get("path_ic", {}) or {}
    score = metric.get("path_ic", path_scores.get(str(path_index), path_scores.get(path_index)))
    def display(value):
        return f"{float(value):.3f}" if value is not None and math.isfinite(float(value)) else "undefined"
    rows = [("Path IC", display(score), "")]
    related = list(metric.get("fork_ic", []) or [])
    if not related:
        for item in qc.get("forks", []) or []:
            members = list(item.get("left", []) or []) + list(item.get("right", []) or [])
            if path_index in [int(value) for value in members]:
                related.append(item)
    for item in related:
        rows.append((f"Fork {int(item.get('fork_id', -1))} IC", display(item.get("ic")), ""))
    return rows


class SelectionInfoPanel(QtWidgets.QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("selectionInfo")
        self.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Maximum)
        self._plain_text = ""
        self._copy_action = QtGui.QAction("Copy details", self)
        self._copy_action.triggered.connect(lambda: QtWidgets.QApplication.clipboard().setText(self._plain_text))
        self._row_labels = []
        self._row_keys = None
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 7, 6, 8)
        layout.setSpacing(5)
        self.title = self._label("title")
        self.subtitle = self._label("secondary")
        self.header_layout = QtWidgets.QHBoxLayout()
        self.header_layout.setContentsMargins(0, 0, 0, 0)
        self.header_layout.addWidget(self.title, 1)
        layout.addLayout(self.header_layout)
        layout.addWidget(self.subtitle)
        self.rows = QtWidgets.QWidget(self)
        self.grid = QtWidgets.QGridLayout(self.rows)
        self.grid.setContentsMargins(0, 6, 0, 3)
        self.grid.setHorizontalSpacing(9)
        self.grid.setVerticalSpacing(8)
        self.grid.setColumnStretch(1, 1)
        layout.addWidget(self.rows)
        self.note = self._label("secondary")
        layout.addWidget(self.note)
        self.addAction(self._copy_action)
        self.setContextMenuPolicy(QtCore.Qt.ActionsContextMenu)

    def _label(self, role):
        label = QtWidgets.QLabel(self)
        label.setProperty("infoRole", role)
        label.setTextFormat(QtCore.Qt.PlainText)
        label.setWordWrap(True)
        label.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse | QtCore.Qt.TextSelectableByKeyboard)
        label.setMinimumWidth(0)
        label.addAction(self._copy_action)
        label.setContextMenuPolicy(QtCore.Qt.ActionsContextMenu)
        return label

    def setPlainText(self, text):
        self._plain_text = str(text)
        self.title.hide()
        self.subtitle.hide()
        self.rows.hide()
        self.note.setText(self._plain_text)
        self.note.setVisible(bool(text))

    def toPlainText(self):
        return self._plain_text

    def set_summary(self, title, subtitle, rows, notes, *, plain_text):
        self._plain_text = plain_text
        self.title.setText(title)
        self.title.show()
        self.subtitle.setText(subtitle)
        self.subtitle.setVisible(bool(subtitle))
        keys = tuple((label, bool(unit)) for label, _value, unit in rows)
        if keys != self._row_keys:
            while self.grid.count():
                item = self.grid.takeAt(0)
                if item.widget() is not None:
                    item.widget().deleteLater()
            self._row_labels.clear()
            for index, (name, _value, unit) in enumerate(rows):
                name_label = self._label("secondary")
                value_label = self._label("value")
                unit_label = self._label("unit") if unit else None
                name_label.setText(name)
                name_label.setWordWrap(False)
                value_label.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                if unit_label is not None:
                    unit_label.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
                    unit_label.setWordWrap(False)
                self.grid.addWidget(name_label, index, 0, alignment=QtCore.Qt.AlignTop)
                self.grid.addWidget(value_label, index, 1, 1, 1 if unit else 2)
                if unit:
                    self.grid.addWidget(unit_label, index, 2)
                self._row_labels.append((name_label, value_label, unit_label))
            self._row_keys = keys
        for (_name_label, value_label, unit_label), (_name, value, unit) in zip(self._row_labels, rows):
            value_label.setText(str(value))
            if unit_label is not None:
                unit_label.setText(unit)
        self.rows.setVisible(bool(rows))
        self.note.setText(notes or "")
        self.note.setVisible(bool(notes))

    def hide_duplicate_rows(self, names):
        for name, value, unit in self._row_labels:
            visible = name.text() not in names
            name.setVisible(visible)
            value.setVisible(visible)
            if unit is not None:
                unit.setVisible(visible)
