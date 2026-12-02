from django.urls import path

from .api.views import GuideDetailView, GuideListCreateView, GuideSearchView

urlpatterns = [
    path("", GuideListCreateView.as_view(), name="guide-list"),
    path("search/", GuideSearchView.as_view(), name="guide-search"),
    path("<int:pk>/", GuideDetailView.as_view(), name="guide-detail"),
]
