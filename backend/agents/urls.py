from django.urls import path

from .api.views import (
    AIUsageView, ModelChoicesView, PlanTripStreamView, PlanTripView, ReviseTripStreamView, ReviseTripView,
)

urlpatterns = [
    path("models/", ModelChoicesView.as_view(), name="model_choices"),  # model picker
    path("usage/", AIUsageView.as_view(), name="ai_usage"),             # today's AI use and limits (Phase 3)
    path("plan/", PlanTripView.as_view(), name="plan_trip"),
    path("trips/<int:pk>/revise/", ReviseTripView.as_view(), name="revise_trip"),
    # Live progress (Step A7): same work, streamed as Server-Sent Events
    path("plan/stream/", PlanTripStreamView.as_view(), name="plan_trip_stream"),
    path("trips/<int:pk>/revise/stream/", ReviseTripStreamView.as_view(), name="revise_trip_stream"),
]
