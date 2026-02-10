from __future__ import annotations

import logging
from typing import Iterable, List

import numpy as np
from django.conf import settings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

logger = logging.getLogger("chatbot")


class EmbeddingService:
    """
    Wrapper around Google Generative AI embeddings via LangChain.
    
    Model: models/text-embedding-004
    """

    def __init__(self) -> None:
        self.model_name: str = settings.EMBEDDING_MODEL_NAME
        self._embeddings_client: GoogleGenerativeAIEmbeddings | None = None
        self._configured: bool = False

        api_key = self._get_api_key()
        if api_key:
            try:
                self._embeddings_client = GoogleGenerativeAIEmbeddings(
                    model=self.model_name,
                    google_api_key=api_key,
                )
                self._configured = True
            except Exception as e:
                logger.error("Failed to initialize GoogleGenerativeAIEmbeddings: %s", e)
        else:
            logger.warning("EmbeddingService initialized without GOOGLE_API_KEY; embeddings disabled.")

    @staticmethod
    def _get_api_key() -> str | None:
        from os import getenv

        return getenv("GOOGLE_API_KEY")

    @property
    def is_configured(self) -> bool:
        return self._configured

    def embed_texts(self, texts: Iterable[str]) -> np.ndarray:
        """Embed multiple documents."""
        texts_list = list(texts)
        if not texts_list:
            return np.zeros((0, 0), dtype="float32")
        
        if not self._configured or not self._embeddings_client:
            raise RuntimeError("EmbeddingService is not configured (missing GOOGLE_API_KEY).")

        try:
            # embed_documents returns List[List[float]]
            embeddings = self._embeddings_client.embed_documents(texts_list)
            return np.array(embeddings, dtype="float32")
        except Exception as exc:
            logger.exception("Failed to embed texts: %s", exc)
            # Return empty array on failure to match previous behavior's fallback intent
            # though retriever handles exception, returning empty is safer if we catch here.
            # But the previous implementation let exceptions bubble up in some cases or handled them.
            # The retriever catches exceptions. Let's re-raise to let retriever handle it if needed,
            # or return empty if that's safer for the caller.
            # Previous code in retrieval caught exceptions.
            # Here we follow the pattern of creating the array.
            raise exc

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a single query into a 1D vector."""
        if not self._configured or not self._embeddings_client:
             raise RuntimeError("EmbeddingService is not configured (missing GOOGLE_API_KEY).")

        try:
            # embed_query returns List[float]
            vector = self._embeddings_client.embed_query(query)
            return np.array(vector, dtype="float32")
        except Exception as exc:
            logger.exception("Failed to embed query: %s", exc)
            raise exc

