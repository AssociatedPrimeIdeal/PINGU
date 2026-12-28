from itertools import product
import numpy as np


def trilinear_reference(field, points, spacing, origin, *, return_valid=False):
    field = np.asarray(field)
    xyz = (np.asarray(points, dtype=float)-np.asarray(origin))/np.asarray(spacing)
    shape = np.asarray(field.shape[:3])
    valid = np.all((xyz >= 0.) & (xyz <= shape-1), axis=1)
    xyz = np.clip(xyz, 0., shape-1)
    low = np.floor(xyz).astype(int)
    fraction = xyz-low
    result = np.zeros((len(xyz),)+field.shape[3:], dtype=float)
    tail = (1,)*(field.ndim-3)
    for corner in product((0, 1), repeat=3):
        offset = np.asarray(corner)
        index = np.minimum(low+offset, shape-1)
        weight = np.prod(np.where(offset, fraction, 1.-fraction), axis=1)
        result += weight.reshape((-1,)+tail)*field[tuple(index.T)]
    return (result, valid) if return_valid else result


def canonical_binary_reference(mask, spacing, target=1.):
    mask = np.asarray(mask, dtype=bool)
    spacing = np.asarray(spacing, dtype=float)
    steps = (np.asarray(mask.shape)-1)*spacing/target
    tolerance = 8*np.finfo(np.float32).eps*np.maximum(1.,abs(steps))
    steps = np.where(abs(steps-np.rint(steps)) <= tolerance, np.rint(steps), steps)
    shape = tuple((np.ceil(steps).astype(int)+1).tolist())
    points = np.moveaxis(np.indices(shape,dtype=float),0,-1).reshape(-1,3)*target
    foreground,valid = trilinear_reference(mask.astype(np.float32),points,spacing,(0,0,0),return_valid=True)
    background = trilinear_reference((~mask).astype(np.float32),points,spacing,(0,0,0))
    return (valid & (foreground.astype(np.float32)>background.astype(np.float32))).reshape(shape)


def _polygon_distance(points, query):
    a,b = points,np.roll(points,-1,axis=0)
    edge = b-a
    cross = edge[:,0]*(query[1]-a[:,1])-edge[:,1]*(query[0]-a[:,0])
    if np.all(cross >= -1e-9) or np.all(cross <= 1e-9):
        return 0.
    alpha = np.clip(np.sum((query-a)*edge,axis=1)/np.maximum(np.sum(edge*edge,axis=1),1e-30),0.,1.)
    return float(np.min(np.linalg.norm(a+alpha[:,None]*edge-query,axis=1)))


def voxel_plane_cut(mask, spacing, origin, center_world, normal, *, select_connected=True):
    mask = np.asarray(mask,dtype=bool)
    spacing,origin,center = map(lambda x:np.asarray(x,dtype=float), (spacing,origin,center_world))
    normal = np.array(normal,dtype=float,copy=True)
    normal /= np.linalg.norm(normal)
    indices = np.argwhere(mask)
    centers = origin+indices*spacing
    distance = (centers-center)@normal
    reach = float(np.sum(abs(normal)*spacing)/2)
    keep = abs(distance) <= reach+1e-9
    indices,centers = indices[keep],centers[keep]
    corners = np.array(list(product((-.5,.5),repeat=3)))*spacing
    edges = [(i,j) for i in range(8) for j in range(i+1,8)
             if np.count_nonzero(corners[i]!=corners[j]) == 1]
    axis_u = np.cross(normal,np.eye(3)[np.argmin(abs(normal))]);axis_u /= np.linalg.norm(axis_u)
    axis_v = np.cross(normal,axis_u)
    polygons,areas,cut_indices = [],[],[]
    for index,cell_center in zip(indices,centers):
        vertices = cell_center+corners
        signed = (vertices-center)@normal
        if np.max(signed) <= 1e-10 and np.min(signed) < -1e-10:
            continue
        points = [vertices[k] for k in range(8) if abs(signed[k]) <= 1e-10]
        for left,right in edges:
            if signed[left]*signed[right] < -1e-20:
                fraction = signed[left]/(signed[left]-signed[right])
                points.append(vertices[left]+fraction*(vertices[right]-vertices[left]))
        if len(points)<3:
            continue
        points = np.unique(np.round(points,11),axis=0)
        local = points-center
        uv = np.column_stack((local@axis_u,local@axis_v))
        middle = uv.mean(axis=0)
        order = np.argsort(np.arctan2(uv[:,1]-middle[1],uv[:,0]-middle[0]))
        points,uv = points[order],uv[order]
        area = abs(np.sum(uv[:,0]*np.roll(uv[:,1],-1)-uv[:,1]*np.roll(uv[:,0],-1)))/2
        if area <= 1e-12:
            continue
        polygons.append((points,uv));areas.append(area);cut_indices.append(index)
    if not areas:
        return dict(indices=np.empty((0,3),int),areas=np.empty(0),polygons=[])
    if select_connected:
        parent = list(range(len(areas)))
        def find(i):
            while parent[i]!=i:
                parent[i] = parent[parent[i]];i = parent[i]
            return i
        owners = {}
        for i,(points,_uv) in enumerate(polygons):
            for point in points:
                key = tuple(np.round(point,8))
                if key in owners:
                    parent[find(i)] = find(owners[key])
                else:
                    owners[key] = i
        nearest = min(range(len(areas)),key=lambda i:(_polygon_distance(polygons[i][1],np.zeros(2)),i))
        component = find(nearest)
        chosen = [i for i in range(len(areas)) if find(i)==component]
    else:
        chosen = range(len(areas))
    return dict(indices=np.array([cut_indices[i] for i in chosen],int),
                areas=np.array([areas[i] for i in chosen]),polygons=[polygons[i][0] for i in chosen])


