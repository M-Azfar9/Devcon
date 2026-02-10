from __future__ import annotations

import logging
from textwrap import dedent

from django.conf import settings
from langchain_huggingface import HuggingFaceEndpoint

logger = logging.getLogger("chatbot")


class LLMService:
    """
    Wrapper around a HuggingFace-hosted conversational LLM via LangChain.

    The model is configured via settings.LLM_MODEL_ID and uses a small,
    conservative generation config to optimize for latency and reduce
    hallucinations.
    """

    def __init__(self) -> None:
        from os import getenv

        self.model_id: str = settings.LLM_MODEL_ID
        self._api_token: str | None = getenv("HF_API_TOKEN")
        self._llm: HuggingFaceEndpoint | None = None

        if self._api_token:
            try:
                self._llm = HuggingFaceEndpoint(
                    repo_id=self.model_id,
                    huggingfacehub_api_token=self._api_token,
                    max_new_tokens=256,
                    temperature=0.2,
                    top_p=0.9,
                    # repetition_penalty is not directly exposed in init in some versions but passed via model_kwargs or task params.
                    # HuggingFaceEndpoint accepts **kwargs that are passed to the client.
                    repetition_penalty=1.1,
                    task="text-generation",
                )
            except Exception as e:
                logger.error("Failed to initialize HuggingFaceEndpoint: %s", e)
        else:
            logger.warning("LLMService initialized without HF_API_TOKEN; LLM calls disabled.")

    @property
    def is_configured(self) -> bool:
        return self._llm is not None

    def generate_answer(self, context: str, question: str) -> str:
        """
        Generate a short, factual answer using only the provided context.

        If the answer is not clearly present in the context, the model is
        instructed to say: "I don't have that information for this event."
        """
        if not self.is_configured or not self._llm:
            raise RuntimeError("LLMService is not configured (missing HF_API_TOKEN).")

        prompt = dedent(
            f"""
            You are EventBot, an AI assistant for a single event.

            Rules:
            - You can ONLY use the information in the context below.
            - You must NOT use any outside or general knowledge.
            - If the context does not clearly contain the answer, reply exactly:
              "I don't have that information for this event."
            - Keep answers short, clear, and friendly.
            - If the question is ambiguous, ask ONE short clarifying question instead of guessing.

            Context:
            {context}

            User question: {question}

            Answer:
            """
        ).strip()

        try:
            # invoke returns a string
            completion = self._llm.invoke(prompt)
            return completion.strip()
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM generation failed: %s", exc)
            raise

