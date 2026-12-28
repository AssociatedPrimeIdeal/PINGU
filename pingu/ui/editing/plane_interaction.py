from PySide6 import QtCore, QtWidgets
from vtkmodules.vtkInteractionWidgets import vtkHandleWidget, vtkSphereHandleRepresentation
from vtkmodules.vtkRenderingCore import vtkBillboardTextActor3D
import numpy as np
import pyvista as pv

from pingu.core.models import ObjectKind
from pingu.ui.panels.pressure_comparisons import PAIR_METHODS, PAIR_METHOD_HELP, PressureComparisonMixin


class PlaneDragHandles:
    def __init__(self, plotter, scene, callbacks, on_start, on_end):
        self.plotter = plotter
        self.scene = scene
        self.dragging = False
        self.handles = []
        self.guides = []
        self.labels = []
        self.axis_labels = []
        scene._ensure_scene_layers()
        self.renderer = scene._selection_renderer
        iren = getattr(plotter.iren, "interactor", plotter.iren)
        for callback in callbacks:
            color, text = "cyan", "Move"
            rep = vtkSphereHandleRepresentation()
            rep.SetHandleSize(8)
            rep.SetTolerance(12)
            rep.SetRenderer(self.renderer)
            rep.GetProperty().SetColor(pv.Color(color).float_rgb)
            rep.GetSelectedProperty().SetColor(1, 1, 1)
            widget = vtkHandleWidget()
            widget.SetInteractor(iren)
            widget.SetDefaultRenderer(self.renderer)
            widget.SetCurrentRenderer(self.renderer)
            widget.SetRepresentation(rep)
            widget.SetPriority(0.9)
            widget.KeyPressActivationOff()
            widget.AddObserver("InteractionEvent", lambda w, e, cb=callback: cb(w.GetRepresentation().GetWorldPosition()))
            widget.AddObserver("StartInteractionEvent", lambda w, e: self._start(on_start))
            widget.AddObserver("EndInteractionEvent", lambda w, e: self._end(on_end))
            self.handles.append((widget, rep))
            label = vtkBillboardTextActor3D()
            label.SetInput(text)
            label.SetDisplayOffset(14, 10)
            label.PickableOff()
            prop = label.GetTextProperty()
            prop.SetFontSize(15)
            prop.SetBold(True)
            prop.SetColor(pv.Color(color).float_rgb)
            prop.SetBackgroundColor(0.04, 0.06, 0.08)
            prop.SetBackgroundOpacity(0.8)
            self.renderer.AddActor(label)
            self.labels.append(label)
        for text, color in (("U", "#ff6b6b"), ("V", "#69db7c"), ("N", "#74c0fc")):
            mesh = pv.Arrow(tip_length=0.23, tip_radius=0.06, shaft_radius=0.016)
            mapper = pv._vtk.vtkPolyDataMapper()
            mapper.SetInputData(mesh)
            actor = pv._vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetColor(pv.Color(color).float_rgb)
            actor.GetProperty().LightingOff()
            actor.PickableOff()
            actor.UseBoundsOff()
            self.renderer.AddActor(actor)
            self.guides.append((actor, mesh))
            label = vtkBillboardTextActor3D()
            label.SetInput(text)
            label.SetDisplayOffset(5, 5)
            label.GetTextProperty().SetFontSize(14)
            label.GetTextProperty().SetColor(pv.Color(color).float_rgb)
            label.PickableOff()
            label.UseBoundsOff()
            self.renderer.AddActor(label)
            self.axis_labels.append(label)
        plotter._pingu_plane_widget_dispatch = self.dispatch

    def _start(self, callback):
        self.dragging = True
        self.scene.set_interaction_preview(True, render=False)
        callback()

    def _end(self, callback):
        self.dragging = False
        self.scene.set_interaction_preview(False, render=False)
        callback()

    def enable(self):
        for widget, _ in self.handles:
            widget.On()

    def set_mode(self, mode):
        for (widget, _), label in zip(self.handles, self.labels):
            widget.SetEnabled(True)
            label.SetVisibility(True)

    def update(self, center, axis_u, axis_v, distance, normal):
        for (_, rep), label in zip(self.handles, self.labels):
            rep.SetWorldPosition(center)
            label.SetPosition(center)
        for (actor, _), label, direction in zip(self.guides, self.axis_labels, (axis_u, axis_v, normal)):
            direction = np.asarray(direction, dtype=float)
            direction = direction / np.linalg.norm(direction)
            side = np.cross(direction, np.eye(3)[np.argmin(np.abs(direction))])
            side /= np.linalg.norm(side)
            matrix = pv._vtk.vtkMatrix4x4()
            basis = np.column_stack((direction, side, np.cross(direction, side))) * distance
            for row in range(3):
                for column in range(3):
                    matrix.SetElement(row, column, basis[row, column])
                matrix.SetElement(row, 3, center[row])
            actor.SetUserMatrix(matrix)
            label.SetPosition(np.asarray(center) + direction * distance)

    def dispatch(self, event):
        iren = getattr(self.plotter.iren, "interactor", self.plotter.iren)
        active = self.dragging
        if event == "press":
            x, y = iren.GetEventPosition()
            if not any(widget.GetEnabled() and rep.ComputeInteractionState(x, y)
                       for widget, rep in self.handles):
                return False
            iren.InvokeEvent("LeftButtonPressEvent")
            return self.dragging
        if active:
            iren.InvokeEvent("MouseMoveEvent" if event == "move" else "LeftButtonReleaseEvent")
        return active

    def close(self):
        self.scene.set_interaction_preview(False, render=False)
        self.dragging = False
        for widget, _ in self.handles:
            widget.Off()
            widget.RemoveAllObservers()
            widget.SetInteractor(None)
        for actor in self.labels + self.axis_labels + [actor for actor, _ in self.guides]:
            self.renderer.RemoveActor(actor)
        self.handles.clear()
        self.labels.clear()
        self.axis_labels.clear()
        self.guides.clear()
        self.plotter._pingu_plane_widget_dispatch = None


