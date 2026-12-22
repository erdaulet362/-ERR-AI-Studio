"""Opt-in shared heavy-work guard. Both projects must use the same lock path."""
import os
import shutil
from pathlib import Path
from contextlib import contextmanager

class ResourceBlocked(RuntimeError):
    pass

@contextmanager
def heavy_job(lock_path, data_path, minimum_free_bytes=1024**3):
    path = Path(lock_path)
    if minimum_free_bytes < 0:
        raise ValueError("minimum_free_bytes")
    if shutil.disk_usage(data_path).free < minimum_free_bytes:
        raise ResourceBlocked("insufficient_disk")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise ResourceBlocked("heavy_job_busy_or_stale_lock") from None
    try:
        os.write(fd, str(os.getpid()).encode("ascii"))
        yield
    finally:
        os.close(fd)
        path.unlink()

def tool_inventory():
    return {name: shutil.which(name) for name in ("git", "python", "node", "ffmpeg", "ffprobe")}
