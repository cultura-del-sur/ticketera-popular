from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services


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
