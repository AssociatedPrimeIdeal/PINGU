from itertools import product

import h5py
import numpy as np

from .analytic_phantoms import FlowPhantom, analytical_solution, save_analytic_phantom
from .pressure_reference import BULK, HALF_MM, BEND_MM, MU, RHO, solve_steady, wall


KINDS = ('stenosis', 'dilation', 'bend', 'pulsatile', 'straight')
GEOMETRIES = tuple(product((6, 7, 8), (0, 15, 30, 45, 60), (0., .25, .5)))
PHASES = 20
PERIOD = .8
CUTS = np.array([-HALF_MM, 0., HALF_MM])
TIMES = np.arange(PHASES)*PERIOD/PHASES


def _orientation(angle):
    c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    return np.array([[c, 0., -s], [0., 1., 0.], [s, 0., c]])


def _centerline(kind, lengths):
    z, one = np.zeros_like(lengths), np.ones_like(lengths)
    if kind == 'bend':
        theta = lengths/BEND_MM
        c, s = np.cos(theta), np.sin(theta)
        return (np.stack((BEND_MM*(c-1), z, BEND_MM*s), -1),
                np.stack((-s, z, c), -1))
    return np.stack((z, z, lengths), -1), np.stack((z, z, one), -1)


def _coordinates(kind, xyz, radius):
    x, y, z = xyz.T
    if kind == 'bend':
        theta = np.arctan2(z, x+BEND_MM)
        axial = BEND_MM*theta
        x = np.hypot(x+BEND_MM, z) - BEND_MM
        size = radius
    else:
        axial = z
        size = radius*wall(kind, axial)[0] if kind in ('stenosis', 'dilation') else radius
    return x, y, axial, np.hypot(x, y) <= size+1e-12


def _inverse_disk(x, y):
    def axis(t, u):
        s = 2 + t*t-u*u
        return (.5 + .25*(np.sqrt(np.maximum(0, s+2*np.sqrt(2)*t))
                           - np.sqrt(np.maximum(0, s-2*np.sqrt(2)*t))))
    return axis(x, y), axis(y, x)


def _steady_field(ref, x, y, axial):
    if ref.kind == 'bend':
        theta = axial/BEND_MM
        a, b = _inverse_disk(x/ref.radius, y/ref.radius)
        components, pressure = ref.evaluate(a, b)
        vr, vy, vt = components.T
        s, c = np.sin(theta), np.cos(theta)
        v = np.stack((vr*c-vt*s, vy, vr*s+vt*c), -1)
        pressure -= ref.angular_drive*ref.pressure_unit*axial/ref.radius
    else:
        r = np.hypot(x, y)
        a = r/(wall(ref.kind, axial)[0]*ref.radius)
        b = (axial/HALF_MM + 2)/6
        components, pressure = ref.evaluate(a, b)
        vr, vz = components.T
        scale = np.divide(vr, r, out=np.zeros_like(r), where=r>1e-10)
        v = np.stack((x*scale, y*scale, vz), -1)
    return v, pressure


def _profile(kind, radius):
    return FlowPhantom(kind='womersley' if kind == 'pulsatile' else 'ellipse',
                       a_mm=radius, b_mm=radius, period_s=PERIOD, phases=PHASES,
                       umax_m_s=2*BULK, drive_pa_m=8*MU*BULK/(radius*.001)**2,
                       harmonic_pa_m=1200., rho_kg_m3=RHO, mu_pa_s=MU)


