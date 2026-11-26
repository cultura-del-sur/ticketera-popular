from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied

from . import reporting
from .export import serialize_report


def _download(command):
    try:
        report = command()
    except AccessDenied as error:
        return Response({"code": "access_denied", "message": str(error)}, status=403,
                        headers={"Cache-Control": "no-store"})
    except reporting.ReportValidationError as error:
        return Response({"code": "invalid_request", "message": str(error), "fields": error.fields},
                        status=400, headers={"Cache-Control": "no-store"})
    except reporting.ReportIntegrityError:
        return Response({"code": "report_unavailable", "message": "No pudimos conciliar este reporte. Reintentá más tarde."},
                        status=503, headers={"Cache-Control": "no-store"})
    response = HttpResponse(serialize_report(report), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="ventas-{report["event"]["id"]}.csv"'
    response["Cache-Control"] = "no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


class ArtistSalesExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, event_pk):
        return _download(lambda: reporting.artist_report(
            user=request.user, event_id=event_pk,
            performance_id=request.query_params.get("performance_id"),
            channel=request.query_params.get("channel"),
        ))


class VenueSalesExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, event_pk):
        return _download(lambda: reporting.venue_report(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"),
            performance_id=request.query_params.get("performance_id"),
            channel=request.query_params.get("channel"),
        ))
