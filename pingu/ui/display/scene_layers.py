from pyvista import _vtk
import numpy as np

from pingu.core.models import ObjectKind


class InteractionRenderingMixin:
    def _initialize_interaction_rendering(self):
        self._interaction_preview_active = False
        self._interaction_mapper_states = {}
        self._interaction_flow_uids = set()
        self._interaction_view_state = None
        self._interaction_observers = []

    def _ensure_interaction_rendering(self):
        for target, observer in self._interaction_observers:
            target.RemoveObserver(observer)
        self._interaction_observers.clear()
        iren = getattr(self.plotter, "iren", None)
        interactor = getattr(iren, "interactor", iren)
        if interactor is not None:
            style = interactor.GetInteractorStyle()
            for target in (interactor, style):
                if target is not None:
                    for event, active in (("StartInteractionEvent", True), ("EndInteractionEvent", False)):
                        observer = target.AddObserver(event, lambda o, e, a=active: self.set_interaction_preview(a))
                        self._interaction_observers.append((target, observer))
        self.plotter._pingu_interaction_preview = self.set_interaction_preview

    def _streamline_interaction_preview(self, obj, data):
        return (self._interaction_preview_active and obj.data_key == "streamlines_live"
                and self.workspace.streamline_params.display_style in {"tubes", "voxel_tubes"}
                and obj.tube_radius > 0 and data is not None
                and (obj.uid in self._interaction_flow_uids or data.n_points >= 50_000))

    def _apply_interaction_mapper_quality(self, obj):
        if not self._interaction_preview_active or obj.actor is None:
            return
        if not self._is_volume_object(obj):
            if (obj.data_key == "streamlines_live"
                    and self.workspace.streamline_params.display_style in {"tubes", "voxel_tubes"}
                    and obj.tube_radius > 0):
                data = self._build_dataset(obj.data_key)
                if self._streamline_interaction_preview(obj, data) and obj.uid not in self._interaction_flow_uids:
                    self._interaction_flow_uids.add(obj.uid)
                    self._update_dynamic_object(obj)
            return
        mapper = obj.actor.GetMapper()
        key = id(mapper)
        if key in self._interaction_mapper_states:
            return
        original = {}
        for name in ("AutoAdjustSampleDistances", "InteractiveAdjustSampleDistances", "SampleDistance", "ImageSampleDistance"):
            getter = getattr(mapper, "Get" + name, None)
            if getter is not None:
                original[name] = getter()
        self._interaction_mapper_states[key] = (mapper, original)
        spacing = max(float(np.min(np.asarray(self.workspace.resolution, dtype=float))), 0.1)
        if "InteractiveAdjustSampleDistances" in original:
            mapper.SetInteractiveAdjustSampleDistances(False)
        if "AutoAdjustSampleDistances" in original:
            mapper.SetAutoAdjustSampleDistances(False)
        if "ImageSampleDistance" in original:
            mapper.SetImageSampleDistance(max(3.0, original["ImageSampleDistance"]))
        if "SampleDistance" in original:
            mapper.SetSampleDistance(max(2.0 * spacing, original["SampleDistance"]))

    def set_interaction_preview(self, active, *, render=True):
        active = bool(active)
        if active == self._interaction_preview_active:
            return
        self._interaction_preview_active = active
        renderer = self.plotter.renderer
        window = self.plotter.render_window
        resolution = getattr(self.plotter, "_set_interaction_resolution", None)
        if callable(resolution):
            resolution(active)
        if active:
            self._interaction_view_state = (renderer.GetPass(), renderer.GetUseFXAA(), window.GetDesiredUpdateRate())
            renderer.SetPass(None)
            renderer.SetUseFXAA(False)
            window.SetDesiredUpdateRate(20.0)
            for obj in self.workspace.scene_objects.values():
                if obj.visible:
                    self._apply_interaction_mapper_quality(obj)
        else:
            for mapper, original in self._interaction_mapper_states.values():
                for name, value in original.items():
                    getattr(mapper, "Set" + name)(value)
            self._interaction_mapper_states.clear()
            flow_uids = tuple(self._interaction_flow_uids)
            self._interaction_flow_uids.clear()
            for uid in flow_uids:
                obj = self.workspace.scene_objects.get(uid)
                if obj is not None and obj.visible and obj.actor is not None:
                    self._update_dynamic_object(obj)
            if self._interaction_view_state is not None:
                render_pass, fxaa, update_rate = self._interaction_view_state
                renderer.SetPass(render_pass)
                renderer.SetUseFXAA(fxaa)
                window.SetDesiredUpdateRate(update_rate)
            self._interaction_view_state = None
            if render:
                getattr(self, "request_render", self.plotter.render)()

    def _close_interaction_rendering(self):
        self.set_interaction_preview(False, render=False)
        for target, observer in self._interaction_observers:
            target.RemoveObserver(observer)
        self._interaction_observers.clear()


