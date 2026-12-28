import copy
import math

from PySide6 import QtCore, QtWidgets

from pingu.config import DEFAULT_SCALAR_BAR_STYLE
from pingu.core.models import ObjectKind
from pingu.ui.theme import SemanticButtonBox


class PercentControl(QtWidgets.QWidget):
    valueChanged = QtCore.Signal(float)

    def __init__(self, minimum, maximum, parent=None):
        super().__init__(parent)
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.spin = QtWidgets.QDoubleSpinBox()
        self.spin.setDecimals(1)
        self.spin.setSuffix(' %')
        self.spin.setMinimumWidth(90)
        self.setRange(minimum, maximum)
        row.addWidget(self.slider, 1)
        row.addWidget(self.spin)
        self.slider.valueChanged.connect(lambda value: self.spin.setValue(value/10))
        self.spin.valueChanged.connect(self._changed)

    def _changed(self, value):
        blocker = QtCore.QSignalBlocker(self.slider)
        self.slider.setValue(round(value*10))
        del blocker
        self.valueChanged.emit(value)

    def setRange(self, minimum, maximum):
        self.slider.setRange(round(minimum*10), round(maximum*10))
        self.spin.setRange(minimum, maximum)

    def setValue(self, value):
        self.spin.setValue(value)

    def value(self):
        return self.spin.value()


