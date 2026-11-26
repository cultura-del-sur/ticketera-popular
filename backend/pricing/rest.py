from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services


def _response(command):
    try:
        return Response(command(), headers={"Cache-Control": "no-store"})
    except services.QuoteError as error:
        body = {"code": error.code, "message": error.message}
        if error.fields is not None:
            body["fields"] = error.fields
        if error.availability is not None:
            body["availability"] = error.availability
        return Response(body, status=error.status, headers={"Cache-Control": "no-store"})


class QuoteView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, performance_pk):
        if not isinstance(request.data, dict):
            return Response({"code": "invalid_request", "message": "Ingresá una cantidad."}, status=400)
        return _response(lambda: services.quote(
            performance_id=performance_pk, quantity=request.data.get("quantity"),
            coupon_code=request.data.get("coupon_code"),
        ))


class ValidateQuoteView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, performance_pk):
        if not isinstance(request.data, dict):
            return Response({"code": "invalid_request", "message": "Ingresá la cotización."}, status=400)
        return _response(lambda: services.validate_quote(
            performance_id=performance_pk, quote_token=request.data.get("quote_token"),
        ))
