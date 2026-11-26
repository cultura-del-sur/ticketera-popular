from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied

from . import services


class ConnectedCashSalesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, performance_pk):
        try:
            result = services.recent_connected_sales(actor=request.user, performance_id=performance_pk)
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        return Response(result, headers={"Cache-Control": "no-store"})

    def post(self, request, performance_pk):
        try:
            result = services.record_connected_sale(
                actor=request.user, performance_id=performance_pk, data=request.data,
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        except services.CashSaleError as error:
            return Response({"code": error.code, "message": error.message, "fields": error.fields},
                            status=error.status, headers={"Cache-Control": "no-store"})
        return Response(result, status=201, headers={"Cache-Control": "no-store"})


class OfflineCashSalesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = services.recent_offline_sales(
                actor=request.user, venue_id=venue_pk, event_id=event_pk,
                performance_id=performance_pk, active_venue_id=request.session.get("active_venue_id"),
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        return Response(result, headers={"Cache-Control": "no-store"})

    def post(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = services.record_offline_sale(
                actor=request.user, venue_id=venue_pk, event_id=event_pk,
                performance_id=performance_pk, active_venue_id=request.session.get("active_venue_id"),
                data=request.data,
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        except services.CashSaleError as error:
            return Response({"code": error.code, "message": error.message, "fields": error.fields},
                            status=error.status, headers={"Cache-Control": "no-store"})
        return Response(result, status=201, headers={"Cache-Control": "no-store"})