class ColorbarLayoutDialog(QtWidgets.QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle('3D Colorbar Layout')
        self.setMinimumWidth(430)
        self._loading = False
        settings = window.workspace.render_settings
        self._before = {key: copy.deepcopy(settings[key]) for key in
                        ('shared_colorbar_bar_cfg', 'shared_colorbar_show') if key in settings}
        self.cfg = dict(DEFAULT_SCALAR_BAR_STYLE)
        self.cfg.update(settings.get('shared_colorbar_bar_cfg', {}))
        form = QtWidgets.QFormLayout(self)
        self.presets = QtWidgets.QComboBox()
        for label, config in [('Custom', None),
                ('Bottom', (False, .25, .045, .65, .12)),
                ('Top', (False, .25, .84, .65, .12)),
                ('Right', (True, .86, .18, .11, .66)),
                ('Left', (True, .04, .18, .11, .66))]:
            self.presets.addItem(label, config)
        form.addRow('Position', self.presets)
        self.orientation = QtWidgets.QComboBox()
        self.orientation.addItem('Horizontal', False)
        self.orientation.addItem('Vertical', True)
        form.addRow('Orientation', self.orientation)
        self.length = PercentControl(15, 95)
        self.thickness = PercentControl(2, 40)
        self.x = PercentControl(0, 98)
        self.y = PercentControl(0, 98)
        for label, control in [('Length', self.length), ('Thickness', self.thickness),
                               ('Horizontal position', self.x), ('Vertical position', self.y)]:
            form.addRow(label, control)
            control.valueChanged.connect(self._changed)
        self.title_font, self.label_font = QtWidgets.QSpinBox(), QtWidgets.QSpinBox()
        for label, control in [('Title size (px)', self.title_font), ('Label size (px)', self.label_font)]:
            control.setRange(1, 100)
            form.addRow(label, control)
            control.valueChanged.connect(self._changed)
        self.show_bar = QtWidgets.QCheckBox('Show colorbar')
        self.show_bar.setChecked(settings.get('shared_colorbar_show', True))
        form.addRow(self.show_bar)
        self.show_bar.toggled.connect(self._changed)
        self._populate()
        self.presets.currentIndexChanged.connect(self._preset)
        self.orientation.currentIndexChanged.connect(self._orientation)
        buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Ok |
            QtWidgets.QDialogButtonBox.Cancel | QtWidgets.QDialogButtonBox.RestoreDefaults)
        buttons.button(QtWidgets.QDialogButtonBox.Ok).setText('Apply')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QtWidgets.QDialogButtonBox.RestoreDefaults).clicked.connect(self._reset)
        form.addRow(buttons)

    def _populate(self):
        self._loading = True
        vertical = bool(self.cfg.get('vertical', False))
        self.orientation.setCurrentIndex(int(vertical))
        self.length.setValue(100*self.cfg['height' if vertical else 'width'])
        self.thickness.setValue(100*self.cfg['width' if vertical else 'height'])
        self.x.setRange(0, max(0, 98-100*self.cfg['width']))
        self.y.setRange(0, max(0, 98-100*self.cfg['height']))
        self.x.setValue(100*self.cfg['position_x'])
        self.y.setValue(100*self.cfg['position_y'])
        self.title_font.setValue(self.cfg['title_font_size'])
        self.label_font.setValue(self.cfg['label_font_size'])
        self._loading = False

    def _preview(self):
        settings = self.window.workspace.render_settings
        settings['shared_colorbar_bar_cfg'] = dict(self.cfg)
        settings['shared_colorbar_show'] = self.show_bar.isChecked()
        self.window.scene._refresh_shared_scalar_bar(render=True)

    def _changed(self, *_):
        if self._loading:
            return
        self._loading = True
        vertical = bool(self.orientation.currentData())
        width, height = ((self.thickness.value(), self.length.value()) if vertical else
                         (self.length.value(), self.thickness.value()))
        self.x.setRange(0, max(0, 98-width))
        self.y.setRange(0, max(0, 98-height))
        self.cfg.update(vertical=vertical, width=width/100, height=height/100,
            position_x=self.x.value()/100, position_y=self.y.value()/100,
            title_font_size=self.title_font.value(), label_font_size=self.label_font.value())
        self.presets.setCurrentIndex(0)
        self._loading = False
        self._preview()

    def _preset(self, *_):
        if self._loading or self.presets.currentData() is None:
            return
        vertical, x, y, width, height = self.presets.currentData()
        self.cfg.update(vertical=vertical, position_x=x, position_y=y, width=width, height=height)
        self._populate()
        self._preview()

    def _orientation(self, *_):
        if self._loading:
            return
        self._changed()

    def _reset(self):
        self.cfg = dict(DEFAULT_SCALAR_BAR_STYLE)
        self._populate()
        self.show_bar.setChecked(True)
        self._preview()

    def reject(self):
        settings = self.window.workspace.render_settings
        for key in ('shared_colorbar_bar_cfg', 'shared_colorbar_show'):
            if key in self._before:
                settings[key] = copy.deepcopy(self._before[key])
            else:
                settings.pop(key, None)
        self.window.scene._refresh_shared_scalar_bar(render=True)
        super().reject()


def edit_color_limits(parent, limits, on_apply, *, title="Color limits"):
    dialog = QtWidgets.QDialog(parent)
    dialog.setWindowTitle(title)
    form = QtWidgets.QFormLayout(dialog)
    low = QtWidgets.QLineEdit(f"{float(limits[0]):.10g}")
    high = QtWidgets.QLineEdit(f"{float(limits[1]):.10g}")
    low.setObjectName("climMinimum")
    high.setObjectName("climMaximum")
    form.addRow("Minimum", low)
    form.addRow("Maximum", high)
    error = QtWidgets.QLabel()
    form.addRow(error)
    buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
    form.addRow(buttons)

    def apply():
        try:
            lower, upper = float(low.text()), float(high.text())
            if not math.isfinite(lower) or not math.isfinite(upper) or lower >= upper:
                raise ValueError
            on_apply((lower, upper))
        except (ValueError, TypeError):
            error.setText("Enter finite values with minimum < maximum.")
            return
        dialog.accept()

    buttons.accepted.connect(apply)
    buttons.rejected.connect(dialog.reject)
    try:
        dialog.exec()
    finally:
        dialog.deleteLater()


