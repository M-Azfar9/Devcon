from __future__ import annotations

from rest_framework import serializers

from .models import ChatMessage


class ChatQueryRequestSerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=64)
    tenant_id = serializers.CharField(max_length=64)
    event_id = serializers.CharField(max_length=64)
    query = serializers.CharField()
    session_id = serializers.CharField(max_length=128)


class ChatQueryResponseSerializer(serializers.Serializer):
    answer = serializers.CharField()
    confidence = serializers.FloatField()
    source_type = serializers.ChoiceField(
        choices=["session", "speaker", "faq", "venue", "policy", "schedule", "other"],
    )


class ChatHistoryQuerySerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=64)
    tenant_id = serializers.CharField(max_length=64)
    event_id = serializers.CharField(max_length=64)
    session_id = serializers.CharField(max_length=128)


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ["id", "role", "content", "created_at"]


# --- Feature F13: Networking Serializers ---

class NetworkingPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NetworkingPreference
        fields = [
            "is_discoverable",
            "industry",
            "role",
            "interests",
            "bio",
            "networking_goals",
            "event_id",
            "tenant_id"
        ]
        read_only_fields = ["event_id", "tenant_id"]

    def create(self, validated_data):
        # Ensure user is attached
        validated_data["user"] = self.context["request"].user
        # In a real app, event_id/tenant_id might come from context/URL
        return super().create(validated_data)


class NetworkingMatchSerializer(serializers.ModelSerializer):
    # Expand matched user details
    match_name = serializers.CharField(source="match_user.get_full_name", read_only=True)
    match_email = serializers.EmailField(source="match_user.email", read_only=True)
    match_role = serializers.SerializerMethodField()
    match_industry = serializers.SerializerMethodField()

    class Meta:
        model = NetworkingMatch
        fields = [
            "match_name",
            "match_email",
            "match_role",
            "match_industry",
            "score",
            "match_reasons",
            "timestamp"
        ]

    def get_match_role(self, obj):
        # Optimization: Use select_related in viewset to avoid N+1
        try:
            return obj.match_user.networking_preference.role
        except NetworkingPreference.DoesNotExist:
            return ""

    def get_match_industry(self, obj):
        try:
            return obj.match_user.networking_preference.industry
        except NetworkingPreference.DoesNotExist:
            return ""


class HealthStatusSerializer(serializers.Serializer):
    vector_db_status = serializers.CharField()
    embedding_status = serializers.CharField()


# --- Feature F15: Agenda Generator Serializers ---

from .models import Session, GeneratedAgenda

class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = [
            "id", "title", "description", "start_time", "end_time", 
            "location", "capacity", "popularity_score"
        ]

class GeneratedAgendaSerializer(serializers.ModelSerializer):
    sessions = SessionSerializer(many=True, read_only=True)

    class Meta:
        model = GeneratedAgenda
        fields = ["id", "sessions", "reasoning", "created_at"]


# --- Feature F16: Session Recommendations Serializers ---

from .models import SessionRecommendation

class SessionRecommendationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SessionRecommendation
        fields = ["recommendations", "computed_at"]

