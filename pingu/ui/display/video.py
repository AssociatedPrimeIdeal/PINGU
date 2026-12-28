from pathlib import Path
import copy
import os
import tempfile
import time

from PySide6 import QtWidgets
import imageio.v2 as imageio
import numpy as np

from pingu.io.case_output import publish_video
from pingu.runtime.tasks import TaskCancelled, check_cancelled
from pingu.ui.panels.settings import bind_help
from pingu.ui.theme import SemanticButtonBox


def timed_pathlines(ws, *, visible_only=True):
    from pingu.core.models import parse_indexed_data_key
    if ws is None or ws.time_count() < 2:
        return False
    indices = ws.pathline_cache
    if visible_only:
        indices = {parse_indexed_data_key(obj.data_key, "pathline")
                   for obj in ws.scene_objects.values() if obj.visible and obj.data_key.startswith("pathline_")}
    return any(mesh is not None and mesh.n_points and "PathlinePhase" in mesh.point_data
               for i in indices for mesh in ws.pathline_cache.get(i, {}).values())


class PathlineVideoSampling(QtWidgets.QWidget):
    """Per-export option shared by the current-view and QC movie dialogs."""
    def __init__(self):
        super().__init__()
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.interpolate = QtWidgets.QCheckBox("Interpolate pathlines")
        self.factor = QtWidgets.QSpinBox()
        self.factor.setAccessibleName("Pathline samples per phase")
        self.factor.setRange(2, 8)
        self.factor.setSuffix("×")
        self.factor.setValue(3)
        self.factor.setEnabled(False)
        self.interpolate.toggled.connect(self.factor.setEnabled)
        self.setToolTip("Add intermediate positions along recorded trajectories. "
                        "Output FPS increases by the same factor. Other layers retain their acquired phases.")
        layout.addWidget(self.interpolate)
        layout.addWidget(self.factor)
        layout.addStretch()

    def value(self):
        return self.factor.value() if self.interpolate.isChecked() else 1


