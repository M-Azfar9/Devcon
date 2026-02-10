from __future__ import annotations
import logging
import uuid
from typing import List, Dict, Tuple
from datetime import timedelta

import numpy as np
from django.conf import settings
from django.db.models import QuerySet
from django.utils import timezone

from ..models import Session, GeneratedAgenda, NetworkingPreference
from .embedding_service import EmbeddingService
from .llm_service import LLMService

logger = logging.getLogger("chatbot")

class AgendaService:
    """
    Orchestrates Feature F15: Personalized Agenda Generator.
    
    1. Fetches Sessions & User Preferences.
    2. Computes similarity scores (User Interest Vector vs Session Vector).
    3. Solves CSP (Constraint Satisfaction Problem):
       - No time overlaps.
       - Maximizes total score.
    4. Generates LLM reasoning.
    """

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.llm_service = LLMService()

    def generate_agenda(self, user, event_id: str, tenant_id: str) -> GeneratedAgenda:
        """
        Main entry point to generate an agenda for a user.
        """
        # 1. Get User Profile & Embed
        try:
            pref = NetworkingPreference.objects.get(user=user, event_id=event_id, tenant_id=tenant_id)
            user_text = f"{pref.interests} {pref.role} {pref.industry} {pref.networking_goals}"
        except NetworkingPreference.DoesNotExist:
            user_text = "General Tech Conference" # Fallback if no profile
        
        user_vector = self.embedding_service.embed_query(user_text)

        # 2. Get All Sessions & Score
        sessions = list(Session.objects.filter(event_id=event_id, tenant_id=tenant_id))
        scored_sessions = []

        for session in sessions:
            score = self._calculate_relevance(user_vector, session)
            scored_sessions.append((score, session))
        
        # Sort by score desc
        scored_sessions.sort(key=lambda x: x[0], reverse=True)

        # 3. Constraint Solver (Greedy)
        selected_sessions = self._solve_schedule(scored_sessions)

        # 4. LLM Reasoning
        reasoning = self._generate_reasoning(user, selected_sessions)

        # 5. Save & Return
        agenda = GeneratedAgenda.objects.create(
            user=user,
            event_id=event_id,
            tenant_id=tenant_id,
            reasoning=reasoning
        )
        agenda.sessions.set(selected_sessions)
        return agenda

    def _calculate_relevance(self, user_vec: np.ndarray, session: Session) -> float:
        """
        Score = (Similarity * 0.7) + (Popularity * 0.3)
        """
        # If session has no embedding, use title/desc
        if not session.embedding:
            # On-the-fly embedding (slow, but robust for MVP)
            try:
                text = f"{session.title} {session.description}"
                vec = self.embedding_service.embed_query(text)
                # Cache it back to DB
                session.embedding = vec.tolist()
                session.save(update_fields=["embedding"])
            except Exception:
                return 0.0
        
        session_vec = np.array(session.embedding, dtype="float32")
        
        # Cosine Sim
        if user_vec.size > 0 and session_vec.size > 0:
            dot = np.dot(user_vec, session_vec)
            norm = np.linalg.norm(user_vec) * np.linalg.norm(session_vec)
            sim = dot / (norm + 1e-9)
        else:
            sim = 0.0

        # Popularity (Normalize rudimentary 0-100 score)
        pop_norm = min(session.popularity_score / 100.0, 1.0)

        # Weighted Sum
        return (sim * 0.7) + (pop_norm * 0.3)

    def _solve_schedule(self, scored_sessions: List[Tuple[float, Session]]) -> List[Session]:
        """
        Greedy algorithm: Iterate high-score sessions, add if no overlap.
        Hard Constraint: Time overlap.
        Soft Constraint: Buffer time (10 min).
        """
        schedule = []
        # Sort by chronological order for final output, but selection is based on score
        # Actually greedy selection iterates by score.
        
        for score, candidate in scored_sessions:
            if self._is_compatible(candidate, schedule):
                schedule.append(candidate)
        
        # Sort result chronologically
        schedule.sort(key=lambda s: s.start_time)
        return schedule

    def _is_compatible(self, candidate: Session, schedule: List[Session]) -> bool:
        """
        Check for time overlap with 10 min buffer.
        """
        BUFFER = timedelta(minutes=10)
        c_start = candidate.start_time - BUFFER
        c_end = candidate.end_time + BUFFER

        for existing in schedule:
            e_start = existing.start_time
            e_end = existing.end_time
            
            # Check overlap
            # (StartA <= EndB) and (EndA >= StartB)
            if (c_start < e_end) and (c_end > e_start):
                return False
        return True

    def _generate_reasoning(self, user, sessions: List[Session]) -> str:
        """
        Ask LLM to explain the schedule.
        """
        if not sessions or not self.llm_service.is_configured:
            return "Here is your personalized agenda based on your interests."

        titles = ", ".join([s.title for s in sessions])
        prompt = f"""
        I have selected these sessions for {user.username}: {titles}.
        
        Write a 2-sentence summary explaining why this agenda is perfect for them, focusing on the themes.
        Address the user directly as 'you'.
        """
        try:
            return self.llm_service.generate_answer("", prompt)
        except Exception:
            return "Here is your personalized agenda based on your interests."
