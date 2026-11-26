"""Small reusable helper functions."""

from __future__ import annotations

import json
import math
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable


def is_missing(value: Any) -> bool:
    """Return True for values that should be treated as absent."""
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str) and value.strip().lower() in {"", "nan", "none", "null"}:
        return True
    return False


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convert a value to float, returning a default when conversion fails."""
    if is_missing(value):
        return default
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if math.isfinite(result) else default


def safe_int(value: Any, default: int = 0) -> int:
    """Convert a value to int, returning a default when conversion fails."""
    return int(safe_float(value, float(default)))


def to_builtin(value: Any) -> Any:
    """Convert numpy/pandas scalars and datetimes into JSON-ready Python types."""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if hasattr(value, "item"):
        try:
            return value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, dict):
        return {str(k): to_builtin(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_builtin(v) for v in value]
    return value


def to_mongo(value: Any) -> Any:
    """Convert numpy/pandas scalars while keeping real datetimes for MongoDB."""
    if hasattr(value, "to_pydatetime"):
        return value.to_pydatetime()
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            return value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, dict):
        return {str(k): to_mongo(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_mongo(v) for v in value]
    return value


def json_preview(payload: Any, max_chars: int = 1200) -> str:
    """Serialize a payload to a compact JSON string, truncated for the console."""
    text = json.dumps(to_builtin(payload), ensure_ascii=False, indent=2, default=str)
    return text if len(text) <= max_chars else text[:max_chars] + "\n... (truncated)"


def chunked(items: Iterable[Any], size: int) -> Iterable[list[Any]]:
    """Yield lists of at most `size` elements."""
    batch: list[Any] = []
    for item in items:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def ensure_parent_dir(path: Path) -> Path:
    """Create the parent directory of a path when needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def print_table(rows: list[dict[str, Any]], title: str = "") -> None:
    """Print query results as a simple aligned console table."""
    if title:
        print(f"\n=== {title} ===")
    if not rows:
        print("(no results)")
        return
    columns = list(rows[0].keys())
    widths = {c: max(len(c), *(len(str(row.get(c, ""))) for row in rows)) for c in columns}
    print(" | ".join(c.ljust(widths[c]) for c in columns))
    print("-+-".join("-" * widths[c] for c in columns))
    for row in rows:
        print(" | ".join(str(row.get(c, "")).ljust(widths[c]) for c in columns))
