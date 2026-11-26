from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd

from app.memory.faiss_store import memory_system

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DATASETS_FILE = DATA_DIR / "business_datasets.json"
_DATASETS_CACHE: dict[str, list[dict[str, Any]]] | None = None
_DATASETS_MTIME_NS: int | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_all_datasets() -> dict[str, list[dict[str, Any]]]:
    global _DATASETS_CACHE, _DATASETS_MTIME_NS
    try:
        mtime_ns = DATASETS_FILE.stat().st_mtime_ns
    except OSError:
        mtime_ns = None
    if _DATASETS_CACHE is not None and mtime_ns == _DATASETS_MTIME_NS:
        return _DATASETS_CACHE
    if not DATASETS_FILE.exists():
        _DATASETS_CACHE, _DATASETS_MTIME_NS = {}, None
        return _DATASETS_CACHE
    try:
        raw = json.loads(DATASETS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    _DATASETS_CACHE = {str(key): value if isinstance(value, list) else [] for key, value in raw.items()}
    _DATASETS_MTIME_NS = mtime_ns
    return _DATASETS_CACHE


def save_all_datasets(store: dict[str, list[dict[str, Any]]]) -> None:
    global _DATASETS_CACHE, _DATASETS_MTIME_NS
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATASETS_FILE.write_text(json.dumps(store, indent=2, ensure_ascii=False), encoding="utf-8")
    _DATASETS_CACHE = store
    _DATASETS_MTIME_NS = DATASETS_FILE.stat().st_mtime_ns


def list_datasets(business_id: int) -> list[dict[str, Any]]:
    return load_all_datasets().get(str(business_id), [])


def get_dataset(business_id: int, dataset_id: str) -> dict[str, Any] | None:
    return next((item for item in list_datasets(business_id) if item.get("id") == dataset_id), None)


def upsert_dataset(business_id: int, metadata: dict[str, Any]) -> dict[str, Any]:
    store = load_all_datasets()
    key = str(business_id)
    items = store.setdefault(key, [])
    existing = next((item for item in items if item.get("id") == metadata.get("id")), None)
    if existing:
        existing.update(metadata)
        result = existing
    else:
        items.append(metadata)
        result = metadata
    save_all_datasets(store)
    return result


def delete_dataset(business_id: int, dataset_id: str) -> dict[str, Any] | None:
    store = load_all_datasets()
    key = str(business_id)
    items = store.get(key, [])
    dataset = next((item for item in items if item.get("id") == dataset_id), None)
    if not dataset:
        return None
    store[key] = [item for item in items if item.get("id") != dataset_id]
    save_all_datasets(store)
    item_ids = set(dataset.get("item_ids", []))
    remaining = [
        entry
        for entry in memory_system.metadata
        if entry.get("id") not in item_ids and entry.get("dataset_id") != dataset_id
    ]
    memory_system.rebuild_from_metadata(remaining)
    stored_path = dataset.get("stored_path")
    if stored_path:
        path = Path(stored_path)
        if path.exists():
            path.unlink(missing_ok=True)
    return dataset


def _chunk_text(text: str, size: int = 1200) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    return [cleaned[index:index + size] for index in range(0, len(cleaned), size)]


def _read_table(filename: str, content: bytes) -> pd.DataFrame:
    suffix = Path(filename).suffix.lower()
    buffer = io.BytesIO(content)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(buffer)
    for encoding in ("utf-8", "latin1", "cp1252"):
        try:
            buffer.seek(0)
            return pd.read_csv(buffer, encoding=encoding)
        except Exception:
            continue
    buffer.seek(0)
    return pd.read_csv(buffer, encoding="latin1", on_bad_lines="skip")


def _table_chunks(name: str, filename: str, frame: pd.DataFrame) -> list[tuple[str, str]]:
    rows, cols = frame.shape
    columns = [str(column) for column in frame.columns]
    chunks: list[tuple[str, str]] = [
        (
            f"{name} overview",
            (
                f"Uploaded dataset '{name}' from file {filename}. "
                f"It has {rows} rows and {len(columns)} columns: {', '.join(columns)}."
            ),
        )
    ]
    try:
        summary = frame.describe(include="all").fillna("").astype(str).to_string()
        chunks.append((f"{name} statistics", f"Summary statistics for {name}:\n{summary[:3500]}"))
    except Exception:
        pass

    for column in columns[:10]:
        series = frame[column].dropna().astype(str)
        if series.empty:
            continue
        top = series.value_counts().head(8)
        chunks.append(
            (
                f"{name} {column} values",
                f"Most common values in column '{column}' of {name}:\n{top.to_string()}",
            )
        )

    sample = frame.head(15).fillna("").astype(str)
    chunks.append((f"{name} sample rows", f"Sample rows from {name}:\n{sample.to_csv(index=False)[:3500]}"))
    return chunks


def ingest_uploaded_file(
    business_id: int,
    filename: str,
    content: bytes,
    name: str | None = None,
    data_type: str = "custom",
    description: str | None = None,
) -> dict[str, Any]:
    dataset_id = str(uuid4())
    dataset_name = (name or Path(filename).stem or "Uploaded dataset").strip()
    tags = [f"business-{business_id}", data_type, "uploaded", "dataset", "all"]
    suffix = Path(filename).suffix.lower()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_path = UPLOAD_DIR / f"{dataset_id}{suffix or '.bin'}"
    stored_path.write_bytes(content)

    pieces: list[tuple[str, str]] = []
    if suffix in {".csv", ".xlsx", ".xls", ".tsv"}:
        frame = _read_table(filename, content)
        pieces = _table_chunks(dataset_name, filename, frame)
    elif suffix == ".json":
        try:
            parsed = json.loads(content.decode("utf-8", errors="replace"))
            text = json.dumps(parsed, indent=2, ensure_ascii=False)
        except ValueError:
            text = content.decode("utf-8", errors="replace")
        for index, chunk in enumerate(_chunk_text(text), start=1):
            pieces.append((f"{dataset_name} part {index}", chunk))
    else:
        text = content.decode("utf-8", errors="replace")
        for index, chunk in enumerate(_chunk_text(text), start=1):
            pieces.append((f"{dataset_name} part {index}", chunk))

    if not pieces:
        pieces = [(dataset_name, f"Uploaded file {filename} for dataset {dataset_name}.")]

    item_ids: list[str] = []
    for index, (title, body) in enumerate(pieces):
        item_id = f"{dataset_id}-{index}"
        memory_system.add_memory(
            text=body,
            metadata={
                "id": item_id,
                "title": title,
                "source": filename,
                "tags": tags,
                "dataset_id": dataset_id,
                "business_id": business_id,
            },
            persist=True,
        )
        item_ids.append(item_id)

    metadata = {
        "id": dataset_id,
        "business_id": business_id,
        "name": dataset_name,
        "description": description or f"Uploaded from {filename}",
        "data_type": data_type,
        "tags": tags,
        "item_count": len(item_ids),
        "item_ids": item_ids,
        "filename": filename,
        "stored_path": str(stored_path),
        "created_at": _now(),
    }
    upsert_dataset(business_id, metadata)
    return metadata
