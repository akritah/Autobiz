from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from jose import JWTError, jwt
from pydantic import BaseModel

from app.core.config import settings
from app.memory.faiss_store import memory_system
from services.dataset_store import (
    delete_dataset as store_delete_dataset,
    get_dataset as store_get_dataset,
    ingest_uploaded_file,
    list_datasets as store_list_datasets,
    upsert_dataset,
)

router = APIRouter()


class DatasetItem(BaseModel):
    title: str
    content: str
    source: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[list[str]] = None


class CreateDatasetRequest(BaseModel):
    name: str
    description: Optional[str] = None
    data_type: str  # "products", "customers", "performance", "market", "custom"
    items: list[DatasetItem]
    tags: Optional[list[str]] = None


class UpdateDatasetRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    items: Optional[list[DatasetItem]] = None
    tags: Optional[list[str]] = None


def _require_auth(authorization: str = Header(default="")) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")

    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        subject = payload.get("sub")
        if not subject:
            raise HTTPException(status_code=401, detail="Invalid token subject")
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.post("/upload")
async def upload_dataset_file(
    business_id: int,
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
    description: str | None = Form(default=None),
    data_type: str = Form(default="custom"),
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    filename = file.filename or "uploaded_dataset"
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File is too large. Maximum size is 25MB.")

    allowed = {".csv", ".tsv", ".xlsx", ".xls", ".json", ".txt", ".md"}
    suffix = ""
    if "." in filename:
        suffix = "." + filename.rsplit(".", 1)[-1].lower()
    if suffix not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Upload CSV, Excel, JSON, TXT, or Markdown.",
        )

    try:
        metadata = ingest_uploaded_file(
            business_id=business_id,
            filename=filename,
            content=content,
            name=name,
            data_type=data_type or "custom",
            description=description,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read uploaded file: {exc}") from exc

    return {
        "success": True,
        "dataset_id": metadata["id"],
        "items_added": metadata["item_count"],
        "message": f"File '{filename}' uploaded and indexed for chat, agents, and reports.",
        "metadata": metadata,
    }


@router.post("/documents/upload")
async def upload_rag_document(
    business_id: int,
    file: UploadFile = File(...),
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    """Extract and index a text document for immediate business chat retrieval."""
    from pathlib import Path

    filename = file.filename or "uploaded_document"
    suffix = Path(filename).suffix.lower()
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded document is empty")
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File is too large. Maximum size is 25MB.")

    try:
        if suffix in {".txt", ".md"}:
            text = content.decode("utf-8-sig")
        elif suffix == ".pdf":
            from pypdf import PdfReader
            import io
            text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(content)).pages)
        elif suffix == ".docx":
            from docx import Document
            import io
            text = "\n".join(paragraph.text for paragraph in Document(io.BytesIO(content)).paragraphs)
        else:
            raise HTTPException(status_code=400, detail="Supported documents: PDF, DOCX, TXT, and Markdown.")
        if not text.strip():
            raise HTTPException(status_code=400, detail="No readable text found in the document.")
        metadata = ingest_uploaded_file(
            business_id=business_id,
            filename=filename,
            content=text.encode("utf-8"),
            name=Path(filename).stem,
            data_type="document",
            description=f"RAG document uploaded from {filename}",
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read document: {exc}") from exc

    return {
        "success": True,
        "dataset_id": metadata["id"],
        "chunks_added": metadata["item_count"],
        "message": f"Document '{filename}' indexed and available to agents immediately.",
        "metadata": metadata,
    }


@router.post("")
async def create_dataset(
    business_id: int,
    request: CreateDatasetRequest,
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    from uuid import uuid4

    dataset_id = str(uuid4())
    dataset_tags = list(request.tags or [])
    dataset_tags.extend([f"business-{business_id}", request.data_type, "all"])

    added_items = []
    for idx, item in enumerate(request.items):
        item_id = f"{dataset_id}-{idx}"
        item_tags = dataset_tags.copy()
        if item.category:
            item_tags.append(item.category)
        if item.tags:
            item_tags.extend(item.tags)

        memory_system.add_memory(
            text=item.content,
            metadata={
                "id": item_id,
                "title": item.title,
                "source": item.source or f"{request.name}/{request.data_type}",
                "tags": item_tags,
                "dataset_id": dataset_id,
                "business_id": business_id,
            },
            persist=True,
        )
        added_items.append(item_id)

    dataset_metadata = {
        "id": dataset_id,
        "business_id": business_id,
        "name": request.name,
        "description": request.description,
        "data_type": request.data_type,
        "tags": dataset_tags,
        "item_count": len(request.items),
        "item_ids": added_items,
        "created_at": _now(),
    }
    upsert_dataset(business_id, dataset_metadata)

    return {
        "success": True,
        "dataset_id": dataset_id,
        "items_added": len(request.items),
        "message": f"Dataset '{request.name}' created with {len(request.items)} items",
        "metadata": dataset_metadata,
    }


@router.get("")
async def list_datasets(
    business_id: int,
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    datasets = store_list_datasets(business_id)
    # Listing only needs summary fields. item_ids can be very large for an
    # uploaded file and needlessly inflate every page-load response.
    dataset_summaries = [
        {key: item.get(key) for key in (
            "id", "business_id", "name", "description", "data_type", "tags",
            "item_count", "filename", "created_at", "updated_at",
        )}
        for item in datasets
    ]
    return {
        "business_id": business_id,
        "dataset_count": len(dataset_summaries),
        "datasets": dataset_summaries,
    }


@router.get("/{dataset_id}")
async def get_dataset(
    business_id: int,
    dataset_id: str,
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    dataset = store_get_dataset(business_id, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    sample_items = [
        entry
        for entry in memory_system.metadata
        if entry.get("dataset_id") == dataset_id
    ][:5]

    return {
        "dataset": dataset,
        "sample_items": sample_items,
        "total_items": dataset["item_count"],
    }


@router.put("/{dataset_id}")
async def update_dataset(
    business_id: int,
    dataset_id: str,
    request: UpdateDatasetRequest,
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    dataset = store_get_dataset(business_id, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if request.name:
        dataset["name"] = request.name
    if request.description is not None:
        dataset["description"] = request.description
    if request.tags:
        dataset["tags"] = request.tags
        dataset["tags"].extend([f"business-{business_id}", dataset["data_type"], "all"])

    added_count = 0
    if request.items:
        for idx, item in enumerate(request.items):
            item_id = f"{dataset_id}-{len(dataset.get('item_ids', [])) + idx}"
            item_tags = list(dataset.get("tags", []))
            if item.category:
                item_tags.append(item.category)
            if item.tags:
                item_tags.extend(item.tags)

            memory_system.add_memory(
                text=item.content,
                metadata={
                    "id": item_id,
                    "title": item.title,
                    "source": item.source or f"{dataset['name']}/{dataset['data_type']}",
                    "tags": item_tags,
                    "dataset_id": dataset_id,
                    "business_id": business_id,
                },
                persist=True,
            )
            dataset.setdefault("item_ids", []).append(item_id)
            added_count += 1

        dataset["item_count"] = len(dataset.get("item_ids", []))
        dataset["updated_at"] = _now()

    upsert_dataset(business_id, dataset)
    return {
        "success": True,
        "dataset_id": dataset_id,
        "new_items_added": added_count,
        "metadata": dataset,
    }


@router.delete("/{dataset_id}")
async def delete_dataset(
    business_id: int,
    dataset_id: str,
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    dataset = store_delete_dataset(business_id, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {
        "success": True,
        "dataset_id": dataset_id,
        "message": f"Dataset deleted with {dataset.get('item_count', 0)} items removed from memory",
        "items_removed": dataset.get("item_count", 0),
    }


@router.post("/{dataset_id}/analyze")
async def analyze_dataset(
    business_id: int,
    dataset_id: str,
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    dataset = store_get_dataset(business_id, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    items = [
        entry
        for entry in memory_system.metadata
        if entry.get("dataset_id") == dataset_id
    ]
    preview = " ".join(str(item.get("content", ""))[:180] for item in items[:2]).strip()

    return {
        "dataset_id": dataset_id,
        "dataset_name": dataset["name"],
        "total_items": len(items),
        "data_type": dataset["data_type"],
        "tags": dataset.get("tags", []),
        "summary": preview or f"Dataset contains {len(items)} indexed items of type '{dataset['data_type']}'.",
        "indexed": True,
        "memory_status": "active",
        "sample_items": [
            {
                "title": item.get("title"),
                "source": item.get("source"),
                "tags": item.get("tags", []),
            }
            for item in items[:3]
        ],
    }


@router.get("/business/{business_id}/search")
async def search_business_datasets(
    business_id: int,
    query: str,
    limit: int = 5,
    auth: dict = Depends(_require_auth),
) -> dict[str, Any]:
    results = memory_system.retrieve(
        query=query,
        k=limit,
        tags={f"business-{business_id}", "all", "uploaded", "dataset"},
    )
    return {
        "query": query,
        "business_id": business_id,
        "results_count": len(results),
        "results": results,
    }
