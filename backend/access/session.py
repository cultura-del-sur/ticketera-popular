import json

from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST

from . import services


def no_store(response):
    response["Cache-Control"] = "no-store"
    return response


@require_GET
def csrf(request):
    return no_store(JsonResponse({"csrfToken": get_token(request)}))


@csrf_protect
@require_POST
def sign_in(request):
    try:
        payload = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return no_store(JsonResponse({"code": "invalid_request", "message": "La solicitud no es válida."}, status=400))
    if not isinstance(payload, dict):
        return no_store(JsonResponse({"code": "invalid_request", "message": "La solicitud no es válida."}, status=400))
    username = payload.get("username")
    password = payload.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return no_store(JsonResponse({"code": "invalid_request", "message": "La solicitud no es válida."}, status=400))
    user = authenticate(request, username=username, password=password)
    if user is None or not user.is_active:
        return no_store(JsonResponse({"code": "invalid_credentials", "message": "Usuario o contraseña incorrectos."}, status=400))
    login(request, user)
    venues = services.assigned_venues(user=user)
    if venues:
        request.session["active_venue_id"] = str(venues[0].id)
    else:
        request.session.pop("active_venue_id", None)
    return no_store(JsonResponse({"username": user.get_username()}))


@csrf_protect
@require_POST
def sign_out(request):
    logout(request)
    return no_store(JsonResponse({"ok": True}))