class CurrentViewVideoDialog(QtWidgets.QDialog):
    def __init__(self, parent, fps, *, rotate=False):
        super().__init__(parent)
        self.setWindowTitle('Current 3D View Video')
        form = QtWidgets.QFormLayout(self)
        self.fps = QtWidgets.QDoubleSpinBox()
        self.fps.setRange(.1, 120)
        self.fps.setDecimals(2)
        self.fps.setValue(fps)
        self.cycles = QtWidgets.QSpinBox()
        self.cycles.setRange(1, 100)
        self.cycles.setValue(3)
        workspace = getattr(parent, 'workspace', None)
        self.phase_count = max(1, workspace.time_count()) if workspace else 1
        self.pathlines = PathlineVideoSampling() if timed_pathlines(workspace) else None
        form.addRow('Base FPS' if self.pathlines else 'Frames per second', self.fps)
        bind_help(form, self.fps, 'Native phases per second. Interpolating pathlines multiplies the encoded FPS.'
                  if self.pathlines else 'Encoded playback frames per second. Capture uses the visible 3D layers with the current camera, colours and ranges.')
        if self.pathlines:
            form.addRow('Export only', self.pathlines)
            self.pathlines.interpolate.toggled.connect(self._update_motion)
            self.pathlines.factor.valueChanged.connect(self._update_motion)
        form.addRow('Cardiac cycles', self.cycles)
        bind_help(form, self.cycles, 'Number of complete cardiac cycles to record, starting at the displayed phase. Camera, phase and playback state are restored afterwards.')
        self.camera_mode = QtWidgets.QComboBox()
        self.camera_mode.addItem('Fixed camera', False)
        self.camera_mode.addItem('Rotate from current view', True)
        self.camera_mode.setCurrentIndex(int(rotate))
        form.addRow('Camera', self.camera_mode)
        self.rotation_axis = QtWidgets.QComboBox()
        for label, axis in [('Screen vertical', 'screen_vertical'), ('Screen horizontal', 'screen_horizontal'),
                             ('Patient LR', 'lr'), ('Patient AP', 'ap'), ('Patient FH', 'fh')]:
            self.rotation_axis.addItem(label, axis)
        form.addRow('Rotation axis', self.rotation_axis)
        self.rotation_angle = QtWidgets.QDoubleSpinBox()
        self.rotation_angle.setRange(1, 3600)
        self.rotation_angle.setValue(360)
        self.rotation_angle.setSuffix('°')
        form.addRow('Angle', self.rotation_angle)
        self.rotation_speed = QtWidgets.QDoubleSpinBox()
        self.rotation_speed.setRange(1, 360)
        self.rotation_speed.setValue(30)
        self.rotation_speed.setSuffix(' °/s')
        form.addRow('Rotation speed', self.rotation_speed)
        self.rotation_direction = QtWidgets.QComboBox()
        self.rotation_direction.addItem('Forward', 1)
        self.rotation_direction.addItem('Reverse', -1)
        form.addRow('Direction', self.rotation_direction)
        self.duration = QtWidgets.QLabel()
        form.addRow('Duration', self.duration)
        self.hide_orientation = QtWidgets.QCheckBox('Hide lower-left orientation marker')
        self.hide_orientation.setChecked(False)
        form.addRow(self.hide_orientation)
        bind_help(form, self.rotation_axis, 'Screen axes are taken from the starting camera and remain fixed during the orbit. Patient axes follow the displayed LR/AP/FH directions. The focal point and zoom are retained.')
        bind_help(form, self.rotation_speed, 'Degrees per second of encoded playback. Rotation duration comes from angle and speed; cardiac phases repeat from the displayed phase throughout the orbit.')
        self._form = form
        self.camera_mode.currentIndexChanged.connect(self._update_motion)
        for control in (self.rotation_angle, self.rotation_speed, self.fps, self.cycles):
            control.valueChanged.connect(self._update_motion)
        self._update_motion()
        self.resolution = QtWidgets.QComboBox()
        for label, size in (('Current view size', None), ('1080p (1920 × 1080)', (1920, 1080)),
                            ('1440p (2560 × 1440)', (2560, 1440)),
                            ('4K (3840 × 2160)', (3840, 2160)), ('Custom', 'custom')):
            self.resolution.addItem(label, size)
        self.resolution.setCurrentIndex(1)
        form.addRow('Resolution', self.resolution)
        bind_help(form, self.resolution, 'Render new pixels at the selected dimensions, rather than enlarging a screenshot. '
            'The scene keeps its proportions and fits the output frame. A different aspect ratio can add space. '
            'Camera, text and viewport size are restored after completion or cancellation.')
        self.dimensions = QtWidgets.QWidget()
        dimensions = QtWidgets.QHBoxLayout(self.dimensions)
        dimensions.setContentsMargins(0, 0, 0, 0)
        self.width, self.height = QtWidgets.QSpinBox(), QtWidgets.QSpinBox()
        for spin, initial in ((self.width, 1920), (self.height, 1080)):
            spin.setRange(64, 8192)
            spin.setSingleStep(2)
            spin.setValue(initial)
            dimensions.addWidget(spin)
        dimensions.insertWidget(1, QtWidgets.QLabel('×'))
        form.addRow('Width × height (px)', self.dimensions)
        bind_help(form, self.dimensions, 'Custom output dimensions in pixels. Odd dimensions are padded by one outer edge pixel for MP4 encoding.')
        self.dimensions.setEnabled(False)
        self.resolution.currentIndexChanged.connect(
            lambda _: self.dimensions.setEnabled(self.resolution.currentData() == 'custom'))
        buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _update_motion(self, *_):
        rotating = bool(self.camera_mode.currentData())
        self.cycles.setEnabled(not rotating)
        for control in (self.rotation_axis, self.rotation_angle, self.rotation_speed, self.rotation_direction):
            self._form.setRowVisible(control, rotating)
        self._form.setRowVisible(self.duration, rotating or self.pathlines is not None)
        from math import ceil
        factor = self.pathlines.value() if self.pathlines else 1
        fps = self.fps.value() * factor
        frames = (ceil(self.rotation_angle.value()/self.rotation_speed.value()*fps)+1
                  if rotating else self.phase_count * self.cycles.value() * factor)
        self.duration.setText(f'{frames/fps:.2f} s · {frames} frames · {fps:g} fps')

    def motion_options(self):
        options = dict(rotate=bool(self.camera_mode.currentData()), rotation_axis=self.rotation_axis.currentData(),
                       rotation_angle=self.rotation_angle.value()*self.rotation_direction.currentData(),
                       rotation_speed=self.rotation_speed.value(), hide_orientation_marker=self.hide_orientation.isChecked())
        if self.pathlines and self.pathlines.value() > 1:
            options['pathline_interpolation'] = self.pathlines.value()
        return options

    def output_resolution(self):
        value = self.resolution.currentData()
        return (self.width.value(), self.height.value()) if value == 'custom' else value


