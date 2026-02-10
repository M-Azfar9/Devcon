from celery import shared_task
from django.conf import settings
import logging

from .services.recommendation_service import RecommendationService

logger = logging.getLogger("chatbot")

@shared_task
def compute_event_recommendations_task(event_id: str, tenant_id: str):
    """
    Background job to recalculate networking matches for an entire event.
    Should be triggered:
    1. Periodically (e.g., every hour via celery beat)
    2. On demand by organizer (not implemented yet)
    """
    logger.info(f"Starting recommendation task for event {event_id}...")
    try:
        service = RecommendationService()
        count = service.compute_all_matches(event_id=event_id, tenant_id=tenant_id)
        logger.info(f"Successfully computed {count} matches for event {event_id}.")
        return count
    except Exception as e:
        logger.exception(f"Failed to compute recommendations for event {event_id}: {e}")
        raise e


# --- Feature F15: Agenda Generation ---

@shared_task
def generate_user_agenda_task(user_id: str, event_id: str, tenant_id: str) -> str:
    """
    Background job to generate a personalized agenda for a user.
    """
    from django.contrib.auth import get_user_model
    from .services.agenda_service import AgendaService

    User = get_user_model()
    try:
        user = User.objects.get(pk=user_id)
        service = AgendaService()
        agenda = service.generate_agenda(user, event_id, tenant_id)
        return f"Agenda generated with {agenda.sessions.count()} sessions."
    except Exception as e:
        logger.error(f"Failed to generate agenda for user {user_id}: {e}")
        return f"Failed: {e}"


# --- Feature F16: Session Recommendations ---

@shared_task
def compute_session_recommendations_task(event_id: str, tenant_id: str):
    """
    Background job to pre-compute session recommendations for all users.
    Should run every 30 mins via Celery Beat.
    """
    from django.contrib.auth import get_user_model
    from .services.session_recommendation_service import SessionRecommendationService

    User = get_user_model()
    service = SessionRecommendationService()
    
    logger.info(f"Starting session recommendation task for event {event_id}...")
    
    # In a real app, chunk this or iterate efficiently
    users = User.objects.all() 
    count = 0
    
    for user in users:
        try:
            service.compute_recommendations(user, event_id, tenant_id)
            count += 1
        except Exception as e:
            logger.error(f"Failed to compute recommendations for user {user.id}: {e}")
            
    logger.info(f"Computed recommendations for {count} users.")
    return count
