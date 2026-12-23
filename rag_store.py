from __future__ import annotations

import hashlib
import os
from typing import Any


class RagStore:
    def __init__(self, db_dir: str, backend: str | None = None):
        self.db_dir = db_dir
        self.backend = backend or os.getenv("ERAG_EMBEDDING_BACKEND", "auto")
        self._client: Any = None
        self._collection: Any = None
        self._embedding_function: Any = None
        self._active_backend: str | None = None

    def _make_embedding_function(self) -> tuple[Any, str]:
        if self.backend in {"auto", "multilingual"}:
            try:
                from chromadb.utils.embedding_functions import (
                    FastEmbedEmbeddingFunction,
                )

                embedding_function = FastEmbedEmbeddingFunction(
                    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
                )
                return embedding_function, "multilingual"
            except Exception as exc:
                if self.backend == "multilingual":
                    raise RuntimeError(
                        "Multilingual embeddings require the optional fastembed package and model download."
                    ) from exc

        from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

        return ONNXMiniLM_L6_V2(), "onnx"

    def _ensure_collection(self) -> None:
        if self._collection is not None:
            return

        import chromadb

        embedding_function, backend = self._make_embedding_function()
        self._client = chromadb.PersistentClient(path=self.db_dir)
        self._collection = self._client.get_or_create_collection(
            name=f"greek_public_docs_{backend}",
            embedding_function=embedding_function,
            metadata={"hnsw:space": "cosine"},
        )
        self._embedding_function = embedding_function
        self._active_backend = backend

    def get_embedding_function(self) -> Any:
        self._ensure_collection()
        return self._embedding_function

    def index_chunks(self, chunks: list[dict[str, Any]], source: str) -> int:
        if not chunks:
            return 0
        self._ensure_collection()

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, Any]] = []
        for chunk in chunks:
            text = chunk["text"]
            page = chunk["page"]
            chunk_number = chunk["chunk"]
            identity = f"{source}|{page}|{chunk_number}|{text}"
            ids.append(hashlib.sha256(identity.encode("utf-8")).hexdigest())
            documents.append(text)
            metadatas.append(
                {
                    "source": source,
                    "page": page,
                    "chunk": chunk_number,
                    "is_ocr": bool(chunk.get("is_ocr", False)),
                    "quality": str(chunk.get("quality", "unknown")),
                }
            )

        batch_size = 100
        for start in range(0, len(ids), batch_size):
            self._collection.upsert(
                ids=ids[start : start + batch_size],
                documents=documents[start : start + batch_size],
                metadatas=metadatas[start : start + batch_size],
            )
        return len(ids)

    def query(self, query_text: str, k: int = 5) -> list[dict[str, Any]]:
        query_text = query_text.strip()
        if not query_text:
            return []
        self._ensure_collection()
        count = self._collection.count()
        if count == 0:
            return []

        results = self._collection.query(
            query_texts=[query_text],
            n_results=min(k, count),
            include=["documents", "metadatas", "distances"],
        )
        documents = results.get("documents") or [[]]
        if not documents or not documents[0]:
            return []

        metadatas = (results.get("metadatas") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]
        output: list[dict[str, Any]] = []
        for document, metadata, distance in zip(
            documents[0], metadatas, distances
        ):
            metadata = metadata or {}
            source = metadata.get("source", "Unknown source")
            similarity = max(0.0, min(100.0, (1.0 - distance) * 100.0))
            output.append(
                {
                    "source": source,
                    "filename": os.path.basename(source),
                    "page": metadata.get("page", 1),
                    "text": document,
                    "similarity_pct": round(similarity, 1),
                    "is_ocr": bool(metadata.get("is_ocr", False)),
                }
            )
        return output

    def stats(self) -> dict[str, Any]:
        self._ensure_collection()
        return {
            "total_chunks": self._collection.count(),
            "db_path": self.db_dir,
            "collection": self._collection.name,
            "embedding_backend": self._active_backend,
        }
