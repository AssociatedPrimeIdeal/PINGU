import json

from PySide6 import QtCore, QtGui, QtWidgets

from pingu.core.models import ObjectKind, parse_indexed_data_key as _parse_grouped_index
from pingu.io.planes import assign_plane_names
from pingu.ui.display.content_rendering import ContentRenderControls
from pingu.ui.theme import interface_accent, readable_color, standard_icon, theme_colors


VIEW_KEY_ROLE = int(QtCore.Qt.UserRole) + 21


class _ContextStackItem(QtWidgets.QWidgetItem):

    def hasHeightForWidth(self):
        page = self.widget().currentWidget()
        return page is not None and page.hasHeightForWidth()

    def heightForWidth(self, width):
        return self.widget().heightForWidth(width)

    def minimumHeightForWidth(self, width):
        return self.heightForWidth(width)


class ContextStack(QtWidgets.QStackedWidget):

    def add_to(self, layout):
        self.setParent(layout.parentWidget())
        layout.addItem(_ContextStackItem(self))
        self.show()

    def sizeHint(self):
        page = self.currentWidget()
        return page.sizeHint() if page is not None else QtCore.QSize(0, 0)

    def minimumSizeHint(self):
        return QtCore.QSize(0, 0)

    def heightForWidth(self, width):
        page = self.currentWidget()
        if page is None:
            return 0
        height = page.heightForWidth(width)
        return height if height >= 0 else page.sizeHint().height()


class BrowserDelegate(QtWidgets.QStyledItemDelegate):
    def __init__(self, parent):
        super().__init__(parent)
        self._icons = {}

    def _icon(self, kind, color):
        key = (kind, color.rgba())
        if key in self._icons:
            return self._icons[key]
        pixmap = QtGui.QPixmap(32, 32)
        pixmap.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(pixmap)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.scale(2, 2)
        painter.setPen(QtGui.QPen(color, 1.2, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap, QtCore.Qt.RoundJoin))
        if kind == 'plane':
            painter.drawRoundedRect(QtCore.QRectF(3, 3, 10, 10), 1, 1)
        elif kind == 'path':
            path = QtGui.QPainterPath(QtCore.QPointF(3, 12))
            path.cubicTo(15, 13, 1, 4, 13, 4)
            painter.drawPath(path)
            painter.drawEllipse(QtCore.QPointF(3, 12), 1.5, 1.5)
            painter.drawEllipse(QtCore.QPointF(13, 4), 1.5, 1.5)
        elif kind == 'segmentation':
            painter.drawRoundedRect(QtCore.QRectF(2, 2, 12, 12), 2, 2)
            painter.drawLine(4, 8, 12, 8)
            painter.drawLine(8, 4, 8, 12)
        elif kind == 'flow':
            for y, end in ((4, 12), (8, 14), (12, 10)):
                painter.drawLine(QtCore.QPointF(2, y), QtCore.QPointF(end, y))
        elif kind == 'volume':
            painter.drawRect(QtCore.QRectF(3, 6, 8, 8))
            painter.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(3, 6), QtCore.QPointF(6, 2),
                                  QtCore.QPointF(14, 2), QtCore.QPointF(14, 10), QtCore.QPointF(11, 14)]))
            painter.drawLine(QtCore.QPointF(11, 6), QtCore.QPointF(14, 2))
        else:
            for y in (4, 8, 12):
                painter.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(2, y), QtCore.QPointF(8, y+2), QtCore.QPointF(14, y)]))
        painter.end()
        pixmap.setDevicePixelRatio(2)
        result = QtGui.QIcon(pixmap)
        self._icons[key] = result
        return result

    def paint(self, painter, option, index):
        if index.column() == 1:
            background = QtWidgets.QStyleOptionViewItem(option)
            self.initStyleOption(background, index)
            background.text = ''
            background.features &= ~(QtWidgets.QStyleOptionViewItem.HasCheckIndicator | QtWidgets.QStyleOptionViewItem.HasDisplay)
            widget = background.widget
            style = widget.style() if widget is not None else QtWidgets.QApplication.style()
            style.drawControl(QtWidgets.QStyle.CE_ItemViewItem, background, painter, widget)
            state = index.siblingAtColumn(0).data(QtCore.Qt.CheckStateRole)
            if state is None:
                return
            state = state.value if hasattr(state, 'value') else int(state)
            checked = state != QtCore.Qt.Unchecked.value
            color = option.palette.color(QtGui.QPalette.Text) if checked else option.palette.color(QtGui.QPalette.Disabled, QtGui.QPalette.Text)
            painter.save()
            painter.setRenderHint(QtGui.QPainter.Antialiasing)
            painter.translate(option.rect.center().x()-8, option.rect.center().y()-8)
            painter.setPen(QtGui.QPen(color, 1.15, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap))
            if state == QtCore.Qt.PartiallyChecked.value:
                painter.setOpacity(.65)
            eye = QtGui.QPainterPath(QtCore.QPointF(1, 8))
            eye.cubicTo(5, 2, 11, 2, 15, 8)
            eye.cubicTo(11, 14, 5, 14, 1, 8)
            painter.drawPath(eye)
            painter.drawEllipse(QtCore.QPointF(8, 8), 2, 2)
            if not checked:
                painter.drawLine(QtCore.QPointF(2, 2), QtCore.QPointF(14, 14))
            painter.restore()
            return
        styled = QtWidgets.QStyleOptionViewItem(option)
        self.initStyleOption(styled, index)
        styled.features &= ~QtWidgets.QStyleOptionViewItem.HasCheckIndicator
        text = str(index.siblingAtColumn(1).data() or '').lower()
        kind = 'layers'
        tone = None
        if text in {'path', 'branch', 'skeleton', 'graph', 'analysis branch', 'connection'}:
            kind, tone = 'path', 'geometry'
        elif text == 'plane':
            kind, tone = 'plane', 'edit'
        elif text == 'flow':
            kind, tone = 'flow', 'measure'
        elif text == 'segmentation':
            kind, tone = 'segmentation', 'measure'
        elif text in {'aux', 'metric'}:
            kind = 'volume'
            tone = 'review' if text == 'metric' else None
        group = index.parent()
        while group.isValid() and group.parent().isValid():
            group = group.parent()
        if group.isValid():
            group_name = str(group.data() or '')
            for prefix, title in (('segmask', 'Segmentation'), ('skeleton', 'Skeleton'),
                                  ('graph', 'Graph'), ('forks', 'Forks')):
                if styled.text == f'{prefix}_{group_name}':
                    styled.text = title
                    break
        else:
            titles = {"aorta_systemic_branches": "Aorta & branches", "pulmonary_arteries": "Pulmonary arteries",
                      "portal_splenic_venous": "Portal & splenic veins", "intracranial_anterior_arteries": "Anterior circulation",
                      "vertebrobasilar_arteries": "Posterior circulation", "intracranial_veins": "Intracranial veins",
                      "single_label": "Vessels"}
            styled.text = titles.get(styled.text, styled.text)
            styled.font.setWeight(QtGui.QFont.Weight.DemiBold)
            background = QtGui.QColor(theme_colors(styled.widget)['inset'])
            if index.data() == self.parent().active_group:
                accent = styled.palette.color(QtGui.QPalette.Text)
                background = QtGui.QColor.fromRgbF(*(
                    .80 * base + .20 * tint for base, tint in zip(background.getRgbF()[:3], accent.getRgbF()[:3])))
            styled.backgroundBrush = QtGui.QBrush(background)
        if text in {"aux", "metric"} and "_" in styled.text:
            styled.text = styled.text.replace("_", " ").replace("wss", "WSS").replace("tke", "TKE")
            styled.text = styled.text[:1].upper() + styled.text[1:]
        color = (QtGui.QColor(interface_accent(tone, styled.widget)) if tone
                 else option.palette.color(QtGui.QPalette.Text))
        styled.icon = self._icon(kind, color)
        styled.decorationSize = QtCore.QSize(16, 16)
        styled.features |= QtWidgets.QStyleOptionViewItem.HasDecoration
        widget = styled.widget
        style = widget.style() if widget is not None else QtWidgets.QApplication.style()
        style.drawControl(QtWidgets.QStyle.CE_ItemViewItem, styled, painter, widget)

    def sizeHint(self, option, index):
        hint = super().sizeHint(option, index)
        return QtCore.QSize(hint.width(), max(30, hint.height()))

    def editorEvent(self, event, model, option, index):
        if event.type() in {QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonRelease,
                            QtCore.QEvent.MouseButtonDblClick}:
            return False
        return super().editorEvent(event, model, option, index)


