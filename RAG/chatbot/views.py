from __future__ import annotations

import logging
from typing import Any

from django.http import JsonResponse
from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework import status

from .serializers import (
    ChatQueryRequestSerializer,
    ChatQueryResponseSerializer,
    ChatHistoryQuerySerializer,
    ChatMessageSerializer,
    HealthStatusSerializer,
)
from .services.chat_service import ChatService
from .models import ChatSession, ChatMessage

logger = logging.getLogger("chatbot")

_chat_service: ChatService | None = None


def get_chat_service() -> ChatService:
    global _chat_service
    if _chat_service is None:
        _chat_service = ChatService()
    return _chat_service


@api_view(["POST"])
def chat_query(request: Request) -> Response:
    """
    POST /chat/query

    Stateless API that performs hierarchical + hybrid RAG over event-scoped
    data and returns a short, factual answer.
    """
    serializer = ChatQueryRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data

    user_id = payload["user_id"]
    tenant_id = payload["tenant_id"]
    event_id = payload["event_id"]
    query = payload["query"]
    session_id = payload["session_id"]

    logger.info(
        "chat_query_received",
        extra={"tenant_id": tenant_id, "event_id": event_id, "user_id": user_id},
    )

    result = get_chat_service().handle_query(
        user_id=user_id,
        tenant_id=tenant_id,
        event_id=event_id,
        query=query,
        session_id=session_id,
    )

    response_serializer = ChatQueryResponseSerializer(data=result)
    response_serializer.is_valid(raise_exception=True)

    return Response(response_serializer.data, status=status.HTTP_200_OK)


