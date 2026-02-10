from __future__ import annotations

import logging
from textwrap import shorten
from typing import Dict, List

from django.db import transaction

from ..models import ChatMessage, ChatSession, RetrievalLog
from .domain_router import DomainRouter
from .embedding_service import EmbeddingService
from .llm_service import LLMService
from .retriever import HybridRetriever, RetrievedChunk

logger = logging.getLogger("chatbot")


class ChatService:
    """
    Orchestrates the full F14 chatbot flow:
    - Level 1: domain routing (schedule/sessions/speakers/venue/policies/faq)
    - Level 2: hybrid RAG retrieval (vector + keyword with RRF)
    - Answer generation via LLM with strict event-only constraints
    - Multi-tenant scoping via tenant_id + event_id everywhere
    """

    def __init__(self) -> None:
        self.domain_router = DomainRouter()
        self.embedding_service = EmbeddingService()
        self.retriever = HybridRetriever(self.embedding_service)
        self.llm_service = LLMService()

    # ---- Public interface -------------------------------------------------

    def handle_query(
        self,
        user_id: str,
        tenant_id: str,
        event_id: str,
        query: str,
        session_id: str,
    ) -> Dict[str, object]:
        domain = self.domain_router.route(query).name

        retrieved = self.retriever.retrieve(
            tenant_id=tenant_id,
            event_id=event_id,
            domain=domain,
            query=query,
            top_k=6,
        )

        if not retrieved or not self.llm_service.is_configured:
            logger.info(
                "no_retrieval_or_llm_not_configured",
                extra={
                    "tenant_id": tenant_id,
                    "event_id": event_id,
                    "user_id": user_id,
                    "domain": domain,
                },
            )
            answer = "I don't have that information for this event."
            response = {
                "answer": answer,
                "confidence": 0.0,
                "source_type": "other",
            }
            self._persist_interaction(
                user_id=user_id,
                tenant_id=tenant_id,
                event_id=event_id,
                session_id=session_id,
                query=query,
                answer=answer,
                domain=domain,
                retrieved=[],
            )
            return response

        context = self._format_context(retrieved)

        try:
            raw_answer = self.llm_service.generate_answer(context=context, question=query)
        except Exception:  # noqa: BLE001
            # Fail safe: never surface model errors to the user.
            raw_answer = "I don't have that information for this event."

        answer = raw_answer.strip()
        # In case the model ignored instructions and hallucinated, enforce guardrail.
        if not answer:
            answer = "I don't have that information for this event."

        confidence = self._estimate_confidence(retrieved)
        source_type = self._infer_source_type(retrieved)

        self._persist_interaction(
            user_id=user_id,
            tenant_id=tenant_id,
            event_id=event_id,
            session_id=session_id,
            query=query,
            answer=answer,
            domain=domain,
            retrieved=retrieved,
        )

        return {
            "answer": answer,
            "confidence": confidence,
            "source_type": source_type,
        }

    def health_check(self) -> Dict[str, str]:
        vector_status = "ok" if self.retriever.is_vector_ready else "degraded"
        embedding_status = "configured" if self.embedding_service.is_configured else "missing"
        llm_status = "configured" if self.llm_service.is_configured else "missing"
        return {
            "vector_db_status": vector_status,
            "embedding_status": embedding_status,
            "llm_status": llm_status,
        }

    # ---- Internal helpers -------------------------------------------------

    @staticmethod
    def _format_context(retrieved: List[RetrievedChunk]) -> str:
        lines: List[str] = []
        for idx, item in enumerate(retrieved, start=1):
            chunk = item.chunk
            snippet = shorten(chunk.content.replace("\n", " "), width=500, placeholder="...")
            lines.append(
                f"[{idx}] (type={chunk.document_type}, section={chunk.section}) {snippet}"
            )
        return "\n".join(lines)

    @staticmethod
    def _estimate_confidence(retrieved: List[RetrievedChunk]) -> float:
        if not retrieved:
            return 0.0
        max_score = max(r.score for r in retrieved)
        # Heuristic normalization into [0.3, 0.95]
        scaled = min(max_score * 10.0, 0.65)
        return float(0.3 + scaled)

    @staticmethod
    def _infer_source_type(retrieved: List[RetrievedChunk]) -> str:
        if not retrieved:
            return "other"
        primary = retrieved[0].chunk.document_type
        mapping = {
            "sessions": "session",
            "schedule": "session",
            "speakers": "speaker",
            "faq": "faq",
            "venue": "venue",
            "policies": "policy",
        }
        return mapping.get(primary, "other")

    @transaction.atomic
    def _persist_interaction(
        self,
        user_id: str,
        tenant_id: str,
        event_id: str,
        session_id: str,
        query: str,
        answer: str,
        domain: str,
        retrieved: List[RetrievedChunk],
    ) -> None:
        session, _ = ChatSession.objects.get_or_create(
            session_id=session_id,
            user_id=user_id,
            tenant_id=tenant_id,
            event_id=event_id,
        )

        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.ROLE_USER,
            content=query,
            user_id=user_id,
            tenant_id=tenant_id,
            event_id=event_id,
        )
        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.ROLE_ASSISTANT,
            content=answer,
            user_id=user_id,
            tenant_id=tenant_id,
            event_id=event_id,
        )

        # Log retrieval metadata for observability and debugging.
        log_payload = {
            "chunks": [
                {
                    "chunk_id": str(r.chunk.id),
                    "document_type": r.chunk.document_type,
                    "section": r.chunk.section,
                    "score": r.score,
                    "vector_score": r.vector_score,
                    "bm25_score": r.bm25_score,
                    "rank_vector": r.rank_vector,
                    "rank_bm25": r.rank_bm25,
                }
                for r in retrieved
            ],
        }

        RetrievalLog.objects.create(
            query=query,
            user_id=user_id,
            tenant_id=tenant_id,
            event_id=event_id,
            domain=domain,
            payload=log_payload,
        )

