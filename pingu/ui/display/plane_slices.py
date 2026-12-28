import hashlib
import weakref

import numpy as np
from scipy.ndimage import map_coordinates
from skimage.measure import find_contours

from pingu.runtime.resources import ByteLRUCache
from pingu.ui.editing.contours import rounded_display_boundary
from .slice_view import anatomical_plane_title


class PlaneSliceMixin:
    def _sync_slice_sources(self, *, force):
        ws = self.workspace
        stamp = (
            id(ws), ws.segmentation.revision, ws.segmentation.active_source,
            ws.input_state.metadata.get("velocity_revision", 0), ws.analysis_revision,
            tuple(ws.resolution), tuple(ws.origin),
            tuple(id(a) for a in (
                ws.flow_raw, ws.mag_raw, ws.pcmra_array, ws.pcmra_render_mask, ws.segmask_raw,
                ws.segmask_binary, ws.segmask_labels, ws.segmentation_analysis_binary,
                ws.segmentation_analysis_labels, ws.branch_labels, ws.geometry_branch_labels,
            )),
        )
        if not force and stamp == getattr(self, "_slice_source_stamp", None):
            return
        self._slice_source_stamp = stamp
        self._overlay_rgba_cache.clear()
        self._gpu_slice_sampler.clear()
        self._plane_region_surface_cache.clear()
        self._slice_keys.clear()
        for group in (
            "image_levels", "image_fallback", "scalar_clim", "scalar_volume", "locked_display",
            "overlay_source", "noise_region", "plane_slices", "plane_basis_images", "plane_overlays",
            "plane_basis_overlays", "plane_analysis_segmentation", "plane_vessel_support",
            "plane_contours", "plane_roi_history", "plane_region", "plane_content",
            "plane_branch_grid", "display_plane_support", "mask_3d",
        ):
            self._cache.pop(group, None)

    def _cached(self, group, key, builder, max_items=24):
        if group in {"plane_slices", "plane_overlays", "plane_contours"}:
            max_items = max(max_items, int(self.workspace.time_count()))
        if group in {"plane_basis_overlays", "plane_overlays", "plane_basis_images", "plane_slices",
                     "basis_grids", "plane_contours"}:
            if group not in self._cache:
                self._cache[group] = ByteLRUCache(32 * 1024 ** 2)
            bucket = self._cache[group]
        else:
            bucket = self._cache.setdefault(group, {})
        if key in bucket:
            return bucket[key]
        value = builder()
        if len(bucket) >= max_items:
            bucket.pop(next(iter(bucket)))
        bucket[key] = value
        return value

    def _resample_basis(self, volume, center, axis_u, axis_v, fov_mm, spacing_mm, order=1, cell_centered=True, source_spacing=None):
        center = np.asarray(center, dtype=float).reshape(3)
        axis_u = np.asarray(axis_u, dtype=float).reshape(3)
        axis_v = np.asarray(axis_v, dtype=float).reshape(3)
        res = self._get_resolution() if source_spacing is None else np.asarray(source_spacing, dtype=float)
        origin = np.asarray(getattr(self.workspace, "origin", np.zeros(3)), dtype=float).reshape(3)
        grid_key = (
            tuple(np.round(center, 5).tolist()),
            tuple(np.round(axis_u, 7).tolist()),
            tuple(np.round(axis_v, 7).tolist()),
            round(float(fov_mm), 3),
            round(float(spacing_mm), 3),
            tuple(np.round(res, 6).tolist()),
            tuple(np.round(origin, 6).tolist()),
            bool(cell_centered),
        )

        def _build_grid():
            count = int(np.clip(np.ceil(float(fov_mm) / max(float(spacing_mm), 1e-3)) + 1, 129, 257))
            axis = np.linspace(-float(fov_mm) / 2.0, float(fov_mm) / 2.0, count)
            gu, gv = np.meshgrid(axis, axis, indexing="ij")
            points = (
                center.reshape(1, 1, 3)
                + gu[..., None] * axis_u.reshape(1, 1, 3)
                + gv[..., None] * axis_v.reshape(1, 1, 3)
            )
            coords = points / (res.reshape(1, 1, 3) + 1e-12)
            if cell_centered:
                coords -= 0.5
            return tuple(coords[..., index].ravel() for index in range(3)), axis

        coords, axis = self._cached("basis_grids", grid_key, _build_grid, max_items=18)
        count = len(axis)
        sampled = self._gpu_slice_sampler.sample(volume, coords, order=int(order))
        if sampled is None:
            sampled = map_coordinates(volume, coords, order=int(order), mode="constant", cval=0.0)
        return sampled.reshape(count, count), axis

    def _plane_orthogonal_geometry(self, plane, frame_index):
        center = np.asarray(plane.center, dtype=float).reshape(3)
        if self._plane_rotation_enabled and self._plane_reference_fov is not None:
            return center, self._plane_reference_fov
        shape = self._get_volume_shape()
        resolution = self._get_resolution()
        if shape is None or resolution.size < 3:
            return center, 40.0
        lower = -0.5 * resolution[:3]
        upper = (np.asarray(shape[:3], dtype=float) - 0.5) * resolution[:3]
        corners = np.asarray(
            [
                [x, y, z]
                for x in (lower[0], upper[0])
                for y in (lower[1], upper[1])
                for z in (lower[2], upper[2])
            ],
            dtype=float,
        )
        normal = np.asarray(plane.normal, dtype=float).reshape(3).copy()
        normal /= np.linalg.norm(normal) + 1e-12
        axis_u, axis_v = self._plane_axes(normal)
        axes = ((axis_u, axis_v), (axis_v, normal), (axis_u, normal))
        relative = corners - center.reshape(1, 3)
        half_fov = max(
            max(float(np.max(np.abs(relative @ axis))) for axis in pair)
            for pair in axes
        )
        return center, max(8.0, 2.0 * half_fov)

    def _selected_plane_contours(self, plane, frame_index, fov_mm, sample_spacing_mm):
        key = (
            int(self._selected_plane_idx), plane.plane_id, plane.geometry_revision, plane.roi_revision,
            self.workspace.segmentation.revision, int(plane.label), tuple(self.workspace.origin),
            int(frame_index),
            round(float(fov_mm), 3),
            round(float(sample_spacing_mm), 3),
            float(self._plane_display_smoothing_sigma),
            int(self._plane_display_smoothing_points),
            id(self.workspace.segmask_binary),
            id(self.workspace.branch_labels),
            id(self.workspace.segmask_labels),
            tuple(np.asarray(plane.center, dtype=float)),
            tuple(np.asarray(plane.normal, dtype=float)),
            int(getattr(plane, "segmentation_label", 0) or 0),
            repr(getattr(plane, "roi_polygon_uv_mm", []) or []),
            repr(getattr(plane, "roi_edit_operations", {}) or {}),
            tuple(tuple(axis) for axis in self._plane_axes(plane.normal)),
        )
        return self._cached(
            "plane_contours",
            key,
            lambda: self._build_selected_plane_contours(plane, frame_index, fov_mm, sample_spacing_mm),
            max_items=48,
        )

    def _build_selected_plane_contours(self, plane, frame_index, fov_mm, sample_spacing_mm):
        from pingu.core.plane_state import requires_manual_contour, has_manual_contour
        if requires_manual_contour(plane) and not has_manual_contour(plane):
            return []
        def replacement(frame):
            operations = (getattr(plane, "roi_edit_operations", {}) or {}).get(str(int(frame)), []) or []
            if operations and operations[-1].get("mode") == "replace":
                candidate = np.asarray(operations[-1].get("polygon", []), dtype=float)
                if candidate.ndim == 2 and candidate.shape[1] == 2 and len(candidate) >= 3:
                    if plane.placement.get("contour_source") == "automatic_lumen" and operations[-1].get("scope") is None:
                        return rounded_display_boundary(candidate, min(.5, self._plane_display_smoothing_sigma * sample_spacing_mm))
                    return candidate
            return None

        manual_polygon = replacement(frame_index)
        if manual_polygon is None:
            region, source = self._effective_plane_region(plane, frame_index, return_source=True)
            if source is not None and int(source) != int(frame_index):
                manual_polygon = replacement(source)
        if manual_polygon is not None:
            manual_polygon = self._contour_basis_points(manual_polygon, plane, to_display=True)
            contours = [(np.vstack((manual_polygon, manual_polygon[0])), "#00f5d4", 1.6, False)]
            legacy = np.asarray(getattr(plane, "roi_polygon_uv_mm", []) or [], dtype=float)
            if legacy.ndim == 2 and legacy.shape[1] == 2 and len(legacy) >= 3:
                legacy = self._contour_basis_points(legacy, plane, to_display=True)
                contours.append((np.vstack((legacy, legacy[0])), "#ffd43b", 1.2, True))
            return contours

        result = self._sample_smooth_region_mask(
            region,
            plane,
            fov_mm,
            sample_spacing_mm=sample_spacing_mm,
        )
        contours = []
        if result is not None:
            smooth, axis_mm = result
            indices = np.arange(len(axis_mm), dtype=float)
            for contour in find_contours(smooth, 0.5):
                if len(contour) < int(self._plane_display_smoothing_points):
                    continue
                points = np.column_stack(
                    (
                        np.interp(contour[:, 0], indices, axis_mm),
                        np.interp(contour[:, 1], indices, axis_mm),
                    )
                )
                contours.append((points, "#00f5d4", 1.6, False))

        if not contours:
            contours.extend(
                (points, "#00f5d4", 1.6, False)
                for points in self._plane_region_boundary_contours(region, plane)
            )

        polygon = np.asarray(getattr(plane, "roi_polygon_uv_mm", []) or [], dtype=float)
        if polygon.ndim == 2 and polygon.shape[1] == 2 and len(polygon) >= 3:
            contours.append((np.vstack((polygon, polygon[0])), "#ffd43b", 1.2, True))
        return contours

    @staticmethod
    def _auto_image_levels(image, fallback):
        values = np.asarray(image, dtype=float)
        finite = values[np.isfinite(values)]
        if finite.size == 0:
            return tuple(float(value) for value in fallback)
        fallback = tuple(float(value) for value in fallback)
        signed = fallback[0] < 0.0 < fallback[1]
        if signed:
            magnitudes = np.abs(finite)
            upper = float(np.percentile(magnitudes, 99.5))
            if not np.isfinite(upper) or upper <= 1e-8:
                upper = max(abs(fallback[0]), abs(fallback[1]), 1e-6)
            return (-upper, upper)
        scale = max(float(np.percentile(np.abs(finite), 99.0)), 1e-8)
        supported = finite[np.abs(finite) > scale * 1e-5]
        if supported.size < 8:
            supported = finite
        low, high = np.percentile(supported, (0.5, 99.5))
        if not np.isfinite(low) or not np.isfinite(high) or high - low <= 1e-8:
            return fallback
        return (float(low), float(high))

    def _cached_image_levels(self, image, fallback):
        fallback = tuple(float(value) for value in fallback)
        key = (self._array_cache_token(image), fallback)
        owner = np.asarray(image)
        while isinstance(owner.base, np.ndarray):
            owner = owner.base
        bucket = self._cache.get("image_levels", {})
        entry = bucket.get(key)
        if entry is not None and entry[0]() is not owner:
            del bucket[key]
        entry = self._cached(
            "image_levels",
            key,
            lambda: (weakref.ref(owner), self._auto_image_levels(image, fallback)),
            max_items=max(24, 4 * int(self.workspace.time_count())),
        )
        levels = entry[1]
        if levels != fallback and (fallback[0] < 0 < fallback[1]) == (levels[0] < 0 < levels[1]):
            self._cached("image_levels", (key[0], levels), lambda: entry,
                         max_items=max(24, 4 * int(self.workspace.time_count())))
        return levels

    def _cached_array_value(self, group, array, builder, extra=(), *, rgba=False):
        owner = np.asarray(array)
        while isinstance(owner.base, np.ndarray):
            owner = owner.base
        key = (group, self._array_cache_token(array), extra)
        bucket = self._overlay_rgba_cache if rgba else self._cache.setdefault(group, {})
        entry = bucket.get(key)
        if entry is not None and entry[0]() is owner:
            return entry[1]
        if entry is not None:
            del bucket[key]
        value = builder()
        if not rgba and len(bucket) >= max(24, 4 * int(self.workspace.time_count())):
            bucket.pop(next(iter(bucket)))
        bucket[key] = (weakref.ref(owner), value)
        return value

    def _scalar_fallback_range(self, volume):
        return self._cached_array_value("image_fallback", volume,
            lambda: (float(np.nanmin(volume)), float(np.nanmax(volume))))

    @staticmethod
    def _array_cache_token(value):
        if value is None:
            return None
        array = np.asarray(value)
        pointer = int(array.__array_interface__["data"][0]) if array.size else 0
        return (pointer, tuple(int(item) for item in array.shape), tuple(int(item) for item in array.strides), array.dtype.str)

    def _plane_orthogonal_slices(self, vol, labels, noise_region, plane, center, fov_mm, spacing_mm):
        normal = np.asarray(plane.normal, dtype=float).copy(); normal /= np.linalg.norm(normal) + 1e-12
        center = np.asarray(center, dtype=float).reshape(3)
        view_bases = self._plane_view_bases(normal)
        view_centers = [center + self._view_slice_offset(name) for name in view_bases]
        key = (
            tuple(tuple(float(x) for x in axis) for pair in view_bases.values() for axis in pair),
            (self.combo_content.currentData(), int(self.workspace.current_t), self._array_cache_token(vol),
             self._content_source.frame_source_key(self.combo_content.currentData(), self._selected_plane_idx)),
            tuple(np.round(center, 5).tolist()),
            tuple(np.round(normal, 7).tolist()),
            round(float(fov_mm), 3),
            round(float(spacing_mm), 3),
            tuple(np.round(self._get_resolution(), 6).tolist()),
            tuple(np.round(np.asarray(getattr(self.workspace, "origin", np.zeros(3)), dtype=float), 6).tolist()),
            self._array_cache_token(noise_region),
            tuple(self._plane_browse_offsets.values()),
        )

        def _build():
            bases = [(a, b, anatomical_plane_title(a, b)) for a, b in view_bases.values()]
            images = []
            for (axis_u, axis_v, title), sample_center in zip(bases, view_centers):
                image_key = (key[1], tuple(sample_center), tuple(axis_u), tuple(axis_v), key[4:8])
                image = self._cached("plane_basis_images", image_key,
                    lambda: self._resample_basis(vol, sample_center, axis_u, axis_v, fov_mm, spacing_mm,
                                                order=1, cell_centered=False)[0], max_items=max(12, 3*self.workspace.time_count()))
                images.append((image, title, axis_u, axis_v))
            return images

        images = self._cached("plane_slices", key, _build, max_items=8)
        def content_token(value):
            if value is None:
                return None
            if self._plane_gesture_active or self._playback_active or self._unified_plane_session() is not None:
                return (self._array_cache_token(value), int(self.workspace.segmentation.revision))
            def digest():
                array = np.ascontiguousarray(value)
                return (array.shape, array.dtype.str,
                        hashlib.blake2b(array.view(np.uint8), digest_size=16).digest())
            return self._cached_array_value("overlay_source", value, digest)
        label_token, noise_token = content_token(labels), content_token(noise_region)
        overlay_key = ((key[0], key[2:8], key[-1]), label_token, noise_token)

        def build_overlays():
            overlays = []
            for (image, title, axis_u, axis_v), sample_center in zip(images, view_centers):
                basis_key = (tuple(axis_u), tuple(axis_v), tuple(sample_center), key[4:8],
                             tuple(self.workspace.resolution), label_token, noise_token)
                def sample_overlay():
                    overlay = noise_overlay = None
                    if labels is not None:
                        sampled, _ = self._resample_basis(
                            labels, sample_center, axis_u, axis_v, fov_mm, spacing_mm,
                            order=0, cell_centered=False, source_spacing=self.workspace.resolution)
                        overlay = np.rint(sampled).astype(np.int16)
                    if noise_region is not None:
                        sampled_noise, _ = self._resample_basis(
                            noise_region, sample_center, axis_u, axis_v, fov_mm, spacing_mm,
                            order=0, cell_centered=False)
                        noise_overlay = sampled_noise >= 0.5
                    return overlay, noise_overlay
                overlays.append(self._cached("plane_basis_overlays", basis_key, sample_overlay, max_items=max(12, 3*self.workspace.time_count())))
            return overlays

        overlays = self._cached("plane_overlays", overlay_key, build_overlays)
        return [(image, overlay, noise, title)
                for (image, title, _, _), (overlay, noise) in zip(images, overlays)]
