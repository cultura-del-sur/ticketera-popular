"""Short-lived bearer credentials used only by native door endpoints."""

from django.contrib.auth import authenticate, get_user_model
from django.core import signing
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed


TOKEN_SALT = "ticketera-door-mobile-v1"
TOKEN_MAX_AGE = 12 * 60 * 60


def issue_mobile_token(user):
    return signing.TimestampSigner(salt=TOKEN_SALT).sign(str(user.pk))


class MobileDoorAuthentication(BaseAuthentication):
    def authenticate(self, request):
        authorization = request.headers.get("Authorization", "")
        if not authorization.startswith("Bearer "):
            return None
        token = authorization[7:].strip()
        try:
            user_id = signing.TimestampSigner(salt=TOKEN_SALT).unsign(token, max_age=TOKEN_MAX_AGE)
            user = get_user_model().objects.get(pk=user_id, is_active=True)
        except (signing.BadSignature, signing.SignatureExpired, get_user_model().DoesNotExist, ValueError, TypeError):
            raise AuthenticationFailed("La sesión móvil venció o no es válida.") from None
        return user, None


def authenticate_mobile_user(request, username, password):
    if not isinstance(username, str) or not isinstance(password, str):
        return None
    user = authenticate(request=request, username=username, password=password)
    return user if user is not None and user.is_active else None
