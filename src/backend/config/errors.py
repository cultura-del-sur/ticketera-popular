from rest_framework.views import exception_handler
from django.http import JsonResponse


def csrf_failure(request, reason=""):
    if request.path.startswith("/api/"):
        return JsonResponse({"code": "csrf_failed", "message": "La sesión no se pudo verificar. Reintentá."}, status=403)
    from django.views.csrf import csrf_failure as django_csrf_failure
    return django_csrf_failure(request, reason=reason)


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    codes = {
        "not_authenticated": "authentication_required",
        "authentication_failed": "authentication_required",
        "permission_denied": "access_denied",
        "not_found": "not_found",
        "method_not_allowed": "method_not_allowed",
        "parse_error": "invalid_request",
        "validation_error": "invalid_request",
    }
    code = getattr(exc, "default_code", "invalid_request")
    response.data = {
        "code": codes.get(code, str(code)),
        "message": str(getattr(exc, "detail", "La solicitud no se pudo completar.")),
    }
    return response
