from django.http import JsonResponse
from django.views.decorators.http import require_safe

from .services import get_max_tickets_per_order


@require_safe
def public_config(request):
    response = JsonResponse({"max_tickets_per_order": get_max_tickets_per_order()})
    response["Cache-Control"] = "no-store"
    return response