class PlanePickingFilter(QtCore.QObject):
    def __init__(self, scene):
        super().__init__(scene.plotter)
        self.scene = scene
        self.press = None

    def _blocked(self):
        scene = self.scene
        window = scene.plotter.window()
        return (scene._plane_selection_locked or getattr(window, '_edit_mode', None) is not None
                or getattr(scene, '_content_widget_dragging', False))

    def _vtk_position(self, position):
        widget = self.scene.plotter
        width, height = widget.render_window.GetSize()
        return (position.x() * width / max(1, widget.width()),
                height - 1 - position.y() * height / max(1, widget.height()))

    def _reserved(self, position):
        scene = self.scene
        if scene._scalar_bar_object_at(position.x(), position.y()) is not None:
            return True
        marker = scene._orientation_marker
        if marker is not None and scene._axes_shown and marker.widget.GetEnabled():
            viewport = np.asarray(marker.widget.GetViewport()).reshape(2, 2)
            size = np.asarray(scene.plotter.render_window.GetSize())
            point = np.asarray(self._vtk_position(position))
            return bool(np.all((point >= viewport[0] * size) & (point <= viewport[1] * size)))
        return False

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind == QtCore.QEvent.Type.MouseButtonPress:
            self.press = None
            button = event.button()
            modifiers = event.modifiers()
            if (button not in (QtCore.Qt.LeftButton, QtCore.Qt.RightButton)
                    or event.buttons() != button or self._blocked() or self._reserved(event.position())
                    or modifiers & (QtCore.Qt.ShiftModifier | QtCore.Qt.AltModifier)):
                return False
            self.press = (event.position().toPoint(), button, modifiers)
        elif kind == QtCore.QEvent.Type.MouseMove and self.press is not None:
            distance = (event.position().toPoint() - self.press[0]).manhattanLength()
            if self._blocked() or distance >= QtWidgets.QApplication.startDragDistance():
                self.press = None
        elif kind == QtCore.QEvent.Type.MouseButtonRelease and self.press is not None:
            position, button, modifiers = self.press
            self.press = None
            if (event.button() != button or self._blocked() or self._reserved(event.position())
                    or (event.position().toPoint() - position).manhattanLength()
                    >= QtWidgets.QApplication.startDragDistance()):
                return False
            x, y = self._vtk_position(event.position())
            right_click = button == QtCore.Qt.RightButton
            additive = bool(modifiers & QtCore.Qt.ControlModifier)
            menu_pos = event.globalPosition().toPoint() if right_click else None
            QtCore.QTimer.singleShot(0, self, lambda: self._click(x, y, additive, menu_pos))
        return False

    def _click(self, x, y, additive, menu_pos):
        scene = self.scene
        if self._blocked():
            return
        kind, uid, index = pick_plane_or_path(scene, x, y)
        if menu_pos is not None:
            if kind == 'plane' and scene._plane_menu_callback is not None:
                scene._plane_menu_callback(uid, menu_pos)
            elif kind == 'path' and scene._path_menu_callback is not None:
                scene._path_menu_callback(uid, index, menu_pos)
            return
        if kind == 'plane' and scene._plane_pick_callback is not None:
            if additive:
                scene._plane_pick_callback(uid, index, additive=True)
            else:
                scene._plane_pick_callback(uid, index)
        elif kind == 'path' and scene._path_pick_callback is not None:
            if additive:
                scene._path_pick_callback(uid, index, additive=True)
            else:
                scene._path_pick_callback(uid, index)
        elif kind is None and not additive and scene._plane_pick_callback is not None:
            scene._plane_pick_callback(None, None)


