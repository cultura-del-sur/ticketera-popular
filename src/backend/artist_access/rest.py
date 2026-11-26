from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied
from catalog.performances import performance_data
from catalog.rest import event_data
from catalog.stages_rest import stage_data
from coupons.rest import coupon_data

from . import services


def assignment_data(assignment):
    return {
        "id": str(assignment.id), "event_id": str(assignment.event_id),
        "username": assignment.user.get_username(), "active": assignment.active,
        "granted_at": assignment.granted_at.isoformat(),
        "revoked_at": assignment.revoked_at.isoformat() if assignment.revoked_at else None,
    }


def artist_event_card(event):
    return {"id": str(event.id), "title": event.title,
            "venue": {"id": str(event.venue_id), "name": event.venue.name}}


def artist_event_detail(event):
    return {
        **event_data(event),
        "venue": {"id": str(event.venue_id), "name": event.venue.name,
                  "timezone": event.venue.timezone},
        "read_only": True,
        "performances": [
            {**performance_data(performance),
             "stages": [stage_data(stage) for stage in performance.sales_stages.all()]}
            for performance in event.performances.all()
        ],
        "coupons": [coupon_data(coupon) for coupon in event.coupons.all()],
    }


def _response(command, *, status=200):
    try:
        return Response(command(), status=status, headers={"Cache-Control": "no-store"})
    except AccessDenied as error:
        return Response({"code": "access_denied", "message": str(error)},
                        status=403, headers={"Cache-Control": "no-store"})
    except services.ArtistValidationError as error:
        return Response({"code": "invalid_request", "message": str(error), "fields": error.fields},
                        status=400, headers={"Cache-Control": "no-store"})


class ManagedArtistAssignmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, event_pk):
        return _response(lambda: [assignment_data(assignment) for assignment in services.list_assignments(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"),
        )])

    def post(self, request, venue_pk, event_pk):
        username = request.data.get("username") if isinstance(request.data, dict) else None
        return _response(lambda: assignment_data(services.grant_artist(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"), username=username,
        )), status=201)


class RevokeArtistAssignmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk, event_pk, assignment_pk):
        return _response(lambda: assignment_data(services.revoke_artist(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"), assignment_id=assignment_pk,
        )))


class ArtistEventListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return _response(lambda: [artist_event_card(event) for event in
                                  services.list_artist_events(user=request.user)])


class ArtistEventDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, event_pk):
        return _response(lambda: artist_event_detail(services.require_artist_event(
            user=request.user, event_id=event_pk,
        )))
