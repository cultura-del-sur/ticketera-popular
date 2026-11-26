from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .rest import EventViewSet

router = SimpleRouter()
router.register("events", EventViewSet, basename="event")

urlpatterns = [path("", include(router.urls))]
