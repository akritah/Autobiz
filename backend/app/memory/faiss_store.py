import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import faiss
import numpy as np


@dataclass(slots=True)
class KnowledgeChunk:
    id: str
    title: str
    content: str
    source: str
    tags: list[str]


AGENT_TAGS: dict[str, set[str]] = {
    "ceo_agent": {"all", "ceo"},
    "marketing_agent": {"all", "marketing"},
    "sales_agent": {"all", "sales"},
    "finance_agent": {"all", "finance"},
    "operations_agent": {"all", "operations"},
}

class MemorySystem:
    def __init__(self):
        self.dimension = 1536
        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata: list[dict[str, Any]] = []
        self._token_pattern = re.compile(r"[a-z0-9]+")
        self.corpus_path = Path(__file__).resolve().parents[2] / "data" / "curated_rag_corpus.json"
        self.refresh()

    def _normalize_token(self, token: str) -> str:
        if len(token) > 4 and token.endswith("ies"):
            return token[:-3] + "y"
        if len(token) > 4 and token.endswith("es"):
            return token[:-2]
        if len(token) > 3 and token.endswith("s"):
            return token[:-1]
        return token

    def _tokenize(self, text: str) -> list[str]:
        return [self._normalize_token(token) for token in self._token_pattern.findall(text.lower())]

    def _normalize_vector(self, vector: np.ndarray) -> np.ndarray:
        norm = float(np.linalg.norm(vector))
        if norm == 0.0:
            return vector.astype("float32")
        return (vector / norm).astype("float32")

    def _embed_text(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dimension, dtype="float32")
        tokens = self._tokenize(text)
        if not tokens:
            return vector

        for token in tokens:
            digest = hashlib.sha1(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:8], "big") % self.dimension
            vector[bucket] += 1.0

        return self._normalize_vector(vector)

    def _add_chunk(self, chunk: KnowledgeChunk) -> None:
        text = f"{chunk.title}\n{chunk.content}\n{' '.join(chunk.tags)}"
        vector = self._embed_text(text)
        self.index.add(np.array([vector], dtype="float32"))
        self.metadata.append(
            {
                "id": chunk.id,
                "title": chunk.title,
                "content": chunk.content,
                "source": chunk.source,
                "tags": chunk.tags,
            }
        )

    def _load_curated_corpus(self) -> None:
        if not self.corpus_path.exists():
            return

        with open(self.corpus_path, "r", encoding="utf-8") as handle:
            items = json.load(handle)

        if not isinstance(items, list):
            return

        for item in items:
            if not isinstance(item, dict):
                continue

            content = str(item.get("content", "")).strip()
            title = str(item.get("title", "Untitled source")).strip()
            source = str(item.get("id", title)).strip()
            tags = item.get("tags", [])
            if not content:
                continue

            if not isinstance(tags, list):
                tags = [str(tags)]

            self._add_chunk(
                KnowledgeChunk(
                    id=source,
                    title=title,
                    content=content,
                    source="curated_rag_corpus.json",
                    tags=[str(tag) for tag in tags],
                )
            )

    def refresh(self) -> None:
        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata = []
        self._load_curated_corpus()

    def add_memory(self, text: str, vector: list | None = None, metadata: dict[str, Any] | None = None):
        if vector is None:
            vector_array = self._embed_text(text)
        else:
            vector_array = np.asarray(vector, dtype="float32")
            if vector_array.ndim > 1:
                vector_array = vector_array.reshape(-1)
            if vector_array.size != self.dimension:
                padded = np.zeros(self.dimension, dtype="float32")
                limit = min(self.dimension, vector_array.size)
                padded[:limit] = vector_array[:limit]
                vector_array = padded
            vector_array = self._normalize_vector(vector_array)

        self.index.add(np.array([vector_array], dtype="float32"))
        entry = {
            "id": (metadata or {}).get("id", f"runtime-{len(self.metadata) + 1}"),
            "title": (metadata or {}).get("title", "Runtime memory"),
            "content": text,
            "source": (metadata or {}).get("source", "runtime"),
            "tags": (metadata or {}).get("tags", []),
        }
        self.metadata.append(entry)
        return entry

    def _match_tags(self, candidate_tags: list[str], requested_tags: set[str]) -> bool:
        if not requested_tags:
            return True
        return bool(set(candidate_tags) & requested_tags)

    def retrieve(self, query: str, k: int = 5, tags: set[str] | None = None) -> list[dict[str, Any]]:
        if not self.metadata:
            return []

        query_vector = self._embed_text(query)
        limit = min(max(k * 3, k), len(self.metadata))
        scores, indices = self.index.search(np.array([query_vector], dtype="float32"), limit)
        ranked_results: list[dict[str, Any]] = []
        requested_tags = tags or set()
        query_tokens = set(self._tokenize(query))

        for score, index in zip(scores[0], indices[0]):
            if index < 0 or index >= len(self.metadata):
                continue

            entry = self.metadata[index]
            if not self._match_tags([str(tag) for tag in entry.get("tags", [])], requested_tags):
                continue

            entry_tokens = set(
                self._tokenize(
                    f"{entry.get('title', '')} {entry.get('content', '')} {' '.join(str(tag) for tag in entry.get('tags', []))}"
                )
            )
            overlap = len(query_tokens & entry_tokens)
            composite_score = float(score) + (overlap * 0.35)
            ranked_results.append(
                {
                    **entry,
                    "score": float(score),
                    "overlap": overlap,
                    "rank_score": composite_score,
                }
            )

        ranked_results.sort(key=lambda item: item["rank_score"], reverse=True)
        results = ranked_results[:k]

        if not results and requested_tags:
            return self.retrieve(query, k=k, tags=None)

        return results

    def search_memory(self, vector: list, k: int = 5):
        vector_array = np.asarray(vector, dtype="float32")
        if vector_array.ndim > 1:
            vector_array = vector_array.reshape(-1)
        if vector_array.size != self.dimension:
            padded = np.zeros(self.dimension, dtype="float32")
            limit = min(self.dimension, vector_array.size)
            padded[:limit] = vector_array[:limit]
            vector_array = padded
        vector_array = self._normalize_vector(vector_array)
        _, indices = self.index.search(np.array([vector_array], dtype="float32"), min(k, len(self.metadata)))
        return [self.metadata[i]["content"] for i in indices[0] if 0 <= i < len(self.metadata)]

    def format_context(self, query: str, agent_id: str | None = None, k: int = 4) -> str:
        requested_tags = AGENT_TAGS.get(agent_id or "", {"all"}) if agent_id else {"all"}
        results = self.retrieve(query=query, k=k, tags=requested_tags)
        if not results:
            return ""

        lines = ["Retrieved project context:"]
        for item in results:
            snippet = item["content"].replace("\n", " ").strip()
            lines.append(f"- {item['title']}: {snippet}")
        return "\n".join(lines)

    def context_for_agent(self, agent_id: str, query: str, k: int = 4) -> str:
        return self.format_context(query=query, agent_id=agent_id, k=k)

memory_system = MemorySystem()
