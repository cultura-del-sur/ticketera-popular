from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied

from . import publication, stages
from .performances import list_performances, performance_data
from .rest import event_data
from .services import EventValidationError, get_event
from .stages_rest import availability_data


def _private_response(command):
    try:
        return Response(command(), headers={"Cache-Control": "no-store"})
    except AccessDenied as error:
        return Response({"code": "access_denied", "message": str(error)}, status=403)
    except EventValidationError as error:
        return Response({"code": "invalid_request", "message": str(error), "fields": error.fields}, status=400)


def _preview_performance(performance):
    return {
        **performance_data(performance),
        "availability": availability_data(stages.stage_availability(performance=performance)),
    }


class EventPreviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, event_pk):
        def payload():
            scope = {
                "actor": request.user, "venue_id": venue_pk, "event_id": event_pk,
                "active_venue_id": request.session.get("active_venue_id"),
            }
            event = get_event(**scope)
            return {
                **event_data(event), "private": True,
                "performances": [_preview_performance(item) for item in list_performances(**scope)],
            }
        return _private_response(payload)


class EventPublicationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk, event_pk):
        return _private_response(lambda: event_data(publication.set_event_publication(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"), data=request.data,
        )))


class PerformancePublicationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk, event_pk, performance_pk):
        return _private_response(lambda: performance_data(publication.set_performance_publication(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            performance_id=performance_pk,
            active_venue_id=request.session.get("active_venue_id"), data=request.data,
        )))


def _public_performance(performance):
    availability = availability_data(stages.stage_availability(performance=performance))
    return {
        "id": str(performance.id),
        "starts_at": performance.starts_at.isoformat(),
        "starts_at_local": performance_data(performance)["starts_at_local"],
        "venue_timezone": performance.event.venue.timezone,
        "status": "public",
        "availability": availability,
    }


def _public_event(event, *, include_performances):
    result = {
        "id": str(event.id), "venue_id": str(event.venue_id),
        "title": event.title, "description": event.description,
        "artists": [{"name": item.name} for item in event.artists.all()],
        "images": [{"url": item.url, "alt": item.alt} for item in event.images.all()],
        "status": "public",
    }
    if include_performances:
        result["performances"] = [
            _public_performance(item) for item in publication.public_performances(event=event)
        ]
    return result


class PublicEventListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, venue_pk):
        try:
            events = publication.public_events(venue_id=venue_pk)
        except publication.PublicNotFound:
            events = []
        return Response([_public_event(item, include_performances=False) for item in events], headers={"Cache-Control": "no-store"})


class PublicEventDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, venue_pk, event_pk):
        try:
            event = publication.public_event(venue_id=venue_pk, event_id=event_pk)
        except publication.PublicNotFound:
            return Response({"code": "not_found", "message": "El evento no está disponible."}, status=404, headers={"Cache-Control": "no-store"})
        return Response(_public_event(event, include_performances=True), headers={"Cache-Control": "no-store"})