def create_pressure_phantom(kind, case=30, sampling='noise', spacing_mm=2.5, mesh=12):
    if kind not in KINDS or not 0 <= case < len(GEOMETRIES):
        raise ValueError('Unknown pressure phantom or geometry')
    if sampling not in ('center', 'average', 'noise') or not .5 <= spacing_mm <= 3.:
        raise ValueError('Check pressure sampling and spacing')
    d, angle, shift = GEOMETRIES[case]
    radius = d/2
    rotation = _orientation(angle)
    h = float(spacing_mm)
    half = np.ceil(np.array([30., 17.5, 30.])/h).astype(int)
    shape = tuple(2*half+1)
    origin = -(half+[shift, shift, 0])*h
    world = np.indices(shape).reshape(3, -1).T*h+origin
    x, y, axial, radial = _coordinates(kind, world @ rotation.T, radius)
    selected = radial & (abs(axial) <= 2*HALF_MM+1e-12)
    xyz = world[selected]
    pulse = kind == 'pulsatile'
    numerical = kind in ('stenosis', 'dilation', 'bend')
    spec = _profile(kind, radius)
    if numerical:
        ref = solve_steady(kind, d, mesh)
        means, rates = ref.cuts()
        means = np.repeat(means[:, None], PHASES, axis=1)
        rates = np.repeat(rates[:, None], PHASES, axis=1)
        _, point_pressures = _steady_field(ref, x[selected], y[selected], axial[selected])
        point_pressures = point_pressures[:, None]
    else:
        _, drive, q, _ = analytical_solution(spec, 0., 0., TIMES)
        means = -.001*CUTS[:, None]*drive
        rates = np.tile(q, (3, 1))
        point_pressures = -.001*axial[selected, None]*drive

    sub = 1 if sampling == 'center' else 5
    offsets = np.array(list(product(((np.arange(sub)+.5)/sub-.5)*h, repeat=3)))
    velocity = np.zeros((len(world), PHASES, 3), np.float32)
    samples = np.zeros((len(xyz), PHASES if pulse else 1, 3))
    for start in range(0, len(xyz), 512):
        chunk = xyz[start:start+512]
        pos = ((chunk[:, None]+offsets).reshape(-1, 3)) @ rotation.T
        xx, yy, ss, inside = _coordinates(kind, pos, radius)
        if numerical:
            v = np.zeros((len(pos), 3))
            v[inside], _ = _steady_field(ref, xx[inside], yy[inside], ss[inside])
            samples[start:start+len(chunk), 0] = v.reshape(len(chunk), -1, 3).mean(1)
        else:
            speed, _, _, _ = analytical_solution(spec, xx[inside], yy[inside], TIMES if pulse else TIMES[:1])
            zspeed = np.zeros((len(pos), speed.shape[1]))
            zspeed[inside] = speed
            samples[start:start+len(chunk), :, 2] = zspeed.reshape(len(chunk), len(offsets), -1).mean(1)
    seed = 62035+case
    v = 100*(samples @ rotation)
    if sampling == 'noise':
        v = v + np.random.default_rng(seed).normal(size=velocity.shape)[selected]
    velocity[selected] = v
    pressure = np.full((len(world), PHASES), np.nan, dtype=np.float32)
    pressure[selected] = point_pressures
    mask = selected.reshape(shape)
    lumen = np.broadcast_to(mask[..., None], shape+(PHASES,))
    cuts, normals = _centerline(kind, CUTS)
    axis, _ = _centerline(kind, np.linspace(-25., 25., 101))
    truth = dict(pressure_pa=pressure.reshape(lumen.shape), times_s=TIMES,
                 plane_centers_world_mm=cuts @ rotation, plane_normals=normals @ rotation,
                 centerline_world_mm=axis @ rotation, plane_mean_pressure_pa=means,
                 plane_flowrate_ml_s=rates, plane_pressure_difference_pa=means[0]-means[2],
                 plane_pairs=np.array([[0, 2], [0, 1], [1, 2]]),
                 pair_pressure_pa=np.array([means[0]-means[2], means[0]-means[1], means[1]-means[2]]))
    params = dict(name=kind, case=case, diameter_mm=d, angle_deg=angle, shift_vox=shift,
                  sampling=sampling, subgrid=sub, noise_sd_cm_s=int(sampling=='noise'), seed=seed,
                  spacing_mm=h, period_s=PERIOD, mu_pa_s=MU, rho_kg_m3=RHO, mean_bulk_m_s=BULK,
                  reference='cross_section_area_mean_A_minus_B',
                  truth_type='independent_Q2_Q1_steady_NS' if numerical else 'analytic_'+kind,
                  mesh=mesh if numerical else None,
                  diameter_ratio=1+({'stenosis': -.25, 'dilation': .5}.get(kind, 0.)),
                  bend_radius_mm=BEND_MM if kind=='bend' else None,
                  harmonic_pa_m=spec.harmonic_pa_m if pulse else 0.)
    return dict(flow=velocity.reshape(lumen.shape+(3,)), mag=np.where(lumen, 1000., 100.).astype(np.float32),
                segmentation=lumen.astype(np.int16), resolution=np.full(3, h), origin=origin,
                rr=1000*PERIOD, venc=150., truth=truth, parameters=params, phase_corrected=True)


def save_pressure_phantom(path, data):
    path = save_analytic_phantom(path, data)
    with h5py.File(path, 'r+') as f:
        f.attrs['reference_kind'] = data['parameters']['truth_type']
        if f.attrs['reference_kind'].startswith('independent'):
            f.attrs['cfd_parameters_json'] = f.attrs.pop('analytic_parameters_json')
    return path
