from django.contrib import admin
from django.urls import include, path
from catalog.stages_rest import PublicAvailabilityView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("access.urls")),
    path("api/v1/venues/<uuid:venue_pk>/", include("catalog.urls")),
    path("api/v1/public/performances/<uuid:performance_pk>/availability/", PublicAvailabilityView.as_view()),
]
