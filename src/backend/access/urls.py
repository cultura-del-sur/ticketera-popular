from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .rest import VenueViewSet, WorkspaceViewSet
from .session import csrf, sign_in, sign_out

router = SimpleRouter()
router.register("venues", VenueViewSet, basename="venue")
router.register("workspace", WorkspaceViewSet, basename="workspace")

urlpatterns = [
    path("session/csrf/", csrf),
    path("session/login/", sign_in),
    path("session/logout/", sign_out),
    path("", include(router.urls)),
]