class BrowserTree(QtWidgets.QTreeWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.active_group = None
        self.setObjectName('browserObjects')
        self.setColumnCount(2)
        self.setHeaderLabels(['Name', 'Visibility'])
        self.setHeaderHidden(True)
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)
        self.header().setSectionResizeMode(1, QtWidgets.QHeaderView.Fixed)
        self.setColumnWidth(1, 32)
        self.setIndentation(14)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setUniformRowHeights(False)
        self.setItemDelegate(BrowserDelegate(self))
        font = self.font(); font.setPixelSize(14); self.setFont(font)

    def set_active_group(self, name):
        self.active_group = name
        self.viewport().update()

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.RightButton:
            event.accept()
            return
        index = self.indexAt(event.position().toPoint())
        if event.button() == QtCore.Qt.LeftButton and index.isValid() and index.column() == 1:
            item = self.itemFromIndex(index)
            if item.flags() & QtCore.Qt.ItemIsUserCheckable:
                item.setCheckState(0, QtCore.Qt.Unchecked if item.checkState(0) == QtCore.Qt.Checked else QtCore.Qt.Checked)
                self._visibility_press_active = True
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.RightButton:
            event.accept()
            return
        if event.button() == QtCore.Qt.LeftButton and getattr(self, '_visibility_press_active', False):
            self._visibility_press_active = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == QtCore.Qt.RightButton:
            event.accept()
            return
        index = self.indexAt(event.position().toPoint())
        if event.button() == QtCore.Qt.LeftButton and index.isValid() and index.column() == 1:
            self.mousePressEvent(event)
            return
        super().mouseDoubleClickEvent(event)


