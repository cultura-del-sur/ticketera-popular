from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from . import services


def venue_data(venue):
    return {"id": str(venue.id), "name": venue.name, "timezone": venue.timezone}


class VenueViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request):
        try:
            venues = services.assigned_venues(user=request.user)
        except services.AccessDenied as error:
            raise PermissionDenied(str(error)) from error
        return Response([venue_data(venue) for venue in venues], headers={"Cache-Control": "no-store"})

    def retrieve(self, request, pk=None):
        try:
            venue = services.selected_venue(
                user=request.user,
                venue_id=pk,
                active_venue_id=request.session.get("active_venue_id"),
            )
        except services.AccessDenied as error:
            raise PermissionDenied(str(error)) from error
        return Response(venue_data(venue), headers={"Cache-Control": "no-store"})


class WorkspaceViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request):
        active_id = request.session.get("active_venue_id")
        venues, active, lost_access, roles, other_venues = services.workspace_venues(
            user=request.user, active_venue_id=active_id,
        )
        if lost_access:
            request.session.pop("active_venue_id", None)

        def with_roles(venue):
            return {**venue_data(venue), "roles": roles.get(venue.id, [])}

        return Response({
            "venues": [with_roles(venue) for venue in venues],
            "activeVenue": with_roles(active) if active else None,
            "accessLost": lost_access,
            "otherVenues": [with_roles(venue) for venue in other_venues],
        }, headers={"Cache-Control": "no-store"})

    @action(detail=False, methods=["post"], url_path="active-venue")
    def active_venue(self, request):
        try:
            venue = services.assigned_venue(
                user=request.user,
                venue_id=request.data.get("venueId") if isinstance(request.data, dict) else None,
            )
        except services.AccessDenied as error:
            raise PermissionDenied(str(error)) from error
        request.session["active_venue_id"] = str(venue.id)
        return Response({"activeVenue": venue_data(venue)}, headers={"Cache-Control": "no-store"})