def pick_plane_or_path(scene, x, y):
    from pingu.ui.viewer import _parse_indexed_data_key

    uid, index = scene._plane_uid_at_display_position(x, y)
    if uid is not None:
        return 'plane', uid, index
    picker = pv._vtk.vtkCellPicker()
    picker.SetTolerance(0.005)
    picker.PickFromListOn()
    paths = scene.workspace.centerline_paths_smooth or scene.workspace.centerline_paths
    candidates = {}
    for uid, obj in scene.workspace.scene_objects.items():
        if obj.kind != ObjectKind.BRANCH or obj.actor is None or not obj.actor.GetVisibility():
            continue
        index = _parse_indexed_data_key(obj.data_key, 'smooth_path')
        if index is not None and 0 <= index < len(paths):
            picker.AddPickList(obj.actor)
            candidates[obj.actor] = (uid, index)
    if candidates and picker.Pick(float(x), float(y), 0.0, scene.plotter.renderer):
        hit = candidates.get(picker.GetActor())
        if hit is not None:
            return 'path', *hit

    picker.PickFromListOff()
    for renderer in (scene._selection_renderer, scene._plane_overlay_renderer, scene.plotter.renderer):
        if renderer is None or not picker.Pick(float(x), float(y), 0.0, renderer):
            continue
        actor = picker.GetActor()
        for uid, plane in scene.workspace.scene_objects.items():
            if plane.kind == ObjectKind.PLANE and plane.actor is not None and actor == plane.actor:
                return 'plane', uid, _parse_indexed_data_key(plane.data_key, 'plane')
        position = picker.GetPickPosition()
        uid, index = scene.find_plane_uid_at_position(position)
        if uid is not None:
            return 'plane', uid, index
    return None, None, None