@api_view(["GET"])
def chat_history(request: Request) -> Response:
    """
    GET /chat/history

    Returns chronological chat history for a given session within a specific
    tenant + event context.
    """
    serializer = ChatHistoryQuerySerializer(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data

    tenant_id = payload["tenant_id"]
    event_id = payload["event_id"]
    user_id = payload["user_id"]
    session_id = payload["session_id"]

    try:
        session = ChatSession.objects.get(
            tenant_id=tenant_id, event_id=event_id, session_id=session_id, user_id=user_id
        )
    except ChatSession.DoesNotExist:
        return Response([], status=status.HTTP_200_OK)

    messages = ChatMessage.objects.filter(
        session=session,
        tenant_id=tenant_id,
        event_id=event_id,
        user_id=user_id,
    ).order_by("created_at")

    data = ChatMessageSerializer(messages, many=True).data
    return Response(data, status=status.HTTP_200_OK)


@api_view(["GET"])
def chat_health(request: Request) -> Response:
    """
    GET /chat/health

    Lightweight health check endpoint.
    This does not call external providers on every request to keep it fast,
    but verifies basic configuration and local vector/keyword backends.
    """

    status_dict: dict[str, str] = get_chat_service().health_check()

    serializer = HealthStatusSerializer(data=status_dict)
    serializer.is_valid(raise_exception=True)

    return Response(serializer.data, status=status.HTTP_200_OK)


# --- Feature F13: Networking Views ---

from rest_framework import viewsets, mixins
from rest_framework.decorators import action
from drf_spectacular.utils import extend_schema, OpenApiParameter

from .models import NetworkingPreference, NetworkingMatch
from .serializers import NetworkingPreferenceSerializer, NetworkingMatchSerializer


class NetworkingViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet
):
    """
    API for AI-Powered Networking Recommendations.
    """
    # Optimized queryset
    queryset = NetworkingPreference.objects.all()
    serializer_class = NetworkingPreferenceSerializer

    def get_queryset(self):
        # User can only see their own preference
        return NetworkingPreference.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @extend_schema(
        summary="Get User's Networking Preference",
        description="Retrieve the current user's networking settings for a specific event.",
        parameters=[
            OpenApiParameter("event_id", description="Event ID", required=True, type=str),
            OpenApiParameter("tenant_id", description="Tenant ID", required=True, type=str),
        ],
        responses={200: NetworkingPreferenceSerializer}
    )
    @action(detail=False, methods=["GET"], url_path="preference")
    def my_preference(self, request):
        event_id = request.query_params.get("event_id")
        tenant_id = request.query_params.get("tenant_id")
        
        if not event_id or not tenant_id:
            return Response(
                {"error": "event_id and tenant_id are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            pref = NetworkingPreference.objects.get(
                user=request.user, 
                event_id=event_id, 
                tenant_id=tenant_id
            )
            serializer = self.get_serializer(pref)
            return Response(serializer.data)
        except NetworkingPreference.DoesNotExist:
            return Response({"detail": "Preference not found."}, status=status.HTTP_404_NOT_FOUND)

    @extend_schema(
        summary="Get Top 10 Networking Matches",
        description="Returns pre-calculated AI recommendations for the user.",
        parameters=[
            OpenApiParameter("event_id", description="Event ID", required=True, type=str),
            OpenApiParameter("tenant_id", description="Tenant ID", required=True, type=str),
        ],
        responses={200: NetworkingMatchSerializer(many=True)}
    )
    @action(detail=False, methods=["GET"], url_path="matches")
    def matches(self, request):
        event_id = request.query_params.get("event_id")
        tenant_id = request.query_params.get("tenant_id")

        if not event_id or not tenant_id:
             return Response(
                {"error": "event_id and tenant_id are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        matches = NetworkingMatch.objects.filter(
            user=request.user,
            event_id=event_id,
            tenant_id=tenant_id
        ).select_related("match_user__networking_preference").order_by("-score")[:10]

        serializer = NetworkingMatchSerializer(matches, many=True)
        return Response(serializer.data)


# --- Feature F15: Agenda Generator Views ---

from .models import Session, GeneratedAgenda
from .serializers import SessionSerializer, GeneratedAgendaSerializer
from .tasks import generate_user_agenda_task

class AgendaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API for Personalized Agenda Generator.
    """
    serializer_class = GeneratedAgendaSerializer

    def get_queryset(self):
        return GeneratedAgenda.objects.filter(user=self.request.user)

    @extend_schema(
        summary="Get My Generated Agenda",
        description="Retrieve the latest AI-generated agenda for an event.",
        parameters=[
            OpenApiParameter("event_id", description="Event ID", required=True, type=str),
            OpenApiParameter("tenant_id", description="Tenant ID", required=True, type=str),
        ],
        responses={200: GeneratedAgendaSerializer}
    )
    @action(detail=False, methods=["GET"], url_path="my-agenda")
    def my_agenda(self, request):
        event_id = request.query_params.get("event_id")
        tenant_id = request.query_params.get("tenant_id")
        
        if not event_id or not tenant_id:
            return Response(
                {"error": "event_id and tenant_id are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get latest agenda
        agenda = GeneratedAgenda.objects.filter(
            user=request.user, 
            event_id=event_id, 
            tenant_id=tenant_id
        ).first()

        if not agenda:
            return Response({"detail": "No agenda found. Generate one first."}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.get_serializer(agenda)
        return Response(serializer.data)

    @extend_schema(
        summary="Trigger Agenda Generation",
        description="Starts the background task to generate a personalized agenda.",
        parameters=[
            OpenApiParameter("event_id", description="Event ID", required=True, type=str),
            OpenApiParameter("tenant_id", description="Tenant ID", required=True, type=str),
        ],
        responses={202: None}
    )
    @action(detail=False, methods=["POST"], url_path="generate")
    def generate(self, request):
        event_id = request.query_params.get("event_id")
        tenant_id = request.query_params.get("tenant_id")
        
        if not event_id or not tenant_id:
            return Response(
                {"error": "event_id and tenant_id are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Trigger Celery Task
        generate_user_agenda_task.delay(request.user.id, event_id, tenant_id)
        
        return Response(
            {"message": "Agenda generation started. Check back in a few moments."}, 
            status=status.HTTP_202_ACCEPTED
        )


# --- Feature F16: Session Recommendation Views ---

from .models import SessionRecommendation
from .serializers import SessionRecommendationSerializer
from .tasks import compute_session_recommendations_task

class SessionRecommendationViewSet(viewsets.GenericViewSet):
    """
    API for Session Recommendation Engine (Hybrid).
    """
    serializer_class = SessionRecommendationSerializer

    def get_queryset(self):
        return SessionRecommendation.objects.filter(user=self.request.user)

    @extend_schema(
        summary="Get Session Recommendations",
        description="Returns ranked hybrid recommendations (Content + Collaborative + Trending).",
        parameters=[
            OpenApiParameter("event_id", description="Event ID", required=True, type=str),
            OpenApiParameter("tenant_id", description="Tenant ID", required=True, type=str),
            OpenApiParameter("context", description="Filter context (personalized/trending)", required=False, type=str),
        ],
        responses={200: SessionRecommendationSerializer}
    )
    @action(detail=False, methods=["GET"], url_path="sessions")
    def sessions(self, request):
        event_id = request.query_params.get("event_id")
        tenant_id = request.query_params.get("tenant_id")
        context = request.query_params.get("context", "personalized")

        if not event_id or not tenant_id:
             return Response(
                {"error": "event_id and tenant_id are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Try to get pre-computed
        rec = SessionRecommendation.objects.filter(
            user=request.user,
            event_id=event_id,
            tenant_id=tenant_id
        ).order_by("-computed_at").first()

        if not rec:
            # Fallback: Trigger computation synchronously for now (or return empty with 202)
            # For strict <200ms requirement, we should return empty + trigger async
            # But for first-time demo, let's trigger async and return empty
            compute_session_recommendations_task.delay(event_id, tenant_id)
            return Response(
                {"recommendations": [], "message": "Computing recommendations... check back soon."},
                status=status.HTTP_202_ACCEPTED
            )

        serializer = self.get_serializer(rec)
        data = serializer.data
        
        # Simple client-side filter simulation if 'context' was passed
        # In real engine, we might store separate recommendations
        if context == "trending":
            # Just return top 3
             data["recommendations"] = data["recommendations"][:3]

        return Response(data)