class ScalarBarControlsMixin:
    def _ensure_scalar_bar_interaction(self):
        widget = self.plotter
        if getattr(self, "_scalar_bar_filter", None) is not None or not hasattr(widget, "installEventFilter"):
            return
        owner = self

        class BarFilter(QtCore.QObject):
            def __init__(self):
                super().__init__(widget)
                self.pressed_uid = None

            def eventFilter(self, watched, event):
                kind = event.type()
                if kind == QtCore.QEvent.Type.MouseButtonPress and event.button() == QtCore.Qt.RightButton:
                    obj = owner._scalar_bar_object_at(event.position().x(), event.position().y())
                    self.pressed_uid = obj.uid if obj is not None else None
                    return self.pressed_uid is not None
                if kind == QtCore.QEvent.Type.MouseMove and self.pressed_uid is not None:
                    return True
                if kind == QtCore.QEvent.Type.MouseButtonRelease and event.button() == QtCore.Qt.RightButton:
                    uid, self.pressed_uid = self.pressed_uid, None
                    if uid is not None:
                        owner._show_scalar_bar_menu(uid, event.globalPosition().toPoint())
                        return True
                return False

        self._scalar_bar_filter = BarFilter()
        widget.installEventFilter(self._scalar_bar_filter)

    def _scalar_bar_object_at(self, x, y):
        obj = self.workspace.scene_objects.get(self._active_scalar_bar_uid)
        if not self._object_can_drive_scalar_bar(obj) or obj.kind == ObjectKind.SEGMENTATION:
            return None
        width, height = self.plotter.width(), self.plotter.height()
        if width <= 0 or height <= 0:
            return None
        nx, ny = x / width, 1.0 - y / height
        for bar in self._hud_props:
            if not bar.IsA("vtkScalarBarActor") or not bar.GetVisibility():
                continue
            left, bottom = bar.GetPosition()
            if (left - 18 / width <= nx <= left + bar.GetWidth() + 45 / width
                    and bottom - 18 / height <= ny <= bottom + bar.GetHeight() + 25 / height):
                return obj
        return None

    def _show_scalar_bar_menu(self, uid, position):
        if uid not in self.workspace.scene_objects:
            return
        menu = QtWidgets.QMenu(self.plotter)
        menu.addAction("Color limits…", lambda: self._edit_scalar_bar_clim(uid))
        menu.addAction("Reset to automatic", lambda: self._set_scalar_bar_clim(uid, None))
        self._scalar_bar_menu = menu
        menu.popup(position)

    def _set_scalar_bar_clim(self, uid, limits):
        obj = self.workspace.scene_objects.get(uid)
        if obj is None:
            return False
        if limits is not None:
            low, high = map(float, limits)
            if not math.isfinite(low) or not math.isfinite(high) or low >= high:
                raise ValueError("Enter finite values with minimum < maximum.")
            limits = (low, high)
        obj.clim = limits
        self.apply_object_properties(obj, render=False, refresh_scalar_bar=False)
        self._refresh_shared_scalar_bar(preferred_uid=uid, render=False)
        self.request_render()
        window = self.plotter.window()
        refresh = getattr(window, "_refresh_render_range_control", None)
        if callable(refresh):
            refresh()
        return True

    def _edit_scalar_bar_clim(self, uid):
        obj = self.workspace.scene_objects.get(uid)
        if obj is None or obj.actor is None:
            return
        limits = (self._volume_scalar_range(obj, self._build_dataset(obj.data_key)) if self._is_volume_object(obj)
                  else obj.clim if obj.clim is not None else obj.actor.GetMapper().GetScalarRange())
        scale = 1e-3 if obj.data_key == "pressure_gradient_volume" else 1.0
        limits = tuple(float(value)*scale for value in limits)
        edit_color_limits(
            self.plotter.window(), limits,
            lambda values: self._set_scalar_bar_clim(uid, tuple(value / scale for value in values)),
            title="Color limits (kPa/m)" if scale != 1.0 else "Color limits",
        )
