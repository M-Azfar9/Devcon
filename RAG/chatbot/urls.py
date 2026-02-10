from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"networking", views.NetworkingViewSet, basename="networking")
router.register(r"agenda", views.AgendaViewSet, basename="agenda")
router.register(r"recommendations", views.SessionRecommendationViewSet, basename="recommendations")

urlpatterns = [
    path("query", views.chat_query, name="chat-query"),
    path("history", views.chat_history, name="chat-history"),
    path("health", views.chat_health, name="chat-health"),
    path("", include(router.urls)),
]

