from django.http import JsonResponse

from .services import get_max_tickets_per_order


def public_config(request):
    response = JsonResponse({"max_tickets_per_order": get_max_tickets_per_order()})
    response["Cache-Control"] = "no-store"
    return response
