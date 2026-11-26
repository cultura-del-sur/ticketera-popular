from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied

from . import reporting


def _run(command):
    try:
        return Response(command(), headers={"Cache-Control": "no-store"})
    except AccessDenied as error:
        return Response({"code": "access_denied", "message": str(error)}, status=403,
                        headers={"Cache-Control": "no-store"})
    except reporting.ReportValidationError as error:
        return Response({"code": "invalid_request", "message": str(error), "fields": error.fields},
                        status=400, headers={"Cache-Control": "no-store"})
    except reporting.ReportIntegrityError:
        return Response({"code": "report_unavailable", "message": "No pudimos conciliar este reporte. Reintentá más tarde."},
                        status=503, headers={"Cache-Control": "no-store"})


class ArtistSalesReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, event_pk):
        return _run(lambda: reporting.artist_report(
            user=request.user, event_id=event_pk,
            performance_id=request.query_params.get("performance_id"),
            channel=request.query_params.get("channel"),
        ))


class VenueSalesReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, event_pk):
        return _run(lambda: reporting.venue_report(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"),
            performance_id=request.query_params.get("performance_id"),
            channel=request.query_params.get("channel"),
        ))
