import hashlib

from django.core.cache import cache
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.services import AccessDenied

from . import services
from . import admission
from . import search
from . import paper
from . import pending_decision
from . import paper_attendance
from payments.services import PaymentError
from .mobile_auth import MobileDoorAuthentication, TOKEN_MAX_AGE, authenticate_mobile_user, issue_mobile_token


def _denied(error):
    return Response({"code": "access_denied", "message": str(error)}, status=403,
                    headers={"Cache-Control": "no-store"})


class DoorAssignmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, venue_pk, event_pk, performance_pk):
        try:
            data = services.list_assignments(
                actor=request.user, venue_id=venue_pk, event_id=event_pk,
                performance_id=performance_pk, active_venue_id=request.session.get("active_venue_id"),
            )
        except AccessDenied as error:
            return _denied(error)
        return Response(data, headers={"Cache-Control": "no-store"})

    def post(self, request, venue_pk, event_pk, performance_pk):
        try:
            data = services.assign_worker(
                actor=request.user, venue_id=venue_pk, event_id=event_pk,
                performance_id=performance_pk, active_venue_id=request.session.get("active_venue_id"),
                username=request.data.get("username") if isinstance(request.data, dict) else None,
            )
        except AccessDenied as error:
            return _denied(error)
        except services.DoorValidationError as error:
            return Response({"code": "validation_error", "fields": error.fields}, status=400,
                            headers={"Cache-Control": "no-store"})
        return Response(data, status=201, headers={"Cache-Control": "no-store"})


class DoorAssignmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, venue_pk, event_pk, performance_pk, user_pk):
        try:
            services.revoke_worker(
                actor=request.user, venue_id=venue_pk, event_id=event_pk,
                performance_id=performance_pk, active_venue_id=request.session.get("active_venue_id"),
                user_id=user_pk,
            )
        except AccessDenied as error:
            return _denied(error)
        return Response(status=204, headers={"Cache-Control": "no-store"})


class DoorWorkspaceView(APIView):
    authentication_classes = [SessionAuthentication, MobileDoorAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = services.assigned_door_performances(actor=request.user)
        except AccessDenied as error:
            return _denied(error)
        return Response(data, headers={"Cache-Control": "no-store"})


class DoorPerformanceView(APIView):
    authentication_classes = [SessionAuthentication, MobileDoorAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, performance_pk):
        try:
            data = services.door_performance(actor=request.user, performance_id=performance_pk)
        except AccessDenied as error:
            return _denied(error)
        return Response(data, headers={"Cache-Control": "no-store"})


class AdmitTicketView(APIView):
    authentication_classes = [SessionAuthentication, MobileDoorAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, performance_pk):
        try:
            result = admission.admit_ticket(
                actor=request.user, performance_id=performance_pk,
                code=request.data.get("code") if isinstance(request.data, dict) else None,
            )
        except AccessDenied as error:
            return _denied(error)
        except admission.AdmissionError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})


class DoorTicketSearchView(APIView):
    authentication_classes = [SessionAuthentication, MobileDoorAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, performance_pk):
        try:
            result = search.search_tickets(
                actor=request.user, performance_id=performance_pk,
                query=request.query_params.get("q"),
            )
        except AccessDenied as error:
            return _denied(error)
        except search.DoorSearchError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})


class MobileDoorSignInView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        payload = request.data if isinstance(request.data, dict) else {}
        username = payload.get("username")
        password = payload.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            return Response({"code": "invalid_credentials", "message": "Usuario o contraseña incorrectos."},
                            status=400, headers={"Cache-Control": "no-store"})
        # A shared production cache is required for this per-IP/username limit
        # to cover every application worker.
        source = f"{request.META.get('REMOTE_ADDR', '')}:{username.casefold()}".encode()
        key = "door-login:" + hashlib.sha256(source).hexdigest()
        cache.add(key, 0, timeout=15 * 60)
        if cache.get(key, 0) >= 5:
            return Response({"code": "rate_limited", "message": "Demasiados intentos. Reintentá más tarde."},
                            status=429, headers={"Cache-Control": "no-store"})
        user = authenticate_mobile_user(request, username, password)
        if user is None:
            cache.incr(key)
            return Response({"code": "invalid_credentials", "message": "Usuario o contraseña incorrectos."},
                            status=400, headers={"Cache-Control": "no-store"})
        cache.delete(key)
        return Response({"token": issue_mobile_token(user), "expires_in_seconds": TOKEN_MAX_AGE},
                        headers={"Cache-Control": "no-store"})


