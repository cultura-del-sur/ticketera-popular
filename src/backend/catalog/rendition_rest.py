from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied

from .rendition import RenditionError, mark_rendered


class PerformanceRenditionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = mark_rendered(
                actor=request.user, venue_id=venue_pk, event_id=event_pk,
                performance_id=performance_pk,
                active_venue_id=request.session.get("active_venue_id"),
                confirmed_performance_id=request.data.get("performance_id")
                if isinstance(request.data, dict) else None,
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403,
                            headers={"Cache-Control": "no-store"})
        except RenditionError as error:
            return Response({"code": "not_started", "message": str(error)}, status=409,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})