def native_plane_reference(mask, flow, spacing, origin, center_world, normal):
    cut = voxel_plane_cut(mask,spacing,origin,center_world,normal)
    direction = np.asarray(normal,dtype=float)/np.linalg.norm(normal)
    indices,area = cut['indices'],cut['areas']
    velocity = np.asarray(flow)[tuple(indices.T)].astype(float)
    projected = velocity@direction
    flux = np.sum(projected*area[:,None],axis=0)/100.
    return dict(area_mm2=float(area.sum()),flowrate_ml_s=flux,cell_count=len(area))


def pressure_gradient_reference(flow, spacing, rr_ms, rho=1060., viscosity_mpa_s=4.):
    velocity = np.asarray(flow,dtype=float)/100.
    dt = float(rr_ms)/1000/velocity.shape[3]
    temporal = (np.roll(velocity,-1,axis=3)-np.roll(velocity,1,axis=3))/(2*dt)
    advective,laplacian = np.zeros_like(velocity),np.zeros_like(velocity)
    for axis,step_mm in enumerate(spacing):
        h = float(step_mm)/1000.
        plus,minus = np.roll(velocity,-1,axis=axis),np.roll(velocity,1,axis=axis)
        advective += velocity[...,axis,None]*(plus-minus)/(2*h)
        laplacian += (plus-2*velocity+minus)/(h*h)
    return -float(rho)*(temporal+advective)+(float(viscosity_mpa_s)/1000.)*laplacian


def wss_operator_reference(flow, spacing, origin, wall_points, inward_normals, distance_mm,
                           viscosity_mpa_s=4., *, derivative="quadratic"):
    points,normals = np.asarray(wall_points,dtype=float),np.asarray(inward_normals,dtype=float)
    normals = normals/np.linalg.norm(normals,axis=1,keepdims=True)
    steps = np.broadcast_to(np.asarray(distance_mm, dtype=float), (len(points),))
    first,valid1 = trilinear_reference(flow,points+steps[:, None]*normals,spacing,origin,return_valid=True)
    second,valid2 = trilinear_reference(flow,points+2*steps[:, None]*normals,spacing,origin,return_valid=True)
    first,second = first/100.,second/100.
    tangent1 = first-np.sum(first*normals[:,None,:],axis=-1)[...,None]*normals[:,None,:]
    tangent2 = second-np.sum(second*normals[:,None,:],axis=-1)[...,None]*normals[:,None,:]
    valid = valid1 & valid2
    if derivative == "quadratic":
        slope = (4*tangent1-tangent2)/2
    elif derivative == "quadratic_ls":
        third, valid3 = trilinear_reference(
            flow, points+3*steps[:, None]*normals, spacing, origin, return_valid=True)
        third = third/100.
        tangent3 = third-np.sum(third*normals[:, None, :], axis=-1)[..., None]*normals[:, None, :]
        slope = (31*tangent1 + 26*tangent2 - 15*tangent3)/38
        valid &= valid3
    else:
        raise ValueError(f"Unsupported WSS reference derivative: {derivative}")
    result = viscosity_mpa_s*slope/steps[:, None, None]
    result[~valid] = np.nan
    return result


