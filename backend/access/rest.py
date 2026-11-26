from rest_framework import permissions, viewsets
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
            venue = services.assigned_venue(user=request.user, venue_id=pk)
        except services.AccessDenied as error:
            raise PermissionDenied(str(error)) from error
        return Response(venue_data(venue), headers={"Cache-Control": "no-store"})
