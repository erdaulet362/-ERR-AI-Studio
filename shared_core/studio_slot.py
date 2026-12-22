"""Same owner-level lock for browser jobs and the existing cartoon queue."""
import os
from pathlib import Path
from contextlib import contextmanager
from .runtime import ResourceBlocked, heavy_job

@contextmanager
def studio_slot():
    lock = Path(os.getenv('ERR_HEAVY_LOCK') or Path.home()/'.err-shared-core'/'heavy.lock')
    if not lock.is_absolute():
        raise ResourceBlocked('lock_path')
    data = Path(os.getenv('STUDIO_DATA') or 'data')
    data.mkdir(parents=True, exist_ok=True)
    with heavy_job(lock, data):
        yield