class PaperClosureView(APIView):
    permission_classes = [IsAuthenticated]

    def _scope(self, request, venue_pk, event_pk, performance_pk):
        return {"actor": request.user, "venue_id": venue_pk, "event_id": event_pk,
                "performance_id": performance_pk, "active_venue_id": request.session.get("active_venue_id")}

    def get(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = paper.closure_preview(**self._scope(request, venue_pk, event_pk, performance_pk))
        except AccessDenied as error:
            return _denied(error)
        return Response(result, headers={"Cache-Control": "no-store"})

    def post(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = paper.close_online_sales(
                **self._scope(request, venue_pk, event_pk, performance_pk), body=request.data,
            )
        except AccessDenied as error:
            return _denied(error)
        except paper.PaperError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})


class PaperSnapshotView(PaperClosureView):
    def get(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = paper.get_snapshot(**self._scope(request, venue_pk, event_pk, performance_pk))
        except AccessDenied as error:
            return _denied(error)
        except paper.PaperError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})

    def post(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = paper.print_snapshot(
                **self._scope(request, venue_pk, event_pk, performance_pk), body=request.data,
            )
        except AccessDenied as error:
            return _denied(error)
        except paper.PaperError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})


class PendingBuyerCaseView(PaperClosureView):
    def _case_scope(self, request, venue_pk, event_pk, performance_pk, order_pk):
        return {**self._scope(request, venue_pk, event_pk, performance_pk), "order_id": order_pk}

    def get(self, request, venue_pk, event_pk, performance_pk, order_pk):
        try:
            result = pending_decision.case_status(**self._case_scope(request, venue_pk, event_pk, performance_pk, order_pk))
        except AccessDenied as error:
            return _denied(error)
        except pending_decision.PendingDecisionError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})

    def post(self, request, venue_pk, event_pk, performance_pk, order_pk):
        try:
            result = pending_decision.record_decision(
                **self._case_scope(request, venue_pk, event_pk, performance_pk, order_pk), data=request.data,
            )
        except AccessDenied as error:
            return _denied(error)
        except pending_decision.PendingDecisionError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, status=201, headers={"Cache-Control": "no-store"})


class PendingBuyerRefreshView(PendingBuyerCaseView):
    def post(self, request, venue_pk, event_pk, performance_pk, order_pk):
        try:
            result = pending_decision.refresh_case(**self._case_scope(request, venue_pk, event_pk, performance_pk, order_pk))
        except AccessDenied as error:
            return _denied(error)
        except (pending_decision.PendingDecisionError, PaymentError) as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})


class PaperAttendanceView(PaperClosureView):
    def get(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = paper_attendance.attendance_status(**self._scope(request, venue_pk, event_pk, performance_pk))
        except AccessDenied as error:
            return _denied(error)
        except paper_attendance.PaperAttendanceError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, headers={"Cache-Control": "no-store"})

    def post(self, request, venue_pk, event_pk, performance_pk):
        try:
            result = paper_attendance.record_attendance(
                **self._scope(request, venue_pk, event_pk, performance_pk), data=request.data,
            )
        except AccessDenied as error:
            return _denied(error)
        except paper_attendance.PaperAttendanceError as error:
            return Response({"code": error.code, "message": error.message}, status=error.status,
                            headers={"Cache-Control": "no-store"})
        return Response(result, status=201, headers={"Cache-Control": "no-store"})