class SceneLayersMixin:
    def _initialize_scene_layers(self):
        self._selected_layer_uids = set()
        self._selection_renderer = None
        self._hud_renderer = None
        self._front_props = {}
        self._hud_props = []
        self._clipping_renderer = None
        self._clipping_observer = None

    def _ensure_scene_layers(self):
        window = getattr(self.plotter, "render_window", None)
        main = getattr(self.plotter, "renderer", None)
        if window is None or main is None:
            return
        if self._clipping_renderer is not main:
            if self._clipping_renderer is not None:
                self._clipping_renderer.RemoveObserver(self._clipping_observer)
            self._clipping_renderer = main
            self._clipping_observer = main.AddObserver("StartEvent", self._update_scene_clipping_range)
        window.SetNumberOfLayers(max(4, window.GetNumberOfLayers()))
        for attribute, layer in (("_selection_renderer", 2), ("_hud_renderer", 3)):
            renderer = getattr(self, attribute)
            if renderer is None:
                renderer = _vtk.vtkRenderer()
                renderer.SetLayer(layer)
                renderer.SetInteractive(False)
                renderer.SetPreserveColorBuffer(True)
                renderer.SetPreserveDepthBuffer(False)
                renderer.SetBackgroundAlpha(0.0)
                window.AddRenderer(renderer)
                setattr(self, attribute, renderer)
            renderer.SetActiveCamera(main.GetActiveCamera())
            if attribute == "_selection_renderer":
                renderer.RemoveAllLights()
                for light in main.GetLights():
                    renderer.AddLight(light)

    def _update_scene_clipping_range(self, *_args):
        bounds = []
        for renderer in (self.plotter.renderer, self._plane_overlay_renderer, self._selection_renderer):
            if renderer is None or not renderer.GetDraw():
                continue
            value = np.asarray(renderer.ComputeVisiblePropBounds(), dtype=float)
            if np.all(np.isfinite(value)) and np.all(value[::2] <= value[1::2]):
                bounds.append(value)
        if bounds:
            rows = np.asarray(bounds)
            combined = np.empty(6)
            combined[::2] = rows[:, ::2].min(axis=0)
            combined[1::2] = rows[:, 1::2].max(axis=0)
            self.plotter.renderer.ResetCameraClippingRange(combined)


    def set_selected_layers(self, uids, on_top=None, render=True):
        previous = self._selected_layer_uids
        self._selected_layer_uids = set(uids or ())
        self._refresh_disc_selection(previous ^ self._selected_layer_uids)
        if on_top is not None:
            self.workspace.render_settings["selected_layer_on_top"] = bool(on_top)
            self._clear_content_widgets()
        self._ensure_scene_layers()
        for obj in self.workspace.scene_objects.values():
            self._place_selected_object(obj)
        self._place_selected_highlights()
        self._refresh_secondary_plane_highlights()
        self._refresh_plane_visibility()
        self._sync_content_widgets()
        if render:
            self.plotter.render()

    def _selection_on_top(self, uid):
        return (uid in self._selected_layer_uids
                and self.workspace.render_settings.get("selected_layer_on_top", True))

    def _place_selected_prop(self, actor, uid, home):
        if actor is None or home is None:
            return
        key = id(actor)
        if self._selection_on_top(uid):
            self._ensure_scene_layers()
            if key not in self._front_props:
                home.RemoveViewProp(actor)
                self._selection_renderer.AddViewProp(actor)
                self._front_props[key] = (actor, home)
        elif key in self._front_props:
            self._selection_renderer.RemoveViewProp(actor)
            self._front_props.pop(key)[1].AddViewProp(actor)

    def _place_selected_object(self, obj):
        from .measurement_view import compact_planes
        overlay = obj.kind == ObjectKind.PLANE and not compact_planes(self.workspace)
        home = self._ensure_plane_overlay_renderer() if overlay else self.plotter.renderer
        self._place_selected_prop(obj.actor, obj.uid, home)
        self._place_selected_prop(getattr(obj, "label_actor", None), obj.uid, home)

    def _place_selected_highlights(self):
        home = self._ensure_plane_overlay_renderer()
        for kind in ("plane", "path"):
            self._place_selected_prop(getattr(self, f"_highlight_{kind}_actor"),
                                      getattr(self, f"_highlight_{kind}_uid"), home)

    def _forget_front_prop(self, actor):
        if actor is not None:
            self._front_props.pop(id(actor), None)
            if self._selection_renderer is not None:
                self._selection_renderer.RemoveViewProp(actor)

    def _clear_scene_layers(self):
        self._selected_layer_uids.clear()
        self._front_props.clear()
        self._hud_props.clear()
        for renderer in (self._selection_renderer, self._hud_renderer):
            if renderer is not None:
                renderer.RemoveAllViewProps()

    def _clear_hud_scalar_bars(self):
        if self._hud_renderer is not None:
            for actor in self._hud_props:
                self._hud_renderer.RemoveViewProp(actor)
        self._hud_props.clear()

    def _place_hud_scalar_bar(self, actor):
        if actor is None:
            return
        self._ensure_scene_layers()
        self.plotter.renderer.RemoveViewProp(actor)
        self._hud_renderer.AddViewProp(actor)
        self._hud_props.append(actor)

    def _visible_scene_bounds(self):
        bounds = []
        for actor in self._tracked_actors.values():
            if actor is None or not actor.GetVisibility():
                continue
            value = np.asarray(actor.GetBounds(), dtype=float)
            if value.shape == (6,) and np.all(np.isfinite(value)) and np.all(value[::2] <= value[1::2]):
                bounds.append(value)
        if not bounds:
            return None
        rows = np.asarray(bounds)
        result = np.empty(6)
        result[::2], result[1::2] = rows[:, ::2].min(axis=0), rows[:, 1::2].max(axis=0)
        return tuple(result)
