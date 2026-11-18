from django.urls import path

from .api.views import PlanTripView

urlpatterns = [
    path("plan/", PlanTripView.as_view(), name="plan_trip"),
]
