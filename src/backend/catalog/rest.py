from django.utils import timezone
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from access import services as access_services

from . import event_table, services

from pricing.money import money_string



def event_image_data(event, request=None):
    if not event.image:
        return None
    url = event.image.url
    return {"url": request.build_absolute_uri(url) if request is not None else url, "alt": event.image_alt, "version": event.image.name}


def event_data(event, request=None):
    from .publication import event_publication

    publication_status = event_publication(event)
    return {
        "id": str(event.id),
        "venue_id": str(event.venue_id),
        "title": event.title,
        "description": event.description,
        "is_active": event.is_active,
        "status": publication_status["state"],
        "publication_status": publication_status,
        "service_charge": money_string(event.service_charge),
        "default_price": money_string(event.default_price),
        "artists": [{"name": artist.name, "email": artist.email} for artist in event.artists.all()],
        "image": event_image_data(event, request),
    }


def _run(command):
    try:
        return command()
    except access_services.AccessDenied as error:
        return Response({"code": "access_denied", "message": str(error)}, status=403)
    except services.EventValidationError as error:
        return Response({"code": "invalid_request", "message": str(error), "fields": error.fields}, status=400)


class EventViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=["get"])
    def defaults(self, request, venue_pk=None):
        result = _run(lambda: services.event_defaults(
            actor=request.user, venue_id=venue_pk,
            active_venue_id=request.session.get("active_venue_id"),
        ))
        return result if isinstance(result, Response) else Response(result, headers={"Cache-Control": "no-store"})

    def list(self, request, venue_pk=None):
        # One instant for filtering and for every row's publication status, so «Programado» never lists a public row.
        now = timezone.now()
        result = _run(lambda: event_table.list_event_rows(
            actor=request.user, venue_id=venue_pk, active_venue_id=request.session.get("active_venue_id"),
            query=request.query_params, now=now,
        ))
        if isinstance(result, Response):
            return result
        rows, total = result
        return Response(
            [{**event_data(event, request), **event_table.event_summary(event, now=now)} for event in rows],
            headers={"Cache-Control": "no-store", "X-Total-Count": str(total)},
        )

    def retrieve(self, request, pk=None, venue_pk=None):
        result = _run(lambda: event_data(services.get_event(actor=request.user, venue_id=venue_pk, event_id=pk, active_venue_id=request.session.get("active_venue_id")), request))
        return result if isinstance(result, Response) else Response(result, headers={"Cache-Control": "no-store"})

    def create(self, request, venue_pk=None):
        result = _run(lambda: event_data(services.save_event(actor=request.user, venue_id=venue_pk, data=request.data, active_venue_id=request.session.get("active_venue_id")), request))
        return result if isinstance(result, Response) else Response(result, status=201, headers={"Cache-Control": "no-store"})

    def partial_update(self, request, pk=None, venue_pk=None):
        result = _run(lambda: event_data(services.save_event(actor=request.user, venue_id=venue_pk, event_id=pk, data=request.data, active_venue_id=request.session.get("active_venue_id")), request))
        return result if isinstance(result, Response) else Response(result, headers={"Cache-Control": "no-store"})

    @action(detail=True, methods=["post", "patch", "delete"], parser_classes=[MultiPartParser], url_path="image")
    def image(self, request, pk=None, venue_pk=None):
        scope = {"actor": request.user, "venue_id": venue_pk, "event_id": pk,
                 "active_venue_id": request.session.get("active_venue_id")}
        if request.method == "DELETE":
            result = _run(lambda: event_data(services.delete_event_image(**scope), request))
        elif request.method == "PATCH":
            result = _run(lambda: event_data(services.update_event_image_alt(
                **scope, alt=request.data.get("image_alt"), image_version=request.data.get("image_version")), request))
        else:
            result = _run(lambda: event_data(services.save_event_image(
                **scope, uploaded=request.FILES.get("image"), alt=request.data.get("image_alt")), request))
        return result if isinstance(result, Response) else Response(result, headers={"Cache-Control": "no-store"})
