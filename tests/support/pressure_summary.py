import csv
from collections import defaultdict
from pathlib import Path

import numpy as np


def summarize(folder):
    folder = Path(folder)
    groups = defaultdict(lambda: defaultdict(dict))
    with (folder/'case_errors.csv').open(encoding='utf8') as f:
        for row in csv.DictReader(f):
            key = (row['phantom'], row['sampling'], row['pair'])
            config = (row['method'], row['gradient'])
            case = int(row['case'])
            if case in groups[key][config]:
                raise ValueError('Repeated case and method')
            groups[key][config][case] = row

    with (folder/'summary.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.writer(f)
        writer.writerow('phantom sampling pair method gradient cohort eligible complete valid_frames reference_mean_Pa estimate_mean_Pa bias_Pa mae_Pa rmse_Pa median_case_mae_Pa p95_case_mae_Pa'.split())
        for key, methods in sorted(groups.items()):
            ids = set(next(iter(methods.values())))
            complete = {cfg: {i for i, r in rows.items() if r['valid'] == r['phases']}
                        for cfg, rows in methods.items()}
            for i in ids:
                if len({rows[i]['sha256'] for rows in methods.values()}) != 1:
                    raise ValueError('Input hashes differ for paired measurements')
            primary = [v for (m, g), v in complete.items() if g in ('adaptive', 'none')]
            cohorts = {'all': ids, 'matched_adaptive7': set.intersection(*primary),
                       'matched_all32': set.intersection(*complete.values())}
            for d in (6, 7, 8):
                cohorts[f'{d}mm'] = {i for i, r in next(iter(methods.values())).items()
                                     if float(r['diameter_mm']) == d}
            for cfg, rows in methods.items():
                if set(rows) != ids:
                    raise ValueError('Missing method attempts')
                for name, subset in cohorts.items():
                    valid = sorted(complete[cfg] & subset)
                    count = sum(int(rows[i]['valid']) for i in subset)
                    stats = ['']*7
                    if valid:
                        def column(field):
                            return np.array([float(rows[i][field]) for i in valid])
                        mae = column('mae_Pa')
                        stats = [column('reference_mean_Pa').mean(), column('estimate_mean_Pa').mean(),
                                 column('bias_Pa').mean(), mae.mean(), np.sqrt((column('rmse_Pa')**2).mean()),
                                 np.median(mae), np.percentile(mae, 95)]
                    writer.writerow([*key, *cfg, name, len(subset), len(valid), count, *stats])
