from rest_framework import permissions, viewsets
from rest_framework.response import Response

from . import performances
from .rest import _run


class PerformanceViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request, venue_pk=None, event_pk=None):
        result = _run(lambda: [performances.performance_data(item) for item in performances.list_performances(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"),
        )])
        return result if isinstance(result, Response) else Response(result, headers={"Cache-Control": "no-store"})

    def retrieve(self, request, pk=None, venue_pk=None, event_pk=None):
        result = _run(lambda: performances.performance_data(performances.get_performance(
            actor=request.user, venue_id=venue_pk, event_id=event_pk, performance_id=pk,
            active_venue_id=request.session.get("active_venue_id"),
        )))
        return result if isinstance(result, Response) else Response(result, headers={"Cache-Control": "no-store"})

    def create(self, request, venue_pk=None, event_pk=None):
        result = _run(lambda: performances.performance_data(performances.save_performance(
            actor=request.user, venue_id=venue_pk, event_id=event_pk, data=request.data,
            active_venue_id=request.session.get("active_venue_id"),
        )))
        return result if isinstance(result, Response) else Response(result, status=201, headers={"Cache-Control": "no-store"})

    def partial_update(self, request, pk=None, venue_pk=None, event_pk=None):
        result = _run(lambda: performances.performance_data(performances.save_performance(
            actor=request.user, venue_id=venue_pk, event_id=event_pk, performance_id=pk,
            data=request.data, active_venue_id=request.session.get("active_venue_id"),
        )))
        return result if isinstance(result, Response) else Response(result, headers={"Cache-Control": "no-store"})
