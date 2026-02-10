from __future__ import annotations

import uuid
from django.db import models


class DocumentChunk(models.Model):
    """
    A single chunk of event knowledge used for RAG retrieval.

    This is the *only* persisted RAG content and is strictly scoped
    by tenant_id and event_id to guarantee multi-tenant isolation.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.CharField(max_length=64, db_index=True)
    event_id = models.CharField(max_length=64, db_index=True)

    document_type = models.CharField(
        max_length=32,
        db_index=True,
        help_text="High-level type: schedule / sessions / speakers / venue / policies / faq / other",
    )
    section = models.CharField(
        max_length=128,
        blank=True,
        help_text="Logical section within the document (e.g. track name, room, heading).",
    )
    source_id = models.CharField(
        max_length=128,
        blank=True,
        help_text="Optional identifier of the upstream source (session id, speaker id, etc.).",
    )
    source_filename = models.CharField(
        max_length=255,
        blank=True,
        help_text="Original file name for organizer-uploaded documents.",
    )

    content = models.TextField()

    # Simple numeric quality score to help ranking / debugging.
    quality_score = models.FloatField(default=1.0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["tenant_id", "event_id", "document_type"]),
        ]
        ordering = ["tenant_id", "event_id", "document_type", "section"]

    def __str__(self) -> str:
        return f"{self.tenant_id}/{self.event_id} [{self.document_type}] {self.section}"


class ChatSession(models.Model):
    """
    Logical chat session between a user and the event chatbot.

    The API is stateless; session_id is simply a correlation id so that
    clients can request history when needed.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_id = models.CharField(max_length=128, db_index=True)
    user_id = models.CharField(max_length=64, db_index=True)
    tenant_id = models.CharField(max_length=64, db_index=True)
    event_id = models.CharField(max_length=64, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["tenant_id", "event_id", "session_id"]),
        ]


class ChatMessage(models.Model):
    """
    Stored messages for optional per-session history retrieval.
    """

    ROLE_USER = "user"
    ROLE_ASSISTANT = "assistant"

    ROLE_CHOICES = [
        (ROLE_USER, "User"),
        (ROLE_ASSISTANT, "Assistant"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="messages")

    role = models.CharField(max_length=16, choices=ROLE_CHOICES)
    content = models.TextField()

    # Duplicate these for faster filtering and tenant isolation guarantees.
    user_id = models.CharField(max_length=64, db_index=True)
    tenant_id = models.CharField(max_length=64, db_index=True)
    event_id = models.CharField(max_length=64, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class RetrievalLog(models.Model):
    """
    Internal logging of retrieval behaviour for observability and debugging.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    query = models.TextField()
    user_id = models.CharField(max_length=64)
    tenant_id = models.CharField(max_length=64, db_index=True)
    event_id = models.CharField(max_length=64, db_index=True)

    domain = models.CharField(max_length=32, help_text="Routed domain (schedule/sessions/...)", db_index=True)
    retrieval_strategy = models.CharField(
        max_length=32,
        help_text="Always 'hierarchical_hybrid' for this implementation.",
        default="hierarchical_hybrid",
    )

    # Simple JSON payload capturing the ranked chunks and scores.
    payload = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)


    class Meta:
        indexes = [
            models.Index(fields=["tenant_id", "event_id", "domain"]),
        ]


# --- Feature F13: Networking Recommendations ---

class NetworkingPreference(models.Model):
    """
    Stores user preferences for AI-powered networking recommendations.
    One-to-One with the auth User model.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE, related_name="networking_preference")
    
    # Scoped per event to allow different personas/goals per event
    event_id = models.CharField(max_length=64, db_index=True)
    tenant_id = models.CharField(max_length=64, db_index=True)

    is_discoverable = models.BooleanField(default=False, help_text="Opt-in to networking recommendations.")
    
    industry = models.CharField(max_length=128, blank=True)
    role = models.CharField(max_length=128, blank=True)
    interests = models.TextField(blank=True, help_text="Comma-separated interests or keywords.")
    bio = models.TextField(blank=True)
    
    # Store goals as JSON list: ["Hiring", "Investing", "Job Hunting"]
    networking_goals = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["tenant_id", "event_id", "is_discoverable"]),
        ]


class NetworkingMatch(models.Model):
    """
    Persists computed networking matches between two users.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="networking_matches")
    match_user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="matched_by_others")
    
    event_id = models.CharField(max_length=64, db_index=True)
    tenant_id = models.CharField(max_length=64, db_index=True)

    score = models.FloatField(help_text="Similarity score between 0.0 and 100.0")
    
    # JSON breakdown: 
    # {
    #   "factors": {"industry": 25, "interests": 15, ...},
    #   "conversation_starters": ["..."]
    # }
    match_reasons = models.JSONField(default=dict)
    
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "match_user", "event_id")
        indexes = [
            models.Index(fields=["user", "event_id", "score"]),
        ]

# --- Feature F15: Personalized Agenda Generator ---

class Session(models.Model):
    """
    Represents a conference session (P0 for Agenda Generator).
    Source of truth for scheduling.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.CharField(max_length=64, db_index=True)
    event_id = models.CharField(max_length=64, db_index=True)

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    location = models.CharField(max_length=255, help_text="Room name or ID.")
    
    capacity = models.IntegerField(default=100)
    popularity_score = models.FloatField(default=0.0, help_text="Computed trending score from registrations.")

    embedding = models.JSONField(default=list, blank=True, help_text="Vector embedding for similarity search.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["start_time"]
        indexes = [
            models.Index(fields=["tenant_id", "event_id", "start_time"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.start_time})"


class GeneratedAgenda(models.Model):
    """
    Stores the AI-generated agenda for a specific user and event.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="generated_agendas")
    
    tenant_id = models.CharField(max_length=64, db_index=True)
    event_id = models.CharField(max_length=64, db_index=True)

    sessions = models.ManyToManyField(Session, related_name="agendas")
    reasoning = models.TextField(blank=True, help_text="AI explanation for why this agenda was chosen.")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "event_id"]),
        ]


# --- Feature F16: Session Recommendation Engine ---

class SessionRegistration(models.Model):
    """
    Tracks user attendance/registration for collaborative filtering.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="session_registrations")
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="registrations")
    
    tenant_id = models.CharField(max_length=64, db_index=True)
    event_id = models.CharField(max_length=64, db_index=True)

    registered_at = models.DateTimeField(auto_now_add=True)
    attended = models.BooleanField(default=False)

    class Meta:
        # Prevent double registration
        unique_together = ("user", "session")
        indexes = [
            models.Index(fields=["tenant_id", "event_id", "user"]),
            models.Index(fields=["tenant_id", "event_id", "session"]),
        ]

class SessionRecommendation(models.Model):
    """
    Stores pre-computed hybrid recommendations for fast retrieval.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="session_recommendations")
    
    tenant_id = models.CharField(max_length=64, db_index=True)
    event_id = models.CharField(max_length=64, db_index=True)

    # JSON Structure: [{"session_id": "...", "score": 85.5, "reason": "Trending"}, ...]
    recommendations = models.JSONField(default=list)
    
    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["tenant_id", "event_id", "user"]),
        ]

