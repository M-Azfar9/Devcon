from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RoutedDomain:
    """Represents the high-level domain selected in level-1 routing."""

    name: str  # schedule, sessions, speakers, venue, policies, faq


class DomainRouter:
    """
    Simple rule-based intent + domain classifier (Level 1 of Hierarchical RAG).

    This is intentionally lightweight and deterministic to keep latency low
    and avoid accidental cross-domain noise.
    """

    def route(self, query: str) -> RoutedDomain:
        text = query.lower()

        # Venue / navigation style queries
        if any(kw in text for kw in ["hall ", "room ", "venue", "where is", "floor", "stage", "auditorium"]):
            return RoutedDomain(name="venue")

        # Policies / rules
        if any(kw in text for kw in ["rule", "policy", "policies", "code of conduct", "refund", "cancellation"]):
            return RoutedDomain(name="policies")

        # Speaker-centric questions
        if any(kw in text for kw in ["speaker", "who is", "bio", "biography", "presenter"]):
            return RoutedDomain(name="speakers")

        # Schedule / session timing
        if any(
            kw in text
            for kw in [
                "schedule",
                "agenda",
                "when is",
                "what time",
                "start",
                "end time",
                "keynote",
                "session",
                "talk",
                "workshop",
            ]
        ):
            # Treat timing + listing as sessions domain
            return RoutedDomain(name="sessions")

        # Frequently asked misc questions
        if any(
            kw in text
            for kw in [
                "how do i",
                "can i",
                "is there",
                "what is the",
                "faq",
                "question",
            ]
        ):
            return RoutedDomain(name="faq")

        # Fallback: generic FAQ
        return RoutedDomain(name="faq")

