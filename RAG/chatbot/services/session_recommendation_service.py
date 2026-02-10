import logging
import datetime
from typing import List, Dict, Any, Tuple
from django.db.models import Count, Q
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.conf import settings
import numpy as np

# Try importing redis, handle if missing for dev/audit
try:
    import redis
except ImportError:
    redis = None

from ..models import (
    Session, 
    SessionRegistration, 
    SessionRecommendation, 
    NetworkingPreference
)
from .embedding_service import EmbeddingService

logger = logging.getLogger("chatbot")
User = get_user_model()

class SessionRecommendationService:
    """
    F16: Hybrid Session Recommendation Engine
    - Content-Based: Cosine similarity of user interest vs session embeddings.
    - Collaborative: 'Users who attended X also attended Y'.
    - Hybrid Score: 0.6 * Collab + 0.4 * Content.
    - Velocity Boost: Trending sessions (Redis).
    - Cold Start: Use declared interests.
    """

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.redis_client = None
        
        # Initialize Redis for Velocity Boost
        if redis:
            try:
                # Assuming standard localhost for now, or get from settings
                redis_url = getattr(settings, "REDIS_URL", "redis://localhost:6379/1")
                self.redis_client = redis.StrictRedis.from_url(redis_url)
            except Exception as e:
                logger.warning(f"Redis not available for Velocity Boost: {e}")

    def compute_recommendations(self, user, event_id: str, tenant_id: str) -> List[Dict]:
        """
        Main entry point. Returns list of recommended sessions with scores.
        """
        # 1. Check Cold Start (No regs, no likes - assuming regs for now)
        has_history = SessionRegistration.objects.filter(user=user, event_id=event_id).exists()
        
        if not has_history:
            logger.info(f"User {user.id} has no history. Using Cold Start logic.")
            return self._cold_start_recommendations(user, event_id)

        # 2. Collaborative Filtering (0.6)
        collab_scores = self._get_collaborative_scores(user, event_id)

        # 3. Content-Based Filtering (0.4)
        content_scores = self._get_content_based_scores(user, event_id)

        # 4. Hybrid Merge
        hybrid_scores = self._hybrid_merge(content_scores, collab_scores)

        # 5. Velocity Boost
        final_scores = self._apply_velocity_boost(hybrid_scores, event_id)

        # 6. Sort and Format
        recommendations = []
        sessions = Session.objects.filter(event_id=event_id, id__in=final_scores.keys())
        session_map = {str(s.id): s for s in sessions}

        for sess_id, score in final_scores.items():
            if sess_id not in session_map:
                continue
            session = session_map[sess_id]
            recommendations.append({
                "session_id": sess_id,
                "title": session.title,
                "score": round(score, 2),
                "reason": "Hybrid Recommendation" if score > 50 else "Related to your interests"
            })

        # Sort by score desc
        recommendations.sort(key=lambda x: x["score"], reverse=True)
        
        # Save to DB
        self._save_recommendations(user, event_id, tenant_id, recommendations)
        
        return recommendations

    def _get_content_based_scores(self, user, event_id) -> Dict[str, float]:
        """
        Build UserPreferenceVector from registered sessions and compare with candidates.
        """
        registered_sessions = Session.objects.filter(
            registrations__user=user, 
            registrations__event_id=event_id
        )
        
        if not registered_sessions.exists():
            return {}

        # 1. Average Session Embeddings -> User Vector
        vectors = []
        for s in registered_sessions:
            if s.embedding:
                vectors.append(s.embedding)
        
        if not vectors:
            return {}
            
        user_vec = np.mean(vectors, axis=0)
        
        # 2. Compare with all other sessions in event
        candidates = Session.objects.filter(event_id=event_id).exclude(registrations__user=user)
        scores = {}
        
        for cand in candidates:
            if not cand.embedding:
                continue
            cand_vec = np.array(cand.embedding, dtype="float32")
            
            # Cosine Sim
            dot = np.dot(user_vec, cand_vec)
            norm = np.linalg.norm(user_vec) * np.linalg.norm(cand_vec)
            sim = dot / (norm + 1e-9)
            
            # Normalize to 0-100
            scores[str(cand.id)] = float(max(0, sim) * 100)
            
        return scores

    def _get_collaborative_scores(self, user, event_id) -> Dict[str, float]:
        """
        'Users who attended X also attended Y'
        """
        # 1. Get sessions user attended
        user_session_ids = SessionRegistration.objects.filter(
            user=user, event_id=event_id
        ).values_list('session_id', flat=True)
        
        if not user_session_ids:
            return {}

        # 2. Find other users who attended these sessions
        similar_users = SessionRegistration.objects.filter(
            session_id__in=user_session_ids, 
            event_id=event_id
        ).exclude(user=user).values_list('user_id', flat=True).distinct()

        # 3. Find *other* sessions these users attended
        candidate_sessions = SessionRegistration.objects.filter(
            user_id__in=similar_users, 
            event_id=event_id
        ).exclude(session_id__in=user_session_ids).values('session_id').annotate(count=Count('user_id'))

        # 4. Score based on frequency (rudimentary)
        # Normalize by max frequency logic could be better, but simple linear for now
        scores = {}
        if not candidate_sessions:
            return scores

        max_count = max(item['count'] for item in candidate_sessions)
        
        for item in candidate_sessions:
            # Score 0-100 based on popularity among similar users
            raw_score = (item['count'] / max_count) * 100
            scores[str(item['session_id'])] = raw_score
            
        return scores

    def _hybrid_merge(self, content: Dict[str, float], collab: Dict[str, float]) -> Dict[str, float]:
        """
        Score = (0.6 * Collab) + (0.4 * Content)
        """
        all_ids = set(content.keys()) | set(collab.keys())
        final = {}
        for sid in all_ids:
            c_score = content.get(sid, 0.0)
            co_score = collab.get(sid, 0.0)
            final[sid] = (0.6 * co_score) + (0.4 * c_score)
        return final

    def _apply_velocity_boost(self, scores: Dict[str, float], event_id: str) -> Dict[str, float]:
        """
        Boost score if trending (velocity).
        """
        if not self.redis_client:
            return scores

        # Example Redis key: event:{id}:session:{id}:velocity
        # Simulating a boost retrieval
        for sid in scores:
            try:
                # Fake logic: Check Redis for a 'velocity' score 0-10
                # velocity = int(self.redis_client.get(f"velocity:{sid}") or 0)
                velocity = 0 # Placeholder implementation
                if velocity > 0:
                    scores[sid] += (velocity * 2) # Boost
            except Exception:
                pass
        return scores

    def _cold_start_recommendations(self, user, event_id: str) -> List[Dict]:
        """
        Fallback: Use declared interests (NetworkingPreference) -> Content-Based
        """
        try:
            pref = NetworkingPreference.objects.get(user=user, event_id=event_id)
            interests = pref.interests # "AI, Cloud, ..."
        except NetworkingPreference.DoesNotExist:
            return []

        if not interests:
            return []

        # Embed interests
        interest_vec = self.embedding_service.embed_query(interests)
        
        # Compare with all sessions
        candidates = Session.objects.filter(event_id=event_id)
        recommendations = []
        
        for cand in candidates:
            if not cand.embedding:
                continue
            cand_vec = np.array(cand.embedding, dtype="float32")
            
            dot = np.dot(interest_vec, cand_vec)
            norm = np.linalg.norm(interest_vec) * np.linalg.norm(cand_vec)
            sim = dot / (norm + 1e-9)
            
            score = float(max(0, sim) * 100)
            if score > 50: # Threshold
                recommendations.append({
                    "session_id": str(cand.id),
                    "title": cand.title,
                    "score": round(score, 2),
                    "reason": "Matches your interests"
                })
        
        recommendations.sort(key=lambda x: x["score"], reverse=True)
        return recommendations

    def _save_recommendations(self, user, event_id, tenant_id, recs):
        SessionRecommendation.objects.update_or_create(
            user=user,
            event_id=event_id,
            tenant_id=tenant_id,
            defaults={
                "recommendations": recs,
                "computed_at": timezone.now()
            }
        )
