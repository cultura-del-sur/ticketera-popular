import uuid

from pricing.money import ZERO, parse_ars
from django.core.validators import URLValidator, validate_email
from django.core.exceptions import ValidationError
from django.db import transaction

from access import services as access_services
from platform_config.services import get_default_service_charge
from pricing.money import money_string

from .models import Event, EventArtist, EventImage


class EventValidationError(Exception):
    def __init__(self, fields):
        self.fields = fields
        super().__init__("Revisá los campos indicados.")


def _validate(data, *, creating, current=None):
    errors = {}
    allowed = {"title", "description", "is_active", "service_charge", "default_price", "max_tickets_per_order", "artists", "images"}
    for field in data.keys() - allowed:
        errors[field] = "Campo desconocido."

    if creating or "title" in data:
        title = data.get("title")
        if not isinstance(title, str) or not title.strip():
            errors["title"] = "Ingresá un título."
        elif len(title.strip()) > 200:
            errors["title"] = "El título no puede superar 200 caracteres."
    if creating or "description" in data:
        description = data.get("description")
        if not isinstance(description, str) or not description.strip():
            errors["description"] = "Ingresá una descripción."
    if "is_active" in data and not isinstance(data["is_active"], bool):
        errors["is_active"] = "Elegí un estado válido."

    if "service_charge" in data:
        charge = parse_ars(data["service_charge"]) if isinstance(data["service_charge"], str) else None
    else:
        charge = current.service_charge if not creating else get_default_service_charge()
    if charge is None:
        errors["service_charge"] = "Ingresá un cargo de servicio válido en ARS, mayor o igual a cero."
    default_price = data.get("default_price", current.default_price if current else None)
    if default_price is not None:
        default_price = parse_ars(default_price)
        if default_price is None or default_price <= ZERO:
            errors["default_price"] = "Ingresá un precio positivo en ARS o dejalo vacío."
    order_limit = data.get("max_tickets_per_order", current.max_tickets_per_order if current else 1)
    if type(order_limit) is not int or order_limit <= 0:
        errors["max_tickets_per_order"] = "Ingresá un máximo positivo por pedido."
    elif current and not current._state.adding:
        smallest_capacity = current.performances.order_by("capacity").values_list("capacity", flat=True).first()
        if smallest_capacity is not None and order_limit > smallest_capacity:
            errors["max_tickets_per_order"] = "El máximo no puede superar la capacidad de una función."

    for list_name in ("artists", "images"):
        if creating or list_name in data:
            items = data.get(list_name)
            if not isinstance(items, list):
                errors[list_name] = "Ingresá una lista."
                continue
            if list_name == "artists" and not items:
                errors[list_name] = "Agregá al menos un artista."
            for index, item in enumerate(items):
                if not isinstance(item, dict):
                    errors[f"{list_name}.{index}"] = "Ingresá los datos del elemento."
                    continue
                if list_name == "artists":
                    name = item.get("name")
                    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 200:
                        errors[f"artists.{index}.name"] = "Ingresá un nombre de hasta 200 caracteres."
                    email = item.get("email", "")
                    if not isinstance(email, str):
                        errors[f"artists.{index}.email"] = "Ingresá un correo válido."
                    elif len(email) > 254:
                        errors[f"artists.{index}.email"] = "Ingresá un correo válido."
                    elif email:
                        try:
                            validate_email(email)
                        except ValidationError:
                            errors[f"artists.{index}.email"] = "Ingresá un correo válido."
                else:
                    url = item.get("url")
                    if not isinstance(url, str):
                        errors[f"images.{index}.url"] = "Ingresá una URL de imagen válida."
                    elif len(url) > 1000:
                        errors[f"images.{index}.url"] = "Ingresá una URL de imagen válida."
                    else:
                        try:
                            URLValidator(schemes=["https", "http"])(url)
                        except ValidationError:
                            errors[f"images.{index}.url"] = "Ingresá una URL de imagen válida."
                    alt = item.get("alt")
                    if not isinstance(alt, str) or not alt.strip() or len(alt.strip()) > 250:
                        errors[f"images.{index}.alt"] = "Describí la imagen en hasta 250 caracteres."
    if errors:
        raise EventValidationError(errors)
    return charge, default_price


def _scoped_venue(*, actor, venue_id, active_venue_id):
    return access_services.selected_venue(
        user=actor, venue_id=venue_id, active_venue_id=active_venue_id,
    )


def event_defaults(*, actor, venue_id, active_venue_id):
    _scoped_venue(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    return {"service_charge": money_string(get_default_service_charge())}


def list_events(*, actor, venue_id, active_venue_id):
    venue = _scoped_venue(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    return list(Event.objects.filter(venue=venue).prefetch_related("artists", "images"))


def get_event(*, actor, venue_id, event_id, active_venue_id):
    venue = _scoped_venue(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    try:
        identifier = uuid.UUID(str(event_id))
    except (ValueError, TypeError, AttributeError):
        raise access_services.AccessDenied("No tenés acceso a este evento.") from None
    event = Event.objects.filter(venue=venue, id=identifier).prefetch_related("artists", "images").first()
    if event is None:
        raise access_services.AccessDenied("No tenés acceso a este evento.")
    return event


@transaction.atomic
def save_event(*, actor, venue_id, data, active_venue_id, event_id=None):
    venue = _scoped_venue(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    if not isinstance(data, dict):
        raise EventValidationError({"body": "Ingresá un objeto con los datos del evento."})
    creating = event_id is None
    if creating:
        event = Event(venue=venue)
    else:
        try:
            identifier = uuid.UUID(str(event_id))
        except (ValueError, TypeError, AttributeError):
            raise access_services.AccessDenied("No tenés acceso a este evento.") from None
        event = Event.objects.select_for_update().filter(venue=venue, id=identifier).first()
        if event is None:
            raise access_services.AccessDenied("No tenés acceso a este evento.")
    event.service_charge, event.default_price = _validate(data, creating=creating, current=event)
    for field in ("title", "description", "is_active", "max_tickets_per_order"):
        if field in data:
            setattr(event, field, data[field].strip() if field in {"title", "description"} else data[field])
    event.save()
    if "artists" in data:
        event.artists.all().delete()
        EventArtist.objects.bulk_create([
            EventArtist(event=event, name=item["name"].strip(), email=item.get("email", "").strip(), position=index)
            for index, item in enumerate(data["artists"])
        ])
    if "images" in data:
        event.images.all().delete()
        EventImage.objects.bulk_create([
            EventImage(event=event, url=item["url"], alt=item["alt"].strip(), position=index)
            for index, item in enumerate(data["images"])
        ])
    return get_event(actor=actor, venue_id=venue_id, event_id=event.id, active_venue_id=active_venue_id)
