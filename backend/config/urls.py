from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("access.urls")),
    path("api/v1/venues/<uuid:venue_pk>/", include("catalog.urls")),
]
