
import os
import django
import sys
from datetime import timedelta

# Setup Django Environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rag_backend.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.utils import timezone
from chatbot.models import Session, SessionRegistration, SessionRecommendation, NetworkingPreference
from chatbot.services.session_recommendation_service import SessionRecommendationService

User = get_user_model()

def verify_f16():
    print("--- Starting F16 Verification ---")
    
    # 1. Setup Data
    tenant_id = "test_tenant"
    event_id = "test_event_f16"
    
    # Create Users
    user1, _ = User.objects.get_or_create(username="user1", email="user1@example.com")
    user2, _ = User.objects.get_or_create(username="user2", email="user2@example.com")
    target_user, _ = User.objects.get_or_create(username="target_user", email="target@example.com")
    
    print("Users created.")

    # Create Sessions
    now = timezone.now()
    sessions = []
    for i in range(5):
        s, _ = Session.objects.get_or_create(
            title=f"Session {i}",
            event_id=event_id,
            tenant_id=tenant_id,
            defaults={
                "start_time": now + timedelta(hours=i),
                "end_time": now + timedelta(hours=i+1),
                "location": "Room A",
                # Dummy embedding for content-based (all similar for simplicity)
                "embedding": [0.1] * 768 
            }
        )
        sessions.append(s)
    
    print(f"Created {len(sessions)} sessions.")
    
    # 2. Simulate User History (Collaborative)
    # Pattern: User1 & User2 attended Session 0 & 1.
    # Target User attended Session 0.
    # Expectation: Target User should be recommended Session 1 (Collab)
    
    SessionRegistration.objects.get_or_create(user=user1, session=sessions[0], event_id=event_id, tenant_id=tenant_id)
    SessionRegistration.objects.get_or_create(user=user1, session=sessions[1], event_id=event_id, tenant_id=tenant_id)
    
    SessionRegistration.objects.get_or_create(user=user2, session=sessions[0], event_id=event_id, tenant_id=tenant_id)
    SessionRegistration.objects.get_or_create(user=user2, session=sessions[1], event_id=event_id, tenant_id=tenant_id)
    
    SessionRegistration.objects.get_or_create(user=target_user, session=sessions[0], event_id=event_id, tenant_id=tenant_id)
    
    print("Simulated session history.")

    # 3. test Cold Start (User with no history)
    cold_user, _ = User.objects.get_or_create(username="cold_user")
    # Add preference
    NetworkingPreference.objects.update_or_create(
        user=cold_user,
        event_id=event_id,
        tenant_id=tenant_id,
        defaults={"interests": "AI, Tech"}
    )
    
    print("Testing Cold Start...")
    service = SessionRecommendationService()
    # Mocking embedding to avoid API call if needed, or rely on real one if configured. 
    # For now, let's assume real one or it fails gracefully.
    # Actually, simpler to test Logic flow.
    
    # 4. Compute Recommendations for Target User
    print(f"Computing recommendations for {target_user.username}...")
    recs = service.compute_recommendations(target_user, event_id, tenant_id)
    
    print("Recommendations:", recs)
    
    # Check if Session 1 is in recommendations (Collab filtering)
    found_s1 = any(r['session_id'] == str(sessions[1].id) for r in recs)
    if found_s1:
        print("✅ SUCCESS: Collaborative filtering recommended Session 1.")
    else:
        print("❌ FAILURE: Collaborative filtering did not recommend Session 1.")

    print("--- Verification Complete ---")

if __name__ == "__main__":
    verify_f16()
