from __future__ import annotations

import csv
import io
import os
import re
import shutil
import subprocess


def detected_cuda_devices(environ=None):
    environment = os.environ if environ is None else environ
    executable = shutil.which('nvidia-smi')
    if not executable:
        return []
    options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
    try:
        result = subprocess.run(
            [executable, '--query-gpu=index,uuid,name,memory.total,memory.free',
             '--format=csv,noheader,nounits'],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=2,
            **options)
        if result.returncode:
            return []
        physical = []
        for row in csv.reader(io.StringIO(result.stdout)):
            if len(row) != 5:
                continue
            index, uuid, name, total, free = [x.strip() for x in row]
            physical.append(dict(physical_index=int(index), uuid=uuid, name=name,
                                 total_bytes=int(float(total) * 1024 ** 2),
                                 free_bytes=int(float(free) * 1024 ** 2)))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []
    visible = environment.get('CUDA_VISIBLE_DEVICES')
    if visible is not None:
        selected = []
        for token in visible.split(','):
            token = token.strip()
            if not token or token == '-1':
                break
            match = [x for x in physical if str(x['physical_index']) == token
                     or x['uuid'].startswith(token)]
            if len(match) != 1:
                break
            if match[0] not in selected:
                selected.append(match[0])
        physical = selected
    return [dict(card, index=index, device=f'cuda:{index}')
            for index, card in enumerate(physical)]


def parse_device_spec(value):
    token = str(value or 'auto').strip().lower()
    if token == 'cuda_if_available':
        token = 'auto'
    if token in {'auto', 'cpu'}:
        return token
    if token == 'cuda':
        token = 'cuda:0'
    if not re.fullmatch(r'cuda:\d+(?:\s*,\s*\d+)*', token):
        raise ValueError('Device must be auto, cpu, cuda:0, or a GPU list such as cuda:0,2')
    indices = [int(x.strip()) for x in token[5:].split(',')]
    if len(set(indices)) != len(indices):
        raise ValueError('Each GPU may be selected only once')
    return 'cuda:' + ','.join(str(x) for x in indices)
