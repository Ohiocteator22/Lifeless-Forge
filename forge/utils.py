# forge/utils.py
import re
from typing import Optional, Callable, Any

def format_size(size: float) -> str:
    """Convert bytes to human-readable string."""
    units = ["B", "KB", "MB", "GB"]
    for unit in units:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"

def parse_size_string(s: str) -> int:
    """
    Parse a size string like '10MB', '1GB', '500K', or just a number (treated as MB).
    Returns size in MB (as int).
    """
    s = str(s).strip().upper()
    match = re.match(r"([\d.]+)\s*(?:([KMGT])B?)?", s)
    if not match:
        raise ValueError(f"Invalid size format: {s}")
    val = float(match.group(1))
    unit = match.group(2) or "M"
    multipliers = {"K": 1/1024, "M": 1, "G": 1024, "T": 1024*1024}
    size_mb = val * multipliers.get(unit, 1)
    # Keep exact integers as int; sub-MB sizes keep fractional precision
    # (e.g. "500K" -> 0.49 MB) so they are not floored to 0.
    return int(size_mb) if size_mb == int(size_mb) else size_mb

def get_progress_printer(enable: bool = False, total: Optional[int] = None, label: str = "Writing") -> Callable[[int, int], None]:
    """
    Return a progress callback function.
    If enable is False, returns a no-op function.
    If tqdm is available, uses it; otherwise falls back to a simple percentage printer.
    """
    if not enable:
        return lambda current, total: None

    try:
        from tqdm import tqdm
        pbar = tqdm(total=total, unit="MB", desc=label, leave=False)
        def update(current: int, total: int) -> None:
            pbar.update(current - pbar.n)
            if current >= total:
                pbar.close()
        return update
    except ImportError:
        last = [0]
        def update(current: int, total: int) -> None:
            percent = int(current / total * 100) if total else 0
            if percent - last[0] >= 10:
                print(f"{label}: {percent}%", end="\r")
                last[0] = percent
            if current >= total:
                print(f"{label}: 100%")
        return update

def format_time(seconds: float) -> str:
    """Convert seconds to human-readable string."""
    if seconds < 60:
        return f"{seconds:.2f} seconds"
    mins, secs = divmod(int(seconds), 60)
    if mins < 60:
        return f"{mins}m {secs}s"
    hrs, mins = divmod(mins, 60)
    return f"{hrs}h {mins}m {secs}s"

def normalize_format(fmt: str) -> str:
    """Normalize format string to lowercase; raise if unknown."""
    fmt = fmt.lower().strip()
    valid = {"zip", "pptx", "docx", "xlsx"}
    if fmt not in valid:
        raise ValueError(f"Unknown format: {fmt}. Allowed: {', '.join(valid)}")
    return fmt

def normalize_algorithm(algo: str) -> str:
    """Normalize algorithm string to lowercase; raise if unknown."""
    algo = algo.lower().strip()
    valid = {"deflate", "lzma", "zstd", "lz4", "brotli"}
    if algo not in valid:
        raise ValueError(f"Unknown algorithm: {algo}. Allowed: {', '.join(sorted(valid))}")
    return algo
