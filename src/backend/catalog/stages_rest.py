"""Thin REST adapter for a performance's timed sales stages."""

from zoneinfo import ZoneInfo

from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from pricing.money import money_string
from access.services import AccessDenied

from . import stages
from .performances import get_performance


def stage_data(stage):
    zone = ZoneInfo(stage.performance.event.venue.timezone)
    return {
        "id": str(stage.id), "position": stage.position,
        "opens_at": stage.opens_at.isoformat(),
        "opens_at_local": stage.opens_at.astimezone(zone).strftime("%Y-%m-%dT%H:%M"),
        "price": money_string(stage.price), "allocation": stage.allocation,
        "claimed_quantity": stage.claimed_quantity,
    }


def availability_data(result, *, venue_timezone=None):
    serialized = {
        **result,
        "price": money_string(result["price"]),
        "active_stage_id": str(result["active_stage_id"]) if result["active_stage_id"] else None,
        "next_opens_at": result["next_opens_at"].isoformat() if result["next_opens_at"] else None,
    }
    if venue_timezone is not None:
        serialized["next_opens_at_local"] = (
            result["next_opens_at"].astimezone(ZoneInfo(venue_timezone)).strftime("%Y-%m-%dT%H:%M")
            if result["next_opens_at"] else None
        )
    return serialized


class SalesStageView(APIView):
    permission_classes = [IsAuthenticated]

    def _response(self, request, venue_pk, event_pk, performance_pk, *, update=False):
        scope = {
            "actor": request.user,
            "venue_id": venue_pk,
            "event_id": event_pk,
            "performance_id": performance_pk,
            "active_venue_id": request.session.get("active_venue_id"),
        }
        try:
            configured = (stages.replace_sales_stages(**scope, data=request.data)
                          if update else stages.list_sales_stages(**scope))
            performance = get_performance(**scope)
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        except stages.StageValidationError as error:
            return Response({"code": "invalid_request", "message": str(error),
                             "fields": error.fields}, status=400)
        return Response({
            "stages": [stage_data(stage) for stage in configured],
            "availability": availability_data(stages.stage_availability(performance=performance)),
        }, headers={"Cache-Control": "no-store"})

    def get(self, request, venue_pk, event_pk, performance_pk):
        return self._response(request, venue_pk, event_pk, performance_pk)

    def put(self, request, venue_pk, event_pk, performance_pk):
        return self._response(request, venue_pk, event_pk, performance_pk, update=True)


class PublicAvailabilityView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, performance_pk):
        from .public import offer_availability
        from .publication import PublicNotFound, public_performance

        try:
            performance = public_performance(performance_id=performance_pk)
        except PublicNotFound:
            return Response({"code": "not_found", "message": "La oferta no está disponible."}, status=404, headers={"Cache-Control": "no-store"})
        return Response(availability_data(
            offer_availability(performance=performance),
            venue_timezone=performance.event.venue.timezone,
        ), headers={"Cache-Control": "no-store"})
