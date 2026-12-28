import csv
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import h5py
import numpy as np

from pingu.algorithms.metrics.plane_derived import augment_plane_metrics_with_derived
from pingu.algorithms.metrics.pressure import compute_pressure_gradient_metrics
from pingu.algorithms.metrics.pressure_comparison import (
    compute_plane_pressure_difference, compute_velocity_pressure_difference,
)
from pingu.core.models import PlaneData


GRADIENTS = {
    'masked_fd': dict(method='masked_fd'),
    'adaptive': dict(method='adaptive'),
    'wls_linear': dict(method='local_wls', wls_degree=1, wls_radius=1),
    'wls_quad1': dict(method='local_wls', wls_degree=2, wls_radius=1),
    'wls_quad2': dict(method='local_wls', wls_degree=2, wls_radius=2),
    'gauss': dict(method='gauss'),
}
SOLVERS = ('ppe', 'ste', 'wls')
CONFIGS = list(product((*SOLVERS, 'virtual_work', 'vwerp'), GRADIENTS)) + [
    ('advective', 'none'), ('bernoulli', 'none')]


def read_case(path):
    with h5py.File(path) as source:
        key = 'cfd_parameters_json' if 'cfd_parameters_json' in source.attrs else 'analytic_parameters_json'
        params = json.loads(source.attrs[key])
        origin, spacing = source['origin'][()], source['resolution'][()]
        data = dict(flow=source['flow'][()], mask=source['segmask'][()] > 0,
                    origin=origin, spacing=spacing, field_spacing=spacing,
                    branches=None, labels3=None, labels4=None)
        rr = float(source['rr'][()])
        truth = source['truth']
        planes = [PlaneData(center=c-origin, normal=n) for c, n in zip(
            truth['plane_centers_world_mm'][()], truth['plane_normals'][()])]
        refs = truth['pair_pressure_pa'][()]
        pairs = [('segment', 0, 2, refs[0])]
        if params['name'] in ('stenosis', 'dilation'):
            pairs += [('local', 0, 1, refs[1]), ('downstream', 1, 2, refs[2])]
    return params, data, rr, planes, pairs


def _field(planes, data, rr, method, settings, rho, viscosity):
    mask, h, origin = data['mask'], data['spacing'], data['origin']
    result = compute_pressure_gradient_metrics(
        mask, data['flow'], h, rr, rho=rho, viscosity=viscosity,
        pressure_method=method, spatial_gradient=settings, origin=origin)
    p, valid = result['relative_pressure_array'], result['pressure_gradient_support_mask'].astype(bool)
    metrics, _ = augment_plane_metrics_with_derived(
        [{} for _ in planes], planes, mask, h, origin, relative_pressure_array=p,
        pressure_gradient_support_mask=valid, field_spacing=h)
    return p, valid, metrics


def _stats(result, reference):
    values = np.asarray(result['pressure_difference_Pa_t'], float)
    valid = np.isfinite(values)
    if not np.array_equal(valid, result['valid_t']) or len(values) != len(reference):
        raise ValueError('Inconsistent pair validity')
    err = values[valid] - reference[valid]
    stats = [values[valid].mean(), err.mean(), np.abs(err).mean(),
             np.sqrt(np.mean(err**2)), np.max(np.abs(err))] if valid.any() else ['']*5
    reasons = ' | '.join(sorted(set(result['reason_t'])-{''}))
    return [int(valid.sum()), len(reference), *stats, reasons,
            *[v if ok else '' for v, ok in zip(values, valid)]]


def measure_case(path, configurations=None):
    params, data, rr, planes, pairs = read_case(path)
    mask, h, origin = data['mask'], data['spacing'], data['origin']
    rho, viscosity = params['rho_kg_m3'], params['mu_pa_s']*1000
    digest = sha256(Path(path).read_bytes()).hexdigest()
    ident = [Path(path).name, digest, *[params[k] for k in
             ('name','case','diameter_mm','angle_deg','shift_vox','spacing_mm','sampling')]]
    rows = []
    for method, gradient in (CONFIGS if configurations is None else configurations):
        settings = GRADIENTS.get(gradient)
        data['spatial_gradient'] = settings
        failure = ''
        if method in SOLVERS:
            try:
                field, support, metrics = _field(planes, data, rr, method, settings, rho, viscosity)
            except (RuntimeError, np.linalg.LinAlgError) as exc:
                failure = f'Solver failed: {exc}'
        for label, i, j, ref in pairs:
            selected = [planes[i], planes[j]]
            if failure:
                result = dict(pressure_difference_Pa_t=[None]*len(ref),
                              valid_t=[False]*len(ref), reason_t=[failure]*len(ref))
            elif method in SOLVERS:
                result = compute_plane_pressure_difference(
                    selected, [metrics[i], metrics[j]], mask, h, origin, field, support, field_spacing=h)
            else:
                result = compute_velocity_pressure_difference(selected, data, method, rho, viscosity, rr)
            rows.append([*ident, label, method, gradient, ref.mean(), *_stats(result, ref), *ref])
    return rows


def run_matrix(folder, workers=1):
    folder = Path(folder)
    manifest = json.loads((folder/'manifest.json').read_text(encoding='utf8'))
    if manifest['schema'] != 'pingu.pressure_pairs.v1':
        raise ValueError('Expected a pressure-pair manifest')
    paths = [folder / case['file'] for case in manifest['cases']]
    if not paths or len(set(paths)) != len(paths) or any(
            p.resolve().parent != folder.resolve() for p in paths):
        raise ValueError('Check input names and duplicates in manifest')
    with (folder/'case_errors.csv').open('x', encoding='utf8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow('file sha256 phantom case diameter_mm angle_deg shift_vox spacing_mm sampling pair method gradient reference_mean_Pa valid phases estimate_mean_Pa bias_Pa mae_Pa rmse_Pa max_abs_error_Pa reason'.split()
                        + [f'{key}_{i+1}_Pa' for key in ('estimate', 'reference') for i in range(20)])
        with ProcessPoolExecutor(workers) as pool:
            for i, rows in enumerate(pool.map(measure_case, paths), start=1):
                writer.writerows(rows)
                f.flush()
                if i%10 == 0 or i == len(paths):
                    print(f'Measured {i}/{len(paths)} inputs', flush=True)
    from tests.support.pressure_summary import summarize
    summarize(folder)
