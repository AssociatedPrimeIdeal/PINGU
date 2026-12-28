import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
if __name__ in ('__main__', '__mp_main__'):
    for variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'VTK_SMP_MAX_THREADS'):
        os.environ[variable] = '1'

from tests.support.pressure_phantoms import (
    KINDS, GEOMETRIES, create_pressure_phantom, save_pressure_phantom,
)


def _generate(batch):
    folder, kind, indices, samplings, spacing, mesh = batch
    paths = []
    for i, sampling in product(indices, samplings):
        data = create_pressure_phantom(kind, i, sampling, spacing, mesh)
        path = folder / f'{kind}_{i:02d}_{sampling}.h5'
        save_pressure_phantom(path, data)
        paths.append(dict(file=path.name, **data['parameters']))
    return paths


def generate(folder, kinds, indices, samplings, spacing, mesh, workers):
    folder.mkdir(exist_ok=True, parents=True)
    if (folder/'manifest.json').exists() or any(folder.glob('*.h5')):
        raise FileExistsError(f'Choose a fresh phantom directory: {folder}')
    batches = []
    for kind, d in product(kinds, (6, 7, 8)):
        cases = [i for i in indices if GEOMETRIES[i][0] == d]
        if cases:
            batches.append((folder, kind, cases, samplings, spacing, mesh))
    records = []
    with ProcessPoolExecutor(workers) as pool:
        for rows in pool.map(_generate, batches):
            records.extend(rows)
            print(f'Generated {len(records)} inputs', flush=True)
    payload = dict(schema='pingu.pressure_pairs.v1', cases=records)
    (folder/'manifest.json').write_text(json.dumps(payload, indent=2), encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description="Generate native pressure-pair phantoms and optionally run every PINGU estimator.")
    parser.add_argument('--output', type=Path, default=ROOT/'data'/'pressure_phantoms')
    parser.add_argument('--kinds', choices=KINDS, nargs='+', default=KINDS)
    parser.add_argument('--cases', type=int, nargs='+', choices=range(len(GEOMETRIES)),
                        default=range(len(GEOMETRIES)), help='Geometry indices, e.g. 30 for aligned 8 mm')
    parser.add_argument('--sampling', choices=('noise', 'average', 'center'), nargs='+', default=['noise'])
    parser.add_argument('--spacing', type=float, default=2.5)
    parser.add_argument('--mesh', type=int, default=12)
    parser.add_argument('--workers', type=int, default=1)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--measure', action='store_true', help='Measure after generation')
    action.add_argument('--measure-only', action='store_true', help='Use inputs from the existing manifest')
    args = parser.parse_args()
    if args.workers < 1 or args.mesh < 3 or not .5 <= args.spacing <= 3:
        parser.error('Require positive workers, mesh >= 3 and 0.5 to 3 mm spacing')
    if not args.measure_only:
        generate(args.output, tuple(dict.fromkeys(args.kinds)), tuple(dict.fromkeys(args.cases)),
                 tuple(dict.fromkeys(args.sampling)), args.spacing, args.mesh, args.workers)
    if args.measure or args.measure_only:
        from tests.support.pressure_benchmark import run_matrix
        run_matrix(args.output, args.workers)


if __name__ == '__main__':
    main()
