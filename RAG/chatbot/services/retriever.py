from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

import numpy as np
import faiss
from rank_bm25 import BM25Okapi

from django.db.models import QuerySet

from ..models import DocumentChunk
from .embedding_service import EmbeddingService

logger = logging.getLogger("chatbot")


def _tokenize(text: str) -> List[str]:
    return text.lower().split()


@dataclass
class RetrievedChunk:
    chunk: DocumentChunk
    score: float
    vector_score: float
    bm25_score: float
    rank_vector: int
    rank_bm25: int


@dataclass
class _IndexEntry:
    faiss_index: faiss.IndexFlatL2 | None
    ids: List[str]
    bm25: BM25Okapi | None
    bm25_docs: List[List[str]]
    dim: int


class HybridRetriever:
    """
    Hybrid RAG retriever with:
    - Level 1: domain routing handled by DomainRouter (outside this class)
    - Level 2: fine-grained retrieval via vector similarity (FAISS) + BM25 keyword ranking

    All retrieval is strictly scoped by (tenant_id, event_id, domain).
    """

    def __init__(self, embedding_service: EmbeddingService) -> None:
        self.embedding_service = embedding_service
        self._indices: Dict[Tuple[str, str, str], _IndexEntry] = {}
        self._faiss_available = True

    @property
    def is_vector_ready(self) -> bool:
        return self._faiss_available and self.embedding_service.is_configured

    def _load_chunks(
        self, tenant_id: str, event_id: str, domain: str
    ) -> QuerySet[DocumentChunk]:
        return DocumentChunk.objects.filter(
            tenant_id=tenant_id,
            event_id=event_id,
            document_type=domain,
        )

    def _build_index(
        self, tenant_id: str, event_id: str, domain: str
    ) -> _IndexEntry:
        key = (tenant_id, event_id, domain)
        if key in self._indices:
            return self._indices[key]

        chunks = list(self._load_chunks(tenant_id, event_id, domain))
        if not chunks:
            entry = _IndexEntry(
                faiss_index=None,
                ids=[],
                bm25=None,
                bm25_docs=[],
                dim=0,
            )
            self._indices[key] = entry
            return entry

        texts = [c.content for c in chunks]
        try:
            embeddings = self.embedding_service.embed_texts(texts)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to embed documents for index build: %s", exc)
            # Degrade gracefully: disable vector search for this key.
            embeddings = np.zeros((len(chunks), 0), dtype="float32")

        dim = embeddings.shape[1] if embeddings.size else 0
        faiss_index: faiss.IndexFlatL2 | None = None

        if dim > 0:
            try:
                faiss_index = faiss.IndexFlatL2(dim)
                faiss_index.add(embeddings.astype("float32"))
            except Exception as exc:  # noqa: BLE001
                logger.exception("Failed to build FAISS index: %s", exc)
                faiss_index = None

        bm25_docs = [_tokenize(t) for t in texts]
        bm25_index: BM25Okapi | None = None
        try:
            bm25_index = BM25Okapi(bm25_docs) if bm25_docs else None
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to build BM25 index: %s", exc)

        entry = _IndexEntry(
            faiss_index=faiss_index,
            ids=[str(c.id) for c in chunks],
            bm25=bm25_index,
            bm25_docs=bm25_docs,
            dim=dim,
        )
        self._indices[key] = entry
        return entry

    def retrieve(
        self,
        tenant_id: str,
        event_id: str,
        domain: str,
        query: str,
        top_k: int = 8,
    ) -> List[RetrievedChunk]:
        """
        Perform hybrid retrieval (vector + keyword) under strict tenant/event scope.
        """
        entry = self._build_index(tenant_id, event_id, domain)

        if not entry.ids:
            return []

        # Vector search (semantic)
        vector_scores: Dict[int, float] = {}
        vector_ranks: Dict[int, int] = {}

        if entry.faiss_index is not None and entry.dim > 0 and self.embedding_service.is_configured:
            try:
                q_vec = self.embedding_service.embed_query(query).astype("float32")
                q_vec = q_vec.reshape(1, -1)
                distances, indices = entry.faiss_index.search(q_vec, min(top_k, len(entry.ids)))
                idxs = indices[0]
                dists = distances[0]
                # Convert L2 distance to similarity-like score.
                sims = 1.0 / (1.0 + dists)
                for rank, (doc_idx, sim) in enumerate(zip(idxs, sims)):
                    if doc_idx < 0:
                        continue
                    vector_scores[int(doc_idx)] = float(sim)
                    vector_ranks[int(doc_idx)] = rank
            except Exception as exc:  # noqa: BLE001
                logger.exception("Vector search failed: %s", exc)

        # Keyword search (BM25)
        bm25_scores: Dict[int, float] = {}
        bm25_ranks: Dict[int, int] = {}

        if entry.bm25 is not None:
            try:
                tokens = _tokenize(query)
                scores_arr = entry.bm25.get_scores(tokens)
                # Take top_k indices.
                top_indices = np.argsort(scores_arr)[::-1][: min(top_k, len(scores_arr))]
                for rank, doc_idx in enumerate(top_indices):
                    score_val = float(scores_arr[doc_idx])
                    bm25_scores[int(doc_idx)] = score_val
                    bm25_ranks[int(doc_idx)] = rank
            except Exception as exc:  # noqa: BLE001
                logger.exception("BM25 search failed: %s", exc)

        # Combine using Reciprocal Rank Fusion (RRF).
        k_rrf = 60
        combined: Dict[int, float] = {}

        all_doc_indices = set(vector_scores.keys()) | set(bm25_scores.keys())
        if not all_doc_indices:
            return []

        for doc_idx in all_doc_indices:
            r_v = vector_ranks.get(doc_idx, 1000)
            r_b = bm25_ranks.get(doc_idx, 1000)
            score = 0.0
            if doc_idx in vector_ranks:
                score += 1.0 / (k_rrf + r_v)
            if doc_idx in bm25_ranks:
                score += 1.0 / (k_rrf + r_b)
            combined[doc_idx] = score

        # Materialize DocumentChunk objects.
        id_to_chunk: Dict[str, DocumentChunk] = {
            str(c.id): c
            for c in DocumentChunk.objects.filter(id__in=entry.ids)
        }

        results: List[RetrievedChunk] = []
        for doc_idx, fused_score in sorted(combined.items(), key=lambda x: x[1], reverse=True)[
            :top_k
        ]:
            chunk_id = entry.ids[doc_idx]
            chunk = id_to_chunk.get(chunk_id)
            if not chunk:
                continue

            results.append(
                RetrievedChunk(
                    chunk=chunk,
                    score=fused_score,
                    vector_score=vector_scores.get(doc_idx, 0.0),
                    bm25_score=bm25_scores.get(doc_idx, 0.0),
                    rank_vector=vector_ranks.get(doc_idx, -1),
                    rank_bm25=bm25_ranks.get(doc_idx, -1),
                )
            )

        return results