def validate_resolution(resolution):
    if resolution is None:
        return None
    values = np.asarray(resolution, dtype=float)
    if (values.shape != (2,) or not np.all(np.isfinite(values)) or
            np.any(values < 1) or np.any(values > 8192) or np.any(values != np.floor(values))):
        raise ValueError('Resolution must contain two integer pixel dimensions from 1 to 8192')
    return tuple(int(value) for value in values)


class MovieCapture:
    def __init__(self, plotter, resolution):
        self.plotter = plotter
        self.resolution = validate_resolution(resolution)
        self.source_size = None
        self._fonts = []
        window = getattr(plotter, 'render_window', None)
        if window is not None:
            self.source_size = tuple(window.GetSize())
        if self.resolution is None:
            return
        if not self.source_size or min(self.source_size) <= 0:
            raise ValueError('The 3D renderer has no valid source size')
        factor = min(target/source for target, source in zip(self.resolution, self.source_size))
        seen = set()
        for renderer in window.GetRenderers():
            for actor in renderer.GetViewProps():
                for getter in ('GetTextProperty', 'GetLabelTextProperty', 'GetTitleTextProperty', 'GetAnnotationTextProperty'):
                    if not callable(getattr(actor, getter, None)):
                        continue
                    try:
                        prop = getattr(actor, getter)()
                    except TypeError:
                        continue
                    if prop is None or prop.GetAddressAsString('') in seen:
                        continue
                    seen.add(prop.GetAddressAsString(''))
                    size = prop.GetFontSize()
                    self._fonts.append((prop, size))
                    prop.SetFontSize(max(1, round(size*factor)))

    def image(self):
        if self.resolution is None:
            return self.plotter.screenshot(return_img=True)
        camera = self.plotter.camera
        before = camera.copy()
        source_aspect = self.source_size[0]/self.source_size[1]
        target_aspect = self.resolution[0]/self.resolution[1]
        try:
            if camera.GetParallelProjection():
                camera.SetParallelScale(camera.GetParallelScale()*max(1., source_aspect/target_aspect))
            else:
                fit = max(1., target_aspect/source_aspect) if camera.GetUseHorizontalViewAngle() else max(1., source_aspect/target_aspect)
                camera.SetViewAngle(np.degrees(2*np.arctan(np.tan(np.radians(camera.GetViewAngle())/2)*fit)))
            return self.plotter.screenshot(return_img=True, window_size=self.resolution, scale=1)
        finally:
            camera.DeepCopy(before)

    def close(self):
        for prop, size in self._fonts:
            prop.SetFontSize(size)
        if self.resolution is not None and self.source_size:
            self.plotter.render_window.SetSize(*self.source_size)


