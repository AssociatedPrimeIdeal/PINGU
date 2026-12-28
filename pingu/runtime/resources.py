from collections import OrderedDict
from contextlib import contextmanager
import os
import time

import numpy as np


def available_cpu_threads():
    from joblib import cpu_count
    return max(1, cpu_count())


def available_cpu_cores():
    from joblib import cpu_count
    return max(1, cpu_count(only_physical_cores=True))


def metric_memory_budget():
    import psutil
    available = psutil.virtual_memory().available
    limit = int(available * .8)
    if os.environ.get("PINGU_MEMORY_BUDGET_MB"):
        limit = min(limit, memory_budget_bytes())
    return limit


_last_metric_pool = (0, 0.0)


def recent_metric_workers():
    count, deadline = _last_metric_pool
    return count if time.monotonic() < deadline else 0


@contextmanager
def metric_processes(workers, worker_bytes):
    from joblib import Parallel, parallel_config
    import psutil

    global _last_metric_pool
    ram = psutil.virtual_memory()
    expected = workers * worker_bytes
    pressure = (expected * 2 >= metric_memory_budget()
                or ram.available - expected < min(ram.total // 5, 8 * 1024**3))
    timeout = 2 if pressure else 30
    _last_metric_pool = (0, 0.0)
    with parallel_config(backend="loky", inner_max_num_threads=1, idle_worker_timeout=timeout):
        yield Parallel(n_jobs=workers, max_nbytes="10M", mmap_mode="r")
    _last_metric_pool = (workers, time.monotonic() + timeout)


def memory_budget_bytes(fraction=.5):
    configured = os.environ.get("PINGU_MEMORY_BUDGET_MB")
    if configured:
        return max(1, int(float(configured)*1024**2))
    try:
        import psutil
        return max(1, int(psutil.virtual_memory().available*fraction))
    except ImportError:
        return None


def bounded_workers(requested, estimated_worker_bytes):
    budget = memory_budget_bytes()
    if budget is None:
        return max(1, int(requested))
    return max(1, min(int(requested), budget // max(1, int(estimated_worker_bytes))))


def cache_bytes(value, seen=None):
    seen = set() if seen is None else seen
    if id(value) in seen:
        return 0
    seen.add(id(value))
    if hasattr(value, "cache_nbytes"):
        return max(0, int(value.cache_nbytes))
    if isinstance(value, np.ndarray):
        return int(value.nbytes)
    if isinstance(value, (bytes, str)):
        return len(value)
    if all(hasattr(value, key) for key in ("data", "indices", "indptr")):
        return sum(cache_bytes(getattr(value, key), seen) for key in ("data", "indices", "indptr"))
    if hasattr(value, "GetActualMemorySize"):
        return int(value.GetActualMemorySize()) * 1024
    if isinstance(value, dict):
        return sum(cache_bytes(v, seen) for v in value.values())
    if isinstance(value, (list, tuple)):
        return sum(cache_bytes(v, seen) for v in value)
    return 64


class ByteLRUCache(OrderedDict):
    def __init__(self, max_bytes=256 * 1024 ** 2):
        super().__init__()
        self.max_bytes = max(1, int(max_bytes))
        self.bytes_used = 0
        self._sizes = {}

    def __getitem__(self, key):
        value = super().__getitem__(key)
        self.move_to_end(key)
        return value

    def get(self, key, default=None):
        return self[key] if key in self else default

    def __setitem__(self, key, value):
        self.bytes_used -= self._sizes.pop(key, 0)
        super().__setitem__(key, value)
        self.move_to_end(key)
        self._sizes[key] = cache_bytes(value) + cache_bytes(key)
        self.bytes_used += self._sizes[key]
        while self.bytes_used > self.max_bytes and len(self) > 1:
            old, _ = super().popitem(last=False)
            self.bytes_used -= self._sizes.pop(old, 0)

    def __delitem__(self, key):
        super().__delitem__(key)
        self.bytes_used -= self._sizes.pop(key, 0)

    def pop(self, key, *default):
        if key not in self:
            if default:
                return default[0]
            raise KeyError(key)
        value = super().__getitem__(key)
        del self[key]
        return value

    def clear(self):
        super().clear()
        self._sizes.clear()
        self.bytes_used = 0