class PlaneSelectionMixin(PressureComparisonMixin):
    def _sync_plane_selection_order(self):
        items = self.tree_objects.selectedItems()
        uids = [item.data(0, QtCore.Qt.UserRole) for item in items
                if item.data(0, QtCore.Qt.UserRole) is not None]
        old = getattr(self, '_plane_selection_order', [])
        order = [uid for uid in old if uid in uids]
        added = [uid for uid in uids if uid not in order]
        current = self.tree_objects.currentItem()
        current_uid = current.data(0, QtCore.Qt.UserRole) if current is not None else None
        if current_uid in added:
            added.remove(current_uid)
            added.append(current_uid)
        order.extend(added)
        self._plane_selection_order = order
        if current in items and current_uid is None:
            return current
        if order:
            return self._find_browser_item_by_uid(order[-1])
        return current if current in items else (items[-1] if items else None)

    def _pressure_pair_indices(self):
        items = self.tree_objects.selectedItems()
        order = getattr(self, '_plane_selection_order', [])
        if len(items) != 2 or len(order) != 2:
            return []
        indices = []
        from pingu.ui.viewer import _parse_indexed_data_key
        for uid in order:
            obj = self.workspace.scene_objects.get(uid)
            if obj is None or obj.kind != ObjectKind.PLANE:
                return []
            index = _parse_indexed_data_key(obj.data_key, 'plane')
            if index is None or not 0 <= index < len(self.workspace.planes):
                return []
            indices.append(index)
        return indices

    def _select_view_plane(self, uid, additive=False):
        if self._edit_mode is not None or self._plane_edit_enabled:
            return
        tree = self.tree_objects
        item = self._find_browser_item_by_uid(uid) if uid else None
        if uid and item is None and uid in self.workspace.scene_objects:
            self._refresh_browser()
            item = self._find_browser_item_by_uid(uid)
        previous = tree.blockSignals(True)
        try:
            if additive:
                for selected in tree.selectedItems():
                    obj = self.workspace.scene_objects.get(selected.data(0, QtCore.Qt.UserRole))
                    if obj is None or obj.kind != ObjectKind.PLANE:
                        selected.setSelected(False)
            else:
                tree.clearSelection()
            if item is not None:
                item.setSelected(not item.isSelected() if additive else True)
                if item.isSelected():
                    tree.setCurrentItem(item, 0, QtCore.QItemSelectionModel.NoUpdate)
                    parent = item.parent()
                    while parent is not None:
                        parent.setExpanded(True)
                        parent = parent.parent()
        finally:
            tree.blockSignals(previous)
        self._on_browser_select()

    def _open_3d_plane_context_menu(self, uid, position):
        if self._edit_mode is not None or self._plane_edit_enabled:
            return
        self._show_plane_context_menu(uid, position)

    def _show_plane_context_menu(self, uid, position):
        obj = self.workspace.scene_objects.get(uid)
        if obj is None or obj.kind != ObjectKind.PLANE:
            return
        previous = getattr(self, '_plane_context_menu', None)
        if previous is not None:
            previous.close()
            previous.deleteLater()
        menu = QtWidgets.QMenu(self)
        self._plane_context_menu = menu
        from pingu.ui.viewer import _parse_indexed_data_key
        index = _parse_indexed_data_key(obj.data_key, 'plane')
        locked = self._plane_edit_enabled or self._edit_mode is not None or self._pipeline_thread is not None
        edit = menu.addAction('Edit Plane', lambda: self._edit_context_plane(uid))
        edit.setEnabled(not locked)
        pressure = menu.addMenu('Calculate Pressure Difference')
        pair = self._pressure_pair_indices()
        available_pair = len(pair) == 2 and index in pair and not locked
        pressure.menuAction().setEnabled(available_pair)
        pressure.menuAction().setToolTip('Select exactly two planes. Direction: first selected minus last selected.')
        pressure.setToolTipsVisible(True)
        for method in PAIR_METHODS:
            action = pressure.addAction(self._pressure_method_label(method))
            action.setData(method)
            action.setToolTip(PAIR_METHOD_HELP[method])
            if available_pair:
                reason = self._pressure_pair_unavailable(pair, method)
                action.setEnabled(not reason)
                if reason:
                    action.setToolTip('Compute Pressure in Advanced Metrics and update both plane metrics.'
                                      if method == 'field' else 'Load velocity data for this method.')
        pressure.triggered.connect(lambda action: self._calculate_plane_pressure_difference(action.data()))
        menu.addSeparator()
        rename = menu.addAction('Rename Plane…', lambda: self._rename_plane(index))
        rename.setObjectName('renamePlane')
        rename.setEnabled(not locked and index is not None)
        reverse = menu.addAction("Reverse Positive Flow Direction", lambda: self._reverse_plane_forward(index))
        reverse.setEnabled(not locked and index is not None)
        menu.addAction('Generate Pathlines for This Plane',
                       lambda: self._trigger_pathlines(plane_indices=[index], selected_plane_idx=index))
        selected = self._selected_plane_indices()
        if len(selected) > 1 and index in selected:
            menu.addAction(f'Generate Pathlines for Selected Planes ({len(selected)})',
                           lambda: self._trigger_pathlines(plane_indices=selected, selected_plane_idx=index))
        menu.addSeparator()
        item = self._find_browser_item_by_uid(uid)
        menu.addAction('Toggle Visibility', lambda: self._toggle_context_plane_visibility(uid))
        menu.addAction('Set Opacity…', lambda: self._set_context_plane_opacity(uid))
        menu.addAction('Reset Opacity (100%)', lambda: self._set_browser_opacity_for_items([item], 1.0))
        menu.addAction('Delete', lambda: self._on_delete_object(context_uid=uid))
        menu.popup(position)
        return menu

    def _rename_plane(self, index):
        if index is None or not 0 <= index < len(self.workspace.planes):
            return
        if self._edit_mode is not None or self._pipeline_running_guard("renaming a plane"):
            return
        from pingu.io.planes import assign_plane_names

        ws = self.workspace
        assign_plane_names(ws)
        plane = ws.planes[index]
        name, accepted = QtWidgets.QInputDialog.getText(
            self, "Rename Plane", "Name (leave blank to restore default)", text=plane.display_name)
        if not accepted or self.workspace is not ws:
            return
        name = name.strip()
        override = name if name != plane.default_name else ""
        index = next((i for i, item in enumerate(ws.planes) if item is plane), None)
        if index is None or override == plane.name:
            return
        plane.name = override
        self._update_plane_browser_name(index)
        self._last_quality_report = None
        self._refresh_selection_info()
        self._refresh_analysis_panel()
        self.ortho_viewer._update_plane_metric_label()
        try:
            self._persist_plane_outputs(include_pixelwise=False)
        except OSError as exc:
            self._show_blocking_error(f"Could not save the plane name: {exc}", title="Rename Plane")

    def _reverse_plane_forward(self, index):
        if self._pipeline_running_guard("reversing plane flow direction"):
            return
        ws = self.workspace
        if index is None or not 0 <= index < len(ws.planes):
            return
        from pingu.core.plane_state import invalidate_planes, selected_metric, refresh_plane_consistency
        plane = ws.planes[index]
        if selected_metric(ws, index, current_only=False):
            answer = QtWidgets.QMessageBox.question(self, "Reverse positive direction",
                "Clear this plane’s measurements and recalculate with the opposite forward direction?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No, QtWidgets.QMessageBox.No)
            if answer != QtWidgets.QMessageBox.Yes:
                return
        if plane.placement.get("reverse_forward"):
            plane.placement.pop("reverse_forward")
        else:
            plane.placement["reverse_forward"] = True
        invalidate_planes(ws, [plane.plane_id], "Positive flow direction changed")
        plane.metrics = {}
        if index < len(ws.derived.plane_metrics):
            ws.derived.plane_metrics[index] = {}
        refresh_plane_consistency(ws)
        self._persist_plane_outputs(include_pixelwise=False)
        self.scene.update_plane_geometry(self._find_uid_by_indexed_data_key("plane", index))
        self._refresh_selection_info()
        self._schedule_plane_calculation(index)

    def _edit_context_plane(self, uid):
        self._select_view_plane(uid)
        self._toggle_selected_plane_edit()

    def _toggle_context_plane_visibility(self, uid):
        item = self._find_browser_item_by_uid(uid)
        obj = self.workspace.scene_objects.get(uid)
        if item is not None and obj is not None:
            self._set_browser_item_visibility(item, not obj.visible)
            self._sync_browser_parent_states(item)
            self._refresh_scene()

    def _set_context_plane_opacity(self, uid):
        obj = self.workspace.scene_objects.get(uid)
        if obj is None:
            return
        value, accepted = QtWidgets.QInputDialog.getDouble(self, 'Set Opacity',
            f'Opacity for {obj.name} (0–100%):', float(obj.opacity) * 100, 0, 100, 1)
        if accepted:
            self._set_browser_opacity_for_items([self._find_browser_item_by_uid(uid)], value / 100)