class BrowserStateMixin:
    def _browser_view_key(self, item):
        if item is None:
            return None
        stored = item.data(0, VIEW_KEY_ROLE)
        if stored is not None:
            return stored
        uid = item.data(0, QtCore.Qt.UserRole)
        obj = self.workspace.scene_objects.get(uid) if uid else None
        if obj is not None:
            return ('object', str(obj.uid))
        parent = item.parent()
        return ('node', item.text(0), self._browser_view_key(parent))

    def _capture_browser_view(self):
        tree = self.tree_objects
        scope = (id(self.workspace), str(self.workspace.paths.flow_path))
        if getattr(self, '_browser_case_scope', None) != scope:
            return None
        if not tree.topLevelItemCount():
            return None
        selected, expanded, known = set(), set(), set()
        iterator = QtWidgets.QTreeWidgetItemIterator(tree)
        while iterator.value():
            item = iterator.value()
            key = self._browser_view_key(item)
            if key is not None:
                known.add(key)
                if item.isSelected(): selected.add(key)
                if item.isExpanded(): expanded.add(key)
            iterator += 1
        return selected, expanded, self._browser_view_key(tree.currentItem()), known, tree.verticalScrollBar().value()

    def _restore_browser_view(self, state):
        self._browser_case_scope = (id(self.workspace), str(self.workspace.paths.flow_path))
        if state is None:
            return
        selected, expanded, current, known, scroll = state
        iterator = QtWidgets.QTreeWidgetItemIterator(self.tree_objects)
        current_item = None
        while iterator.value():
            item = iterator.value()
            key = self._browser_view_key(item)
            if key in known:
                item.setExpanded(key in expanded)
            item.setSelected(key in selected)
            if key == current:
                current_item = item
            iterator += 1
        if current_item is not None:
            self.tree_objects.setCurrentItem(current_item, 0, QtCore.QItemSelectionModel.NoUpdate)
        self.tree_objects.doItemsLayout()
        self.tree_objects.verticalScrollBar().setValue(scroll)

    def _compact_browser_types(self):
        iterator = QtWidgets.QTreeWidgetItemIterator(self.tree_objects)
        candidates = []
        while iterator.value():
            item = iterator.value()
            if item.text(1) == 'Type' and item.text(0) != 'Paths' and item.childCount() == 1:
                child = item.child(0)
                if child.data(0, QtCore.Qt.UserRole) is not None:
                    candidates.append(item)
            iterator += 1
        for item in candidates:
            parent = item.parent()
            if parent is not None:
                index = parent.indexOfChild(item)
                child = item.takeChild(0)
                parent.takeChild(index)
                parent.insertChild(index, child)
        iterator = QtWidgets.QTreeWidgetItemIterator(self.tree_objects)
        while iterator.value():
            item = iterator.value()
            uid = item.data(0, QtCore.Qt.UserRole)
            obj = self.workspace.scene_objects.get(uid) if uid else None
            if obj is not None:
                key = obj.data_key if obj.data_key.startswith("segmask_group_") else 'object:'+str(obj.uid)
                if str(obj.data_key).startswith(('plane_', 'pathline_')):
                    suffix = str(obj.data_key).rsplit('_', 1)[-1]
                    index = int(suffix) if suffix.isdigit() else -1
                    if 0 <= index < len(self.workspace.planes):
                        plane_id = getattr(self.workspace.planes[index], 'plane_id', None)
                        if plane_id:
                            key = ('plane:' if str(obj.data_key).startswith('plane_') else 'pathline:')+str(plane_id)
                item.setData(0, VIEW_KEY_ROLE, key)
            elif item.data(0, int(QtCore.Qt.UserRole)+1) == 'path':
                for child_index in range(item.childCount()):
                    child = item.child(child_index)
                    child_obj = self.workspace.scene_objects.get(child.data(0, QtCore.Qt.UserRole))
                    if child_obj is not None and str(child_obj.data_key).startswith('smooth_path_'):
                        item.setData(0, VIEW_KEY_ROLE, 'path-node:'+str(child_obj.uid))
                        break
            if item.flags() & QtCore.Qt.ItemIsUserCheckable:
                item.setToolTip(1, 'Show or hide '+item.text(0))
            iterator += 1

    def _build_browser(self, parent):
        self.browser_panel = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(self.browser_panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self._browser_parking = QtWidgets.QWidget(self.browser_panel)
        self._browser_parking.hide()
        parking_layout = QtWidgets.QVBoxLayout(self._browser_parking)
        self._build_browser_tools(lay)
        self.tree_objects = BrowserTree()
        self.tree_objects.setMinimumHeight(120)
        self.tree_objects.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.tree_objects.itemSelectionChanged.connect(self._on_browser_select)
        self.tree_objects.itemChanged.connect(self._on_tree_item_changed)
        self.tree_objects.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tree_objects.customContextMenuRequested.connect(self._on_browser_ctx_menu)
        lay.addWidget(self.tree_objects, 1)

        self.browser_options_menu = QtWidgets.QMenu(self)
        for name, title, callback in (
                ('chk_all_planes_visible', 'Show all planes', lambda checked: self._set_render_category_visibility('planes', checked)),
                ('chk_all_paths_visible', 'Show all paths', lambda checked: self._set_render_category_visibility('paths', checked)),
                ('chk_all_pathlines_visible', 'Show all pathlines', lambda checked: self._set_render_category_visibility('pathlines', checked))):
            box = QtWidgets.QCheckBox(title)
            box.setTristate(True)
            box.clicked.connect(callback)
            setattr(self, name, box)
            action = QtWidgets.QWidgetAction(self.browser_options_menu)
            action.setDefaultWidget(box)
            self.browser_options_menu.addAction(action)
        self.chk_focus_group = QtWidgets.QCheckBox('Focus active group')
        self.chk_focus_group.setToolTip('Show planes from the current vessel group and dim the other vessels.')
        self.chk_focus_group.toggled.connect(self._on_focus_group_changed)
        action = QtWidgets.QWidgetAction(self.browser_options_menu)
        action.setDefaultWidget(self.chk_focus_group)
        self.browser_options_menu.addAction(action)
        self.chk_selection_on_top = QtWidgets.QCheckBox('Selection on top')
        self.chk_selection_on_top.setChecked(self.workspace.render_settings.get("selected_layer_on_top", True))
        self.chk_selection_on_top.toggled.connect(self._on_selection_on_top_changed)
        action = QtWidgets.QWidgetAction(self.browser_options_menu)
        action.setDefaultWidget(self.chk_selection_on_top)
        self.browser_options_menu.addAction(action)
        self.browser_options_menu.addSeparator()
        self.btn_delete_obj = QtGui.QAction('Delete selected', self)
        self.btn_delete_obj.setIcon(standard_icon(self, 'SP_TrashIcon'))
        self.btn_delete_obj.triggered.connect(self._on_delete_object)
        self.browser_options_menu.addAction(self.btn_delete_obj)
        self.browser_options_menu.addSeparator()
        self.browser_options_button.setMenu(self.browser_options_menu)

        opacity_row = QtWidgets.QHBoxLayout()
        self.label_browser_opacity = QtWidgets.QLabel('Opacity: —')
        self.slider_browser_opacity = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.slider_browser_opacity.setRange(0, 100)
        self.slider_browser_opacity.setValue(100)
        self.slider_browser_opacity.setEnabled(False)
        self.slider_browser_opacity.setToolTip('Adjust opacity for selected objects')
        self.slider_browser_opacity.valueChanged.connect(self._on_browser_opacity_changed)
        opacity_row.addWidget(self.label_browser_opacity)
        opacity_row.addWidget(self.slider_browser_opacity, 1)
        self._build_layer_appearance(parking_layout)
        self.appearance_layout.addLayout(opacity_row)
        self.content_render_controls = ContentRenderControls(self)
        self.content_render_controls.settingsChanged.connect(self._on_content_render_settings)
        self.content_render_controls.positionChanged.connect(self._on_content_render_position)
        self.content_render_controls.interactionChanged.connect(lambda active: self.scene.set_interaction_preview(active))
        self.appearance_layout.addWidget(self.content_render_controls)
        self.content_render_controls.layout().labelForField(self.content_render_controls.cmap).hide()
        self.content_render_controls.cmap.hide()
        self.plane_display_controls = QtWidgets.QWidget()
        self._build_plane_display_controls(QtWidgets.QVBoxLayout(self.plane_display_controls))
        self.appearance_layout.addWidget(self.plane_display_controls)
        parent.addWidget(self.browser_panel, 1)

    def _on_focus_group_changed(self, enabled):
        self.workspace.render_settings["focus_active_group"] = enabled
        self.scene.focus_group()
        self.scene.request_render()

    def _browser_group_name(self, obj):
        group_name = str(getattr(obj, "group_name", "") or "")
        return group_name if group_name else "Global"

    def _browser_type_name(self, obj):
        data_key = str(getattr(obj, "data_key", "") or "")
        if data_key == "segmask_raw_surface" or data_key.startswith("segmask_group_"):
            return "Segmentation"
        if data_key == "pcmra_volume":
            return "PC-MRA"
        if data_key == "magnitude_volume" or data_key.startswith("content_volume_"):
            return "3D Volumes"
        if data_key == "noise_region":
            return "Noise"
        if data_key == "pwv_planes":
            return "PWV"
        if data_key.startswith("skeleton_") or obj.kind == ObjectKind.SKELETON:
            return "Skeleton"
        if data_key.startswith("graph_") or obj.kind == ObjectKind.GRAPH:
            return "Graph"
        if data_key.startswith("forks_"):
            return "Forks"
        if data_key.startswith("smooth_path_") or obj.kind == ObjectKind.BRANCH:
            return "Paths"
        if obj.kind == ObjectKind.PLANE:
            return "Planes"
        if data_key.startswith("pathline_"):
            return "Pathlines"
        if data_key == "streamlines_live":
            return "Streamlines"
        if data_key == "wss_surface_live":
            return "WSS"
        if data_key == "tke_volume":
            return "TKE"
        if data_key == "vorticity_magnitude_volume":
            return "Vorticity Magnitude"
        if data_key == "q_criterion_volume":
            return "Q-Criterion"
        if data_key == "swirling_strength_volume":
            return "Swirling Strength"
        if data_key == "dissipation_volume":
            return "Viscous Dissipation"
        if data_key == "pressure_gradient_volume":
            return "Pressure Gradient"
        if data_key == "relative_pressure_volume":
            return "Relative Pressure"
        if obj.kind == ObjectKind.METRIC:
            return "Metrics"
        if obj.kind == ObjectKind.FLOW:
            return "Flow"
        if obj.kind == ObjectKind.AUX:
            return "Aux"
        return str(obj.kind.value)

    def _browser_type_sort_key(self, type_name):
        order = [
            "PC-MRA",
            "3D Volumes",
            "Noise",
            "Segmentation",
            "Skeleton",
            "Graph",
            "Forks",
            "Paths",
            "Unbound Planes",
            "Planes",
            "Pathlines",
            "Streamlines",
            "PWV",
            "WSS",
            "TKE",
            "Vorticity Magnitude",
            "Q-Criterion",
            "Swirling Strength",
            "Viscous Dissipation",
            "Pressure Gradient",
            "Relative Pressure",
            "Metrics",
            "Flow",
            "Aux",
        ]
        try:
            return (order.index(str(type_name)), str(type_name).lower())
        except ValueError:
            return (len(order), str(type_name).lower())

    def _browser_path_index_for_object(self, obj):
        if obj is None:
            return None
        data_key = str(getattr(obj, "data_key", "") or "")
        if data_key.startswith("smooth_path_") or obj.kind == ObjectKind.BRANCH:
            return _parse_path_index(data_key)
        if obj.kind == ObjectKind.PLANE:
            plane_idx = _parse_plane_index(data_key)
        elif data_key.startswith("pathline_"):
            plane_idx = _parse_pathline_index(data_key)
        else:
            return None
        if plane_idx is None or not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return None
        path_idx = int(getattr(self.workspace.planes[int(plane_idx)], "path_index", -1))
        return path_idx if path_idx >= 0 else None

    def _browser_plane_group_name(self, plane_idx):
        if not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return "Global"
        plane_group = str(getattr(self.workspace.planes[int(plane_idx)], "group_name", "") or "")
        return plane_group if plane_group else "Global"

    def _browser_plane_path_key(self, plane_idx):
        if not (0 <= int(plane_idx) < len(self.workspace.planes)):
            return None
        plane = self.workspace.planes[int(plane_idx)]
        path_idx = int(getattr(plane, "path_index", -1))
        if path_idx < 0:
            return None
        return self._browser_plane_group_name(plane_idx), path_idx

    def _browser_path_label(self, group_name, path_idx):
        path_idx = int(path_idx)
        count = sum(
            1
            for plane in self.workspace.planes
            if int(getattr(plane, "path_index", -1)) == path_idx
            and str(getattr(plane, "group_name", "") or "") == ("" if group_name == "Global" else str(group_name))
        )
        suffix = "plane" if count == 1 else "planes"
        hierarchy = self.workspace.path_info[path_idx].get("hierarchy", {}) if 0 <= path_idx < len(self.workspace.path_info) else {}
        if not hierarchy:
            return f"Path {path_idx} · {count} {suffix}"
        names = "/".join(hierarchy.get("label_names", [])) or "Unlabeled"
        level = hierarchy.get("group_level")
        grade = f"G{level}" if level is not None else "G?"
        loop = " · Loop" if hierarchy.get("loop_id") else " · Cycle" if hierarchy.get("topological_cycle") else ""
        return f"Path {path_idx} · {names} · {grade}{loop} · {count} {suffix}"

    def _browser_subgroup_nodes(self, container, records, checked=True):
        subgroups = {}
        indices = sorted({record["subgroup_index"] for record in records.values() if "subgroup_index" in record})
        for index in indices:
            members = [record for record in records.values() if record.get("subgroup_index") == index]
            names = "/".join(sorted({name for record in members for name in record.get("label_names", [])})) or "Unlabeled"
            item = QtWidgets.QTreeWidgetItem([f"Subgroup {index + 1} · {names} · {len(members)} paths", "Subgroup"])
            item.setData(0, _BROWSER_NODE_ROLE, "subgroup")
            item.setToolTip(0, f"{members[0]['subgroup_id']}\nOne connected graph component. Inlets and grades are independent of other subgroups.")
            self._browser_make_checkable(item, checked)
            container.addChild(item)
            item.setExpanded(True)
            subgroups[index] = item
        return subgroups

    def _browser_apply_path_hierarchy(self, group_entry):
        nodes = {index: item for (_group, index), item in group_entry["paths"].items()}
        container = group_entry["types"].get("Paths")
        if container is None:
            return
        records = {index: self.workspace.path_info[index].get("hierarchy", {}) for index in nodes
                   if 0 <= index < len(self.workspace.path_info)}
        subgroups = self._browser_subgroup_nodes(container, records)
        loops = {}

        def move(item, parent):
            if item.parent() is not None:
                item.parent().removeChild(item)
            parent.addChild(item)

        for index, record in records.items():
            loop_id = record.get("loop_id")
            if loop_id and loop_id not in loops:
                level = record.get("group_level")
                item = QtWidgets.QTreeWidgetItem([f"Loop · G{level if level is not None else '?'}", "Loop"])
                item.setData(0, _BROWSER_NODE_ROLE, "loop")
                item.setToolTip(0, loop_id + "\nOriginal paths and all connections are retained.")
                self._browser_make_checkable(item)
                subgroups.get(record.get("subgroup_index"), container).addChild(item)
                loops[loop_id] = item
        for index, record in records.items():
            parent_index = record.get("display_parent_path_index")
            loop_id = record.get("loop_id")
            if loop_id:
                move(nodes[index], loops[loop_id])
            elif parent_index in nodes:
                parent_loop = records.get(parent_index, {}).get("loop_id")
                move(nodes[index], loops[parent_loop] if parent_loop else nodes[parent_index])
            else:
                move(nodes[index], subgroups.get(record.get("subgroup_index"), container))
            tooltip = dict(record)
            nodes[index].setToolTip(0, nodes[index].text(0) + "\n" + json.dumps(tooltip, ensure_ascii=False, indent=2))
            for other in record.get("reference_parent_path_indices", []):
                if other == index:
                    continue
                reference = QtWidgets.QTreeWidgetItem([f"↗ Upstream Path {other}", "Connection"])
                reference.setFlags(reference.flags() & ~QtCore.Qt.ItemIsUserCheckable)
                reference.setData(0, _BROWSER_NODE_ROLE, "path_reference")
                reference.setData(0, _BROWSER_PATH_INDEX_ROLE, other)
                reference.setToolTip(0, "Additional graph connection; this reference does not duplicate visibility controls.")
                nodes[index].addChild(reference)
        for loop_id, item in loops.items():
            members = [index for index, record in records.items() if record.get("loop_id") == loop_id]
            parents = {parent for index in members for parent in records[index].get("parent_path_indices", [])
                       if parent in nodes and parent not in members}
            if parents:
                parent = min(parents, key=lambda index: (-(records[index].get("group_level") or 0), index))
                parent_loop = records[parent].get("loop_id")
                move(item, loops[parent_loop] if parent_loop else nodes[parent])

    def _browser_make_checkable(self, item, checked=True):
        item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable)
        item.setCheckState(0, QtCore.Qt.Checked if checked else QtCore.Qt.Unchecked)
        return item

    def _browser_add_leaf(self, parent, obj, *, name=None):
        display_name = name or ('Centerline' if str(obj.data_key).startswith('smooth_path_') else obj.name)
        item = QtWidgets.QTreeWidgetItem([str(display_name), obj.kind.value])
        tooltip = str(name or obj.name)
        if str(getattr(obj, "data_key", "")) == "pcmra_volume":
            tooltip += "\nShift+left-drag in 3D: window width / window level"
        item.setToolTip(0, tooltip)
        item.setToolTip(1, obj.kind.value)
        item.setData(0, QtCore.Qt.UserRole, obj.uid)
        self._browser_make_checkable(item, bool(obj.visible))
        parent.addChild(item)
        return item

    def _browser_add_path_node(self, group_entry, path_idx):
        path_idx = int(path_idx)
        key = (str(group_entry["name"]), path_idx)
        existing = group_entry["paths"].get(key)
        if existing is not None:
            return existing
        type_item = group_entry["types"].setdefault("Paths", None)
        if type_item is None:
            type_item = QtWidgets.QTreeWidgetItem(["Paths", "Type"])
            type_item.setToolTip(0, "Paths")
            type_item.setToolTip(1, "Type")
            self._browser_make_checkable(type_item)
            group_entry["types"]["Paths"] = type_item
            group_entry["item"].addChild(type_item)
        path_item = QtWidgets.QTreeWidgetItem([self._browser_path_label(group_entry["name"], path_idx), "Path"])
        path_item.setToolTip(0, self._browser_path_label(group_entry["name"], path_idx))
        path_item.setToolTip(1, "Path and associated planes")
        path_item.setData(0, _BROWSER_NODE_ROLE, "path")
        path_item.setData(0, _BROWSER_PATH_INDEX_ROLE, path_idx)
        path_item.setData(0, _BROWSER_GROUP_ROLE, str(group_entry["name"]))
        self._browser_make_checkable(path_item)
        type_item.addChild(path_item)
        group_entry["paths"][key] = path_item
        return path_item

    def _browser_sort_path_children(self, path_item):
        children = [path_item.child(i) for i in range(path_item.childCount())]
        def sort_key(item):
            uid = item.data(0, QtCore.Qt.UserRole)
            obj = self.workspace.scene_objects.get(uid) if uid is not None else None
            if obj is not None and (obj.kind == ObjectKind.BRANCH or str(obj.data_key).startswith("smooth_path_")):
                return (0, -1.0, str(item.text(0)).lower())
            if obj is not None and obj.kind == ObjectKind.PLANE:
                plane_idx = _parse_plane_index(obj.data_key)
                distance = float(getattr(self.workspace.planes[int(plane_idx)], "distance", 0.0)) if plane_idx is not None and 0 <= int(plane_idx) < len(self.workspace.planes) else 0.0
                return (1, distance, int(plane_idx) if plane_idx is not None else 10**9)
            return (2, 0.0, str(item.text(0)).lower())
        children.sort(key=sort_key)
        for idx, child in enumerate(children):
            path_item.removeChild(child)
            path_item.insertChild(idx, child)
        path_item.setCheckState(0, self._browser_check_state_for_item(path_item))

    def _browser_sort_path_nodes(self, type_item):
        nodes = [type_item.child(i) for i in range(type_item.childCount())]
        def sort_key(item):
            raw = item.data(0, _BROWSER_PATH_INDEX_ROLE)
            try:
                return (0, int(raw))
            except (TypeError, ValueError):
                return (1, str(item.text(0)).lower())
        nodes.sort(key=sort_key)
        for idx, node in enumerate(nodes):
            type_item.removeChild(node)
            type_item.insertChild(idx, node)
            if node.data(0, _BROWSER_NODE_ROLE) in {"path", "loop", "subgroup"}:
                self._browser_sort_path_nodes(node)
                self._browser_sort_path_children(node)

    def _iter_browser_leaf_items(self, item):
        if item is None:
            return
        uid = item.data(0, QtCore.Qt.UserRole)
        if uid is not None:
            yield item
        for i in range(item.childCount()):
            yield from self._iter_browser_leaf_items(item.child(i))

    def _browser_check_state_for_item(self, item):
        objects = self.workspace.scene_objects
        visible = {bool(objects[uid].visible) for leaf in self._iter_browser_leaf_items(item)
                   if (uid := leaf.data(0, QtCore.Qt.UserRole)) in objects}
        if len(visible) > 1:
            return QtCore.Qt.PartiallyChecked
        return QtCore.Qt.Checked if True in visible else QtCore.Qt.Unchecked

    def _sync_browser_parent_states(self, item):
        parent = item if item.childCount() else item.parent()
        while parent is not None:
            parent.setCheckState(0, self._browser_check_state_for_item(parent))
            parent = parent.parent()

    def _set_browser_item_visibility(self, item, visible):
        target_state = QtCore.Qt.Checked if visible else QtCore.Qt.Unchecked
        refresh_segmentation = False
        uid = item.data(0, QtCore.Qt.UserRole)
        item.setCheckState(0, target_state)
        if uid is not None:
            obj = self.workspace.scene_objects.get(uid)
            if obj is not None:
                obj.visible = bool(visible)
                if obj.data_key == "segmask_raw_surface":
                    self.workspace.segmentation.visible = bool(visible)
                    refresh_segmentation = True
                self.scene.apply_object_properties(obj, render=False, refresh_scalar_bar=False)
        for i in range(item.childCount()):
            refresh_segmentation = self._set_browser_item_visibility(item.child(i), visible) or refresh_segmentation
        return refresh_segmentation

    def _find_browser_item_by_uid(self, uid):
        if uid is None:
            return None

        def _search(node):
            if node.data(0, QtCore.Qt.UserRole) == uid:
                return node
            for idx in range(node.childCount()):
                found = _search(node.child(idx))
                if found is not None:
                    return found
            return None

        for i in range(self.tree_objects.topLevelItemCount()):
            found = _search(self.tree_objects.topLevelItem(i))
            if found is not None:
                return found
        return None

    def _collect_browser_uids(self, item):
        return [leaf.data(0, QtCore.Qt.UserRole) for leaf in self._iter_browser_leaf_items(item) if leaf.data(0, QtCore.Qt.UserRole) is not None]

    def _refresh_browser(self):
        assign_plane_names(self.workspace)
        view_state = self._capture_browser_view()
        self.tree_objects.blockSignals(True)
        self.tree_objects.clear()
        groups = {}
        path_objects = []
        plane_objects = []
        pathline_objects = []

        def ensure_group(obj, group_name=None):
            group_name = str(group_name or self._browser_group_name(obj))
            if group_name in groups:
                return groups[group_name]
            top = QtWidgets.QTreeWidgetItem([group_name, "Group"])
            top.setToolTip(0, group_name)
            top.setToolTip(1, "Group")
            self._browser_make_checkable(top)
            color_name = str(getattr(obj, "browser_color", "") or "")
            if color_name:
                color = QtGui.QColor(color_name)
                if color.isValid():
                    top.setForeground(0, QtGui.QBrush(readable_color(color, self)))
            entry = {"name": group_name, "item": top, "types": {}, "paths": {}}
            groups[group_name] = entry
            self.tree_objects.addTopLevelItem(top)
            return entry

        def ensure_type(group_entry, type_name):
            type_map = group_entry["types"]
            if type_name in type_map:
                return type_map[type_name]
            type_item = QtWidgets.QTreeWidgetItem([type_name, "Type"])
            type_item.setToolTip(0, type_name)
            type_item.setToolTip(1, "Type")
            self._browser_make_checkable(type_item)
            type_map[type_name] = type_item
            group_entry["item"].addChild(type_item)
            return type_item

        for obj in self.workspace.scene_objects.values():
            if str(obj.data_key).startswith("hierarchy_path_"):
                continue
            if obj.data_key == "branch_surface":
                continue
            if obj.kind == ObjectKind.BRANCH or str(obj.data_key).startswith("smooth_path_"):
                path_objects.append(obj)
                ensure_group(obj)
            elif obj.kind == ObjectKind.PLANE:
                plane_objects.append(obj)
                ensure_group(obj)
            elif str(obj.data_key).startswith("pathline_"):
                pathline_objects.append(obj)
                ensure_group(obj)
            else:
                group_entry = ensure_group(obj)
                self._browser_add_leaf(ensure_type(group_entry, self._browser_type_name(obj)), obj)

        for obj in path_objects:
            group_entry = ensure_group(obj)
            path_idx = self._browser_path_index_for_object(obj)
            if path_idx is None:
                self._browser_add_leaf(ensure_type(group_entry, "Paths"), obj)
                continue
            self._browser_add_leaf(self._browser_add_path_node(group_entry, path_idx), obj)

        plane_items = {}
        for obj in plane_objects:
            plane_idx = _parse_plane_index(obj.data_key)
            if plane_idx is not None and 0 <= plane_idx < len(self.workspace.planes):
                obj.name = self.workspace.planes[plane_idx].display_name
            group_entry = ensure_group(obj)
            path_key = self._browser_plane_path_key(plane_idx) if plane_idx is not None else None
            if path_key is None:
                plane_item = self._browser_add_leaf(ensure_type(group_entry, "Unbound Planes"), obj)
            else:
                path_group, path_idx = path_key
                group_entry = ensure_group(obj, path_group)
                plane_item = self._browser_add_leaf(self._browser_add_path_node(group_entry, path_idx), obj)
            if plane_idx is not None:
                plane_items[int(plane_idx)] = plane_item

        for obj in pathline_objects:
            plane_idx = _parse_pathline_index(obj.data_key)
            path_group = self._browser_plane_group_name(int(plane_idx)) if plane_idx is not None else None
            group_entry = ensure_group(obj, path_group) if path_group else ensure_group(obj)
            plane_item = plane_items.get(int(plane_idx)) if plane_idx is not None else None
            if plane_item is not None:
                self._browser_add_leaf(plane_item, obj)
                plane_item.setCheckState(0, self._browser_check_state_for_item(plane_item))
                continue
            path_idx = self._browser_path_index_for_object(obj)
            if path_idx is not None:
                self._browser_add_leaf(self._browser_add_path_node(group_entry, path_idx), obj)
            else:
                self._browser_add_leaf(ensure_type(group_entry, "Pathlines"), obj)

        for group_entry in groups.values():
            self._browser_apply_path_hierarchy(group_entry)
            top = group_entry["item"]
            type_items = list(group_entry["types"].items())
            type_items.sort(key=lambda pair: self._browser_type_sort_key(pair[0]))
            for idx, (_type_name, type_item) in enumerate(type_items):
                top.removeChild(type_item)
                top.insertChild(idx, type_item)
                if _type_name == "Paths":
                    self._browser_sort_path_nodes(type_item)
                type_item.setCheckState(0, self._browser_check_state_for_item(type_item))
            top.setCheckState(0, self._browser_check_state_for_item(top))
        for i in range(self.tree_objects.topLevelItemCount()):
            top = self.tree_objects.topLevelItem(i)
            top.setExpanded(True)
            for j in range(top.childCount()):
                type_item = top.child(j)
                type_item.setExpanded(type_item.text(0) == "Paths")
                for k in range(type_item.childCount()):
                    type_item.child(k).setExpanded(False)
        self._compact_browser_types()
        self._restore_browser_view(view_state)
        self.tree_objects.blockSignals(False)
        self._sync_render_category_visibility_controls()
        self._refresh_browser_opacity_control()
        self._refresh_content_render_controls()

        with QtCore.QSignalBlocker(self.chk_focus_group):
            self.chk_focus_group.setChecked(self.workspace.render_settings.get("focus_active_group", False))
        self.chk_selection_on_top.blockSignals(True)
        self.chk_selection_on_top.setChecked(self.workspace.render_settings.get("selected_layer_on_top", True))
        self.chk_selection_on_top.blockSignals(False)
        self.scene.set_selected_layers([obj.uid for obj in self._browser_selected_objects()], render=False)
        self._sync_context_panels()


def _parse_plane_index(data_key):
    return _parse_grouped_index(data_key, "plane")


def _parse_path_index(data_key):
    return _parse_grouped_index(data_key, "smooth_path")


def _parse_pathline_index(data_key):
    return _parse_grouped_index(data_key, "pathline")


_BROWSER_NODE_ROLE = int(QtCore.Qt.UserRole) + 1


_BROWSER_PATH_INDEX_ROLE = int(QtCore.Qt.UserRole) + 2


_BROWSER_GROUP_ROLE = int(QtCore.Qt.UserRole) + 3
