from django.conf import settings
from django.contrib import admin
from django.urls import include, path

# Admin's "View site" link opens the React app instead of a 404
admin.site.site_url = settings.FRONTEND_BASE_URL

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("trips.urls")),
    path("api/agents/", include("agents.urls")),
    path("api/guides/", include("guides.urls")),
]
