from zoneinfo import ZoneInfo

from django.utils import timezone
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied
from pricing.money import money_string

from . import public, publication
from .performances import list_performances, performance_data
from .rest import event_data, event_image_data
from .services import EventValidationError, get_event


def availability_data(result, *, venue_timezone=None):
    serialized = {
        **result,
        "price": money_string(result["price"]),
        "next_opens_at": result["next_opens_at"].isoformat() if result["next_opens_at"] else None,
    }
    if venue_timezone is not None:
        serialized["next_opens_at_local"] = (
            result["next_opens_at"].astimezone(ZoneInfo(venue_timezone)).strftime("%Y-%m-%dT%H:%M")
            if result["next_opens_at"] else None
        )
    return serialized


def _private_response(command):
    try:
        return Response(command(), headers={"Cache-Control": "no-store"})
    except AccessDenied as error:
        return Response({"code": "access_denied", "message": str(error)}, status=403)
    except EventValidationError as error:
        return Response({"code": "invalid_request", "message": str(error), "fields": error.fields}, status=400)


def _preview_performance(performance, *, now):
    return {
        **performance_data(performance),
        "availability": availability_data(public.offer_availability(performance=performance, now=now)),
        "upcoming": public.is_upcoming(performance, now=now),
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
            now = timezone.now()
            return {
                **event_data(event, request), "private": True,
                "performances": [_preview_performance(item, now=now) for item in list_performances(**scope)],
            }
        return _private_response(payload)


class EventPublicationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk, event_pk):
        return _private_response(lambda: event_data(publication.set_event_publication(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"), data=request.data,
        ), request))


class PerformancePublicationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk, event_pk, performance_pk):
        return _private_response(lambda: performance_data(publication.set_performance_publication(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            performance_id=performance_pk,
            active_venue_id=request.session.get("active_venue_id"), data=request.data,
        )))


def _public_performance(performance, *, now):
    availability = availability_data(
        public.offer_availability(performance=performance, now=now),
        venue_timezone=performance.event.venue.timezone,
    )
    return {
        "id": str(performance.id),
        "starts_at": performance.starts_at.isoformat(),
        "starts_at_local": performance_data(performance)["starts_at_local"],
        "venue_timezone": performance.event.venue.timezone,
        "status": "public",
        "availability": availability,
        "upcoming": public.is_upcoming(performance, now=now),
    }


def _public_event(event, *, include_performances, performances=None, now=None, request=None):
    result = {
        "id": str(event.id), "venue_id": str(event.venue_id), "venue_slug": event.venue.slug,
        "title": event.title, "description": event.description,
        "service_charge": money_string(event.service_charge),
        "artists": [{"name": item.name} for item in event.artists.all()],
        "image": event_image_data(event, request),
        "status": "public",
    }
    if include_performances:
        now = now or timezone.now()
        if performances is None:
            performances = publication.public_performances(event=event, now=now)
        result["performances"] = [_public_performance(item, now=now) for item in performances]
        upcoming = public.next_performance(performances, now=now)
        result["next_performance_id"] = str(upcoming.id) if upcoming else None
        result["upcoming_performance_count"] = len(public.upcoming_performances(performances, now=now))
    return result


def _public_venue(venue):
    return {"id": str(venue.id), "slug": venue.slug, "name": venue.name, "timezone": venue.timezone}


def _not_found():
    return Response({"code": "not_found", "message": "La página no está disponible."},
                    status=404, headers={"Cache-Control": "no-store"})


class PublicVenueView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, venue_ref):
        now = timezone.now()
        try:
            venue, offers = public.venue_offers(venue_ref=venue_ref, now=now)
        except publication.PublicNotFound:
            return _not_found()
        return Response({
            "venue": _public_venue(venue),
            "events": [_public_event(event, include_performances=True, performances=performances, now=now, request=request)
                       for event, performances in offers],
        }, headers={"Cache-Control": "no-store"})


class PublicEventListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, venue_ref):
        now = timezone.now()
        try:
            _, offers = public.venue_offers(venue_ref=venue_ref, now=now)
        except publication.PublicNotFound:
            return _not_found()
        return Response([_public_event(event, include_performances=True, performances=performances, now=now, request=request)
                         for event, performances in offers], headers={"Cache-Control": "no-store"})


class PublicEventDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, venue_ref, event_pk):
        now = timezone.now()
        try:
            venue = public.public_venue(venue_ref=venue_ref)
            event = publication.public_event(venue_id=venue.id, event_id=event_pk, now=now)
        except publication.PublicNotFound:
            return Response({"code": "not_found", "message": "El evento no está disponible."}, status=404, headers={"Cache-Control": "no-store"})
        return Response(_public_event(event, include_performances=True, now=now, request=request), headers={"Cache-Control": "no-store"})


class PublicAvailabilityView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, performance_pk):
        now = timezone.now()
        try:
            performance = publication.public_performance(performance_id=performance_pk, now=now)
        except publication.PublicNotFound:
            return Response({"code": "not_found", "message": "La oferta no está disponible."}, status=404, headers={"Cache-Control": "no-store"})
        return Response(availability_data(
            public.offer_availability(performance=performance, now=now),
            venue_timezone=performance.event.venue.timezone,
        ), headers={"Cache-Control": "no-store"})