def add_discrete_references(data):
    params,truth = data['parameters'],data['truth']
    reference = native_plane_reference(data['segmentation'][...,0]>0,data['flow'],data['resolution'],
        data['origin'],params['center_world_mm'],params['direction_unit'])
    truth.update(discrete_native_plane_area_mm2=np.array(reference['area_mm2']),
                 discrete_native_plane_flowrate_ml_s=reference['flowrate_ml_s'],
                 discrete_native_plane_cell_count=np.array(reference['cell_count']),
                 discrete_canonical_mask=canonical_binary_reference(data['segmentation'][...,0]>0,data['resolution']))
    if np.allclose(data['resolution'],1.):
        truth['discrete_pressure_gradient_pa_m'] = pressure_gradient_reference(
            data['flow'],data['resolution'],data['rr'],params['rho_kg_m3'],params['mu_pa_s']*1000.)
    params.update(primary_reference='resolution_matched_discrete_input',
        native_plane_reference='occupied_native_voxel_box_cut_areas_times_native_velocity_samples',
        continuous_analytic_reference='secondary_physical_sampling_and_model_deviation_only')
    return data


def nrms(measured, reference):
    measured, reference = np.asarray(measured, float), np.asarray(reference, float)
    if not reference.size:
        return None
    return float(np.sqrt(np.mean((measured - reference)**2)) / max(1e-12, np.sqrt(np.mean(reference**2))))


def plane_errors(measured, native, truth):
    q_ref = truth["discrete_native_plane_flowrate_ml_s"]
    area_ref = float(truth["discrete_native_plane_area_mm2"])
    area = float(truth["cross_section_area_mm2"])
    q = measured["flowrate_signed_mL_s"]
    mean_area = float(np.mean(measured["area_mm2"]))
    return dict(
        flow_nrms=nrms(q, q_ref), area_relative_error=abs(mean_area-area_ref)/area_ref,
        native_flow_nrms=nrms(native["flowrate_signed_mL_s"], q_ref),
        native_area_relative_error=abs(float(np.mean(native["area_mm2"]))-area_ref)/area_ref,
        native_reference_area_mm2=area_ref, native_reference_flowrate_ml_s=q_ref.tolist(),
        pipeline_area_mm2=mean_area, pipeline_flowrate_ml_s=list(q),
        physical_flow_nrms=nrms(q, truth["flowrate_ml_s"]), physical_area_relative_error=abs(mean_area-area)/area,
        input_physical_sampling_flow_nrms=nrms(q_ref, truth["flowrate_ml_s"]),
        input_physical_sampling_area_relative_error=abs(area_ref-area)/area)


def pressure_errors(ws, truth):
    from scipy.ndimage import binary_erosion

    expected = truth["discrete_pressure_gradient_pa_m"]
    interior = binary_erosion(ws.segmask_raw[..., 0] > 0, iterations=2) & truth["pressure_valid_mask"]
    valid = interior[..., None] & np.asarray(ws.derived.pressure_gradient_support_mask, bool)
    valid &= np.isfinite(expected).all(axis=-1)
    pg = ws.derived.pressure_gradient_array[valid]
    physical = np.broadcast_to(truth["pressure_gradient_pa_m"], expected.shape)
    pairs = []
    for t in range(ws.time_count()):
        keep = valid[..., t]
        if keep.sum() > 1:
            pair = np.stack([p[..., t][keep] for p in (ws.derived.relative_pressure_array, truth["pressure_pa"])])
            pairs.append(pair - pair.mean(axis=1, keepdims=True))
    return dict(pg_valid_samples=int(valid.sum()), pg_vector_nrms=nrms(pg, expected[valid]),
                physical_pg_vector_nrms=nrms(pg, physical[valid]), pressure_nrms=None,
                physical_pressure_nrms=nrms(*np.hstack(pairs)) if pairs else None)