def export_current_view(window, filename, *, fps, cycles=1, resolution=None, rotate=False,
                        rotation_axis='screen_vertical', rotation_angle=360., rotation_speed=30.,
                        hide_orientation_marker=False, pathline_interpolation=1,
                        cancelled=lambda: False, progress=None):
    if not np.isfinite(fps) or fps <= 0 or int(cycles) < 1:
        raise ValueError('FPS and cycle count must be positive')
    resolution = validate_resolution(resolution)
    ws = window.workspace
    from pingu.rendering.videos import pathline_video_factor
    factor = pathline_video_factor(pathline_interpolation)
    if factor > 1 and not timed_pathlines(ws):
        raise ValueError("Pathline interpolation requires a visible time-resolved pathline layer")
    fps = float(fps) * factor
    count = max(1, ws.time_count())
    start = int(ws.current_t)
    camera = copy.deepcopy(window.plotter.camera_position)
    source_camera = getattr(window.plotter, 'camera', None)
    camera_state = source_camera.copy() if source_camera is not None else None
    def restore_camera():
        if camera_state is not None:
            window.plotter.camera.DeepCopy(camera_state)
        else:
            window.plotter.camera_position = camera
    frame_count = count * int(cycles) * factor
    axis = None
    if rotate:
        if not np.isfinite(rotation_angle) or rotation_angle == 0 or not np.isfinite(rotation_speed) or rotation_speed <= 0:
            raise ValueError('Rotation angle must be finite/nonzero and speed must be positive')
        position, focal, up = (np.asarray(value, dtype=float) for value in camera)
        direction = focal-position
        direction /= max(np.linalg.norm(direction), 1e-12)
        up = up-direction*np.dot(up, direction)
        up /= max(np.linalg.norm(up), 1e-12)
        axes = dict(screen_vertical=up, screen_horizontal=np.cross(direction, up))
        signs = np.asarray(getattr(window.scene, '_display_axis_signs', (1., 1., 1.)))
        axes.update({name: np.eye(3)[i]*signs for i, name in enumerate(('lr', 'ap', 'fh'))})
        if rotation_axis not in axes:
            raise ValueError('Unknown rotation axis: ' + str(rotation_axis))
        axis = np.asarray(axes[rotation_axis], dtype=float)
        if not np.isfinite(axis).all() or np.linalg.norm(axis) < 1e-10:
            raise ValueError('The starting camera has no valid rotation axis')
        axis /= np.linalg.norm(axis)
        frame_count = max(2, int(np.ceil(abs(rotation_angle)/rotation_speed*fps))+1)
    marker = getattr(getattr(window.scene, '_orientation_marker', None), 'widget', None)
    marker_enabled = marker.GetEnabled() if marker is not None else None
    playing = window._play_timer.isActive()
    preview = bool(getattr(window.scene, '_interaction_preview_active', False))
    target = Path(filename)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix='.current-view-', suffix='.mp4', dir=target.parent)
    os.close(descriptor)
    window._on_pause()
    window.scene.set_interaction_preview(False, render=False)
    window._scene_export_running = True
    phases = []
    capture = None
    writer = None
    encoded_size = None
    try:
        check_cancelled()
        if cancelled():
            raise TaskCancelled("Current-view export cancelled")
        if hide_orientation_marker and marker is not None:
            marker.SetEnabled(False)
        capture = MovieCapture(window.plotter, resolution)
        with imageio.get_writer(temporary, format='ffmpeg', fps=float(fps), codec='libx264',
                               pixelformat='yuv420p', macro_block_size=2, quality=None,
                               output_params=['-crf', '18', '-preset', 'medium', '-movflags', '+faststart']) as writer:
            for index in range(frame_count):
                check_cancelled()
                if cancelled():
                    raise TaskCancelled('Current-view export cancelled')
                native, offset = divmod(index, factor)
                phase = (start + native) % count
                if offset:
                    window.scene.update_export_pathlines(phase + offset / factor)
                else:
                    ws.current_t = phase
                    window.scene.update_time(phase)
                if not offset and ws.streamline_active and any(obj.visible and obj.data_key == 'streamlines_live' for obj in ws.scene_objects.values()):
                    from pingu.ui.display.streamline_jobs import streamline_requests
                    manager = streamline_requests(ws)
                    manager.request(phase)
                    deadline = time.monotonic() + 180
                    while phase not in ws.streamline_cache:
                        QtWidgets.QApplication.processEvents()
                        check_cancelled()
                        if cancelled():
                            raise TaskCancelled('Current-view export cancelled')
                        if any(key[1] == phase for key in manager.errors) or time.monotonic() > deadline:
                            raise RuntimeError(f'Streamline phase {phase} could not be prepared; see Log')
                        time.sleep(.01)
                    window.scene.update_time(phase)
                restore_camera()
                if rotate:
                    angle = np.radians(rotation_angle*index/(frame_count-1))
                    def turn(vector):
                        return vector*np.cos(angle)+np.cross(axis, vector)*np.sin(angle)+axis*np.dot(axis, vector)*(1-np.cos(angle))
                    rotated_position = focal+turn(position-focal)
                    rotated_up = turn(up)
                    active_camera = getattr(window.plotter, 'camera', None)
                    if active_camera is not None:
                        active_camera.SetPosition(*rotated_position)
                        active_camera.SetViewUp(*rotated_up)
                        active_camera.OrthogonalizeViewUp()
                        bounds = getattr(window.scene, '_visible_scene_bounds', lambda: None)()
                        if bounds is not None:
                            window.plotter.renderer.ResetCameraClippingRange(bounds)
                        else:
                            window.plotter.renderer.ResetCameraClippingRange()
                    else:
                        window.plotter.camera_position = [tuple(rotated_position), tuple(focal), tuple(rotated_up)]
                window.scene.flush_render()
                pixels = np.asarray(capture.image())
                if pixels.ndim != 3 or pixels.shape[2] < 3:
                    raise RuntimeError('The current 3D view did not return an RGB frame')
                pixels = np.ascontiguousarray(pixels[..., :3])
                if pixels.shape[0] % 2 or pixels.shape[1] % 2:
                    pixels = np.pad(pixels, ((0, pixels.shape[0] % 2), (0, pixels.shape[1] % 2), (0, 0)),
                                    mode='edge')
                encoded_size = [int(pixels.shape[1]), int(pixels.shape[0])]
                writer.append_data(pixels)
                phases.append(phase)
                if progress:
                    progress(index + 1, frame_count)
                QtWidgets.QApplication.processEvents()
        check_cancelled()
        if cancelled():
            raise TaskCancelled('Current-view export cancelled')
        publish_video(temporary, target)
        return {'path': str(target), 'fps': float(fps), 'cycles': None if rotate else int(cycles), 'frames': len(phases),
                'phases': phases, 'camera': str(camera), 'phase_start': start,
                'pathline_interpolation': factor,
                'resolution': encoded_size, 'source_resolution': capture.source_size,
                'rotate': bool(rotate), 'rotation_axis': rotation_axis if rotate else None,
                'rotation_axis_world': axis.tolist() if axis is not None else None,
                'rotation_angle': float(rotation_angle) if rotate else 0.,
                'rotation_speed': float(rotation_speed) if rotate else 0.,
                'duration_seconds': len(phases)/float(fps),
                'hide_orientation_marker': bool(hide_orientation_marker),
                'visible_layers': [obj.data_key for obj in ws.scene_objects.values() if obj.visible]}
    finally:
        try:
            if writer is not None:
                writer.close()
        finally:
            if capture is not None:
                capture.close()
            window._scene_export_running = False
            ws.current_t = start
            window.scene.update_time(start)
            restore_camera()
            if marker is not None and hide_orientation_marker:
                marker.SetEnabled(marker_enabled)
            window.scene.set_interaction_preview(preview, render=False)
            window.scene.flush_render()
            window._refresh_timeline()
            window.ortho_viewer.refresh()
            if playing:
                window._on_play()
            if os.path.exists(temporary):
                os.unlink(temporary)
