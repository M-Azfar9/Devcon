from __future__ import annotations

import logging
from typing import Dict, List, Tuple

import numpy as np
from django.contrib.auth import get_user_model
from django.db.models import QuerySet

from ..models import NetworkingMatch, NetworkingPreference
from .embedding_service import EmbeddingService
from .llm_service import LLMService

logger = logging.getLogger("chatbot")
User = get_user_model()


class RecommendationService:
    """
    Orchestrates the AI-powered networking recommendation engine (Feature F13).
    
    Logic:
    1. Fetch discoverable users for an event.
    2. Compute pairwise similarity scores based on:
       - Industry (25%)
       - Interest Overlap (30% - Semantic)
       - Role/Career Stage (20%)
       - Goals Alignment (10%)
       - (Session overlap is not fully implemented yet, placeholder 15%)
    3. Generate conversation starters via Llama-4 for top matches.
    4. Persist top 10 matches per user.
    """

    def __init__(self) -> None:
        self.embedding_service = EmbeddingService()
        self.llm_service = LLMService()

    def compute_all_matches(self, event_id: str, tenant_id: str) -> int:
        """
        Main entry point. Computes and saves matches for ALL discoverable users in an event.
        Returns the number of matches created.
        """
        # 1. Fetch all discoverable profiles
        profiles = list(NetworkingPreference.objects.filter(
            event_id=event_id, 
            tenant_id=tenant_id, 
            is_discoverable=True
        ).select_related("user"))

        if len(profiles) < 2:
            logger.info("Not enough discoverable users to compute matches.", extra={"event_id": event_id})
            return 0

        # 2. Pre-compute embeddings for all profiles (bio + interests)
        # Combine "role + industry + interests + bio" for a rich semantic representation
        texts = [
            f"{p.role} in {p.industry}. Interests: {p.interests}. Bio: {p.bio}" 
            for p in profiles
        ]
        
        try:
            embeddings = self.embedding_service.embed_texts(texts)
        except Exception as e:
            logger.error(f"Failed to embed profiles: {e}")
            return 0

        matches_to_create = []

        # 3. Pairwise comparison
        # Optimization: indices are aligned with 'profiles' list
        for i, user_p in enumerate(profiles):
            user_matches: List[NetworkingMatch] = []
            
            for j, candidate_p in enumerate(profiles):
                if i == j:
                    continue  # Skip self
                
                # Calculate Score
                score, reasons = self._calculate_score(
                    user_p, candidate_p, 
                    embeddings[i], embeddings[j]
                )
                
                # We only keep matches with a minimal relevance, e.g., > 10%
                if score > 10.0:
                    match = NetworkingMatch(
                        user=user_p.user,
                        match_user=candidate_p.user,
                        event_id=event_id,
                        tenant_id=tenant_id,
                        score=score,
                        match_reasons=reasons
                    )
                    user_matches.append(match)

            # Sort by score desc and take top 10
            user_matches.sort(key=lambda x: x.score, reverse=True)
            top_10 = user_matches[:10]

            # Generate AI Conversation Starters for top 3 matches only (to save LLM tokens/latency)
            for k, match in enumerate(top_10):
                if k < 3 and self.llm_service.is_configured:
                    try:
                        starters = self._generate_conversation_starters(
                            match.user, 
                            match.match_user, 
                            profiles[i], 
                            # Find the profile for the match_user (inefficient in loop, but list is small)
                            next(p for p in profiles if p.user_id == match.match_user_id) 
                        )
                        match.match_reasons["conversation_starters"] = starters
                    except Exception as e:
                        logger.warning(f"Error generating starters: {e}")

            matches_to_create.extend(top_10)

        # 4. Bulk Insert (Atomic Transaction)
        # Delete old matches for this event to avoid stale data
        from django.db import transaction
        with transaction.atomic():
            NetworkingMatch.objects.filter(event_id=event_id, tenant_id=tenant_id).delete()
            NetworkingMatch.objects.bulk_create(matches_to_create, batch_size=100)

        logger.info(f"Computed {len(matches_to_create)} matches for event {event_id}")
        return len(matches_to_create)

    def _calculate_score(
        self, 
        p1: NetworkingPreference, 
        p2: NetworkingPreference,
        vec1: np.ndarray,
        vec2: np.ndarray
    ) -> Tuple[float, Dict]:
        """
        Weighted Hybrid Formula:
        - Industry Match (Exact or Fuzzy): 25%
        - Interest/Semantic Overlap (Vector Cosine): 30%
        - Role/Career Stage (fuzzy logic): 20%
        - Goals Alignment (Overlap): 10%
        - (Session overlap - Placeholder): 15%
        """
        score = 0.0
        details = {}

        # 1. Industry (25 points) - Simple string match for MVP
        if p1.industry and p2.industry and p1.industry.lower() == p2.industry.lower():
            score += 25.0
            details["industry_match"] = True
        
        # 2. Semantic/Interest Overlap (30 points)
        # Cosine similarity of the embeddings
        if vec1.size > 0 and vec2.size > 0:
            dot = np.dot(vec1, vec2)
            norm = np.linalg.norm(vec1) * np.linalg.norm(vec2)
            sim = dot / (norm + 1e-9) # Avoid div/0
            
            # Semantic score is usually 0.5 - 0.9 for relevant texts. Scale carefully.
            # Map 0.7-1.0 to full points? Let's take raw similarity * 30
            semantic_points = max(0.0, float(sim) * 30.0)
            score += semantic_points
            details["interest_score"] = round(semantic_points, 1)

        # 3. Role (20 points)
        if p1.role and p2.role and p1.role.lower() == p2.role.lower():
             score += 20.0
        
        # 4. Goals (10 points) - Set intersection
        goals1 = set(p1.networking_goals)
        goals2 = set(p2.networking_goals)
        if goals1 and goals2:
            common = goals1.intersection(goals2)
            if common:
                score += 10.0
                details["common_goals"] = list(common)

        # 5. Session Overlap (15 points) - Placeholder
        # In a real app, we'd enable this by checking SessionRegistration models
        # For now, we leave it at 0 or add a random jitter for demo uniqueness
        
        return round(score, 1), details

    def _generate_conversation_starters(
        self, 
        u1, u2, 
        p1: NetworkingPreference, 
        p2: NetworkingPreference
    ) -> List[str]:
        """
        Uses Llama-4 via LLMService to generate 2 icebreakers.
        """
        prompt = f"""
        Generate 2 professional and friendly conversation starters for two conference attendees meeting for the first time.
        
        Attendee 1 ({u1.first_name}): {p1.role} in {p1.industry}. Bio: {p1.bio}. Interests: {p1.interests}.
        Attendee 2 ({u2.first_name}): {p2.role} in {p2.industry}. Bio: {p2.bio}. Interests: {p2.interests}.
        
        Response format: Just the 2 questions or statements, bulleted. No preamble.
        """
        try:
            response = self.llm_service.generate_answer(context="", question=prompt)
            # Cleanup response
            lines = [line.strip("- *") for line in response.split('\n') if line.strip()]
            return lines[:2]
        except Exception:
            return ["Hi! I noticed we work in the same industry.", "Are you enjoying the event so far?"]
