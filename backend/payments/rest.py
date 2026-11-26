from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied

from . import services
from . import reconciliation
from . import delivery


def _error(error):
    return Response({"code": error.code, "message": error.message},
                    status=error.status, headers={"Cache-Control": "no-store"})


class DestinationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk):
        try:
            result = services.destination_status(
                actor=request.user, venue_id=venue_pk,
                active_venue_id=request.session.get("active_venue_id"),
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        return Response(result, headers={"Cache-Control": "no-store"})


class VerifyDestinationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk):
        try:
            result = services.verify_destination(
                actor=request.user, venue_id=venue_pk,
                active_venue_id=request.session.get("active_venue_id"),
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        except services.PaymentError as error:
            return _error(error)
        return Response(result, headers={"Cache-Control": "no-store"})


class StartPaymentView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, order_pk):
        token = request.data.get("access_token") if isinstance(request.data, dict) else None
        try:
            result = services.start_payment(order_id=order_pk, access_token=token)
        except services.PaymentError as error:
            return _error(error)
        return Response(result, headers={"Cache-Control": "no-store"})


class OrderStatusView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, order_pk):
        authorization = request.headers.get("Authorization", "")
        token = authorization[7:] if authorization.startswith("Bearer ") else None
        try:
            result = services.order_status(order_id=order_pk, access_token=token)
        except services.PaymentError as error:
            return _error(error)
        return Response(result, headers={"Cache-Control": "no-store"})


class ReconcileOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk, order_pk):
        try:
            result = reconciliation.reconcile_staff(
                actor=request.user, venue_id=venue_pk,
                active_venue_id=request.session.get("active_venue_id"), order_id=order_pk,
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        except services.PaymentError as error:
            return _error(error)
        return Response(result, headers={"Cache-Control": "no-store"})


class PaymentExceptionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk):
        try:
            result = reconciliation.list_payment_exceptions(
                actor=request.user, venue_id=venue_pk,
                active_venue_id=request.session.get("active_venue_id"),
                order_id=request.query_params.get("order_id"),
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        except services.PaymentError as error:
            return _error(error)
        return Response(result, headers={"Cache-Control": "no-store"})


class OrderDeliveryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, order_pk):
        try:
            result = delivery.delivery_status(
                actor=request.user, venue_id=venue_pk,
                active_venue_id=request.session.get("active_venue_id"), order_id=order_pk,
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        except services.PaymentError as error:
            return _error(error)
        return Response(result, headers={"Cache-Control": "no-store"})


class RetryOrderDeliveryView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, venue_pk, order_pk, item_pk):
        try:
            result = delivery.retry_delivery(
                actor=request.user, venue_id=venue_pk,
                active_venue_id=request.session.get("active_venue_id"),
                order_id=order_pk, item_id=item_pk,
            )
        except AccessDenied as error:
            return Response({"code": "access_denied", "message": str(error)}, status=403)
        except services.PaymentError as error:
            return _error(error)
        return Response(result, headers={"Cache-Control": "no-store"})


class MercadoPagoWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            attempt_id = reconciliation.verify_webhook(
                provider_order_id=request.query_params.get("data.id"),
                topic=request.query_params.get("type"),
                signature=request.headers.get("X-Signature"),
                request_id=request.headers.get("X-Request-Id"),
            )
            reconciliation.reconcile_attempt(attempt_id=attempt_id)
        except services.PaymentError as error:
            return _error(error)
        return Response({"status": "received"}, headers={"Cache-Control": "no-store"})
