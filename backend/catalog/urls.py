from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .rest import EventViewSet
from .performances_rest import PerformanceViewSet
from .stages_rest import SalesStageView

router = SimpleRouter()
router.register("events", EventViewSet, basename="event")
performance_router = SimpleRouter()
performance_router.register("performances", PerformanceViewSet, basename="performance")

urlpatterns = [
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/sales-stages/", SalesStageView.as_view()),
    path("events/<uuid:event_pk>/", include(performance_router.urls)),
    path("", include(router.urls)),
]