def wall_errors(ws, truth, params):
    from tests.support.analytic_phantoms import FlowPhantom, analytical_solution, basis

    spec = FlowPhantom(**{k: params[k] for k in FlowPhantom.__dataclass_fields__})
    direction, u, v = basis(spec)
    shear = analytical_solution(spec, np.zeros(1), np.zeros(1), truth["times_s"])[3]
    samples = []
    total, valid = np.zeros(2, int), np.zeros(2, int)
    for t, surface in enumerate(ws.derived.wss_surfaces):
        if surface is None or not surface.n_points:
            continue
        points, vectors = np.asarray(surface.points), np.asarray(surface["wss_vectors"])
        relative = points - params["center_world_mm"]
        side = np.abs(relative @ direction) < spec.length_mm/2 - params["cap_exclusion_mm"]
        x, y = relative @ u, relative @ v
        inner = (spec.kind == "annulus") & (np.hypot(x, y) < (spec.a_mm + spec.inner_mm)/2)
        if spec.kind == "ellipse":
            theta = np.arctan2(y/spec.b_mm, x/spec.a_mm)
            tau = 2*spec.mu_pa_s*spec.umax_m_s*1000*np.hypot(np.cos(theta)/spec.a_mm, np.sin(theta)/spec.b_mm)
        else:
            tau = np.where(inner, shear[1, t], shear[0, t])
        h = np.asarray(surface["wss_sample_distance_mm"])
        reference = wss_operator_reference(
            ws.flow_raw[..., t:t+1, :], ws.resolution, ws.origin, points, surface["Normals"],
            np.where(np.isfinite(h), h, min(ws.resolution)), spec.mu_pa_s*1000.,
            derivative=ws.derived_params.wss_steps["derivative"])[:, 0]
        good = side & np.isfinite(vectors).all(axis=1) & np.isfinite(reference).all(axis=1)
        total += np.bincount(inner[side].astype(int), minlength=2)
        valid += np.bincount(inner[good].astype(int), minlength=2)
        samples.append(np.stack((vectors[good], reference[good], tau[good, None]*direction)))

    measured, numerical, physical = np.hstack(samples) if samples else np.empty((3, 0, 3))
    speed = np.linalg.norm(measured, axis=1)
    return dict(wss_vector_nrms=nrms(measured, numerical), physical_wss_vector_nrms=nrms(measured, physical),
                wss_magnitude_nrms=nrms(speed, np.linalg.norm(numerical, axis=1)),
                physical_wss_magnitude_nrms=nrms(speed, np.linalg.norm(physical, axis=1)),
                wall_samples=int(total.sum()), wss_valid_fraction=float(valid.sum()/max(1, total.sum())),
                wss_outer_fraction=float(valid[0]/max(1, total[0])),
                wss_inner_fraction=float(valid[1]/max(1, total[1])) if spec.kind == "annulus" else None)


def geometry_errors(ws, truth, params):
    from scipy.spatial import cKDTree
    if not params['truth_type'].startswith('analytic') or not params.get('centerline_applicable', True):
        return dict(centerline_truth_applicable=False)
    center = np.asarray(params['center_world_mm']); direction = np.asarray(params['direction_unit'])
    def radial_error(points):
        points = np.asarray(points, dtype=float).reshape(-1,3)+ws.origin
        relative = points-center; axial = relative@direction
        keep = np.abs(axial) <= params['length_mm']/2-8.
        radius = np.linalg.norm(relative-axial[:,None]*direction, axis=1)
        return float(np.percentile(radius[keep],95)) if np.any(keep) else None
    paths = ws.centerline_paths_smooth or ws.centerline_paths
    path_points = np.vstack(paths) if paths else np.empty((0,3))
    truth_points = truth['centerline_mm']
    distances = cKDTree(path_points+ws.origin).query(truth_points)[0] if len(path_points) else np.full(len(truth_points),np.inf)
    return dict(centerline_truth_applicable=True, skeleton_p95_axis_distance_mm=radial_error(ws.skeleton_points),
                centerline_p95_axis_distance_mm=radial_error(path_points),
                centerline_coverage_within_2mm=float(np.mean(distances<=2.)))
