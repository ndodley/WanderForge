from django.urls import path

from .api.views import PlanTripView, ReviseTripView

urlpatterns = [
    path("plan/", PlanTripView.as_view(), name="plan_trip"),
    path("trips/<int:pk>/revise/", ReviseTripView.as_view(), name="revise_trip"),
]
