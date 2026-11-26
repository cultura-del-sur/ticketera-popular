from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from . import issuance


class ReserveOrderView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, performance_pk):
        try:
            order = services.reserve_order(performance_id=performance_pk, data=request.data)
        except services.OrderError as error:
            body = {"code": error.code, "message": error.message}
            if error.fields is not None:
                body["fields"] = error.fields
            if error.availability is not None:
                body["availability"] = error.availability
            return Response(body, status=error.status, headers={"Cache-Control": "no-store"})
        return Response(services.order_data(order), status=201, headers={"Cache-Control": "no-store"})


class ConfirmInvitationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, order_pk):
        token = request.data.get("access_token") if isinstance(request.data, dict) else None
        try:
            order, tickets = issuance.confirm_invitation(order_id=order_pk, access_token=token)
        except services.OrderError as error:
            return Response({"code": error.code, "message": error.message},
                            status=error.status, headers={"Cache-Control": "no-store"})
        return Response({"order": services.order_data(order),
                         "tickets": [issuance.ticket_data(ticket) for ticket in tickets]},
                        headers={"Cache-Control": "no-store"})
