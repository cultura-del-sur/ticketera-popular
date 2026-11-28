from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from pricing.money import rate_or_money
from access.services import AccessDenied

from . import services


def coupon_data(coupon):
    return {
        "id": str(coupon.id), "event_id": str(coupon.event_id),
        "code": coupon.code, "kind": coupon.kind, "value": rate_or_money(coupon.kind, coupon.value),
        "max_ticket_uses": coupon.max_ticket_uses,
        "reserved_uses": coupon.reserved_uses,
        "redeemed_uses": coupon.redeemed_uses,
        "remaining_uses": coupon.remaining_uses,
        "is_active": coupon.is_active,
    }


def _response(command, *, status=200):
    try:
        return Response(command(), status=status, headers={"Cache-Control": "no-store"})
    except AccessDenied as error:
        return Response({"code": "access_denied", "message": str(error)},
                        status=403, headers={"Cache-Control": "no-store"})
    except services.CouponValidationError as error:
        return Response({"code": "invalid_request", "message": str(error), "fields": error.fields},
                        status=400, headers={"Cache-Control": "no-store"})


class CouponListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, event_pk):
        return _response(lambda: [coupon_data(coupon) for coupon in services.list_coupons(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"),
        )])

    def post(self, request, venue_pk, event_pk):
        return _response(lambda: coupon_data(services.save_coupon(
            actor=request.user, venue_id=venue_pk, event_id=event_pk,
            active_venue_id=request.session.get("active_venue_id"), data=request.data,
        )), status=201)


class CouponDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, event_pk, coupon_pk):
        return _response(lambda: coupon_data(services.get_coupon(
            actor=request.user, venue_id=venue_pk, event_id=event_pk, coupon_id=coupon_pk,
            active_venue_id=request.session.get("active_venue_id"),
        )))

    def patch(self, request, venue_pk, event_pk, coupon_pk):
        return _response(lambda: coupon_data(services.save_coupon(
            actor=request.user, venue_id=venue_pk, event_id=event_pk, coupon_id=coupon_pk,
            active_venue_id=request.session.get("active_venue_id"), data=request.data,
        )))
