import logging
import io
import uuid
import warnings

from pricing.money import ZERO, parse_ars
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from PIL import Image, ImageCms, ImageOps

from access import services as access_services
from platform_config.services import get_default_service_charge, get_max_tickets_per_order
from pricing.money import money_string

from .models import Event, EventArtist, PendingImageDeletion


MAX_EVENT_IMAGE_BYTES = 1024 * 1024
IMAGE_EXTENSIONS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
logger = logging.getLogger(__name__)


def retry_image_deletion(deletion_id, storage):
    try:
        pending = PendingImageDeletion.objects.filter(pk=deletion_id).first()
        if pending is None:
            return True
        storage.delete(pending.name)
        pending.delete()
        return True
    except Exception:
        logger.exception("Image deletion failed; pending deletion %s remains for retry", deletion_id)
        return False


def _schedule_image_deletion(name, storage):
    pending, _ = PendingImageDeletion.objects.get_or_create(name=name)
    transaction.on_commit(lambda: retry_image_deletion(pending.pk, storage))


class EventValidationError(Exception):
    def __init__(self, fields):
        self.fields = fields
        super().__init__("Revisá los campos indicados.")


def _validate(data, *, creating, current=None):
    errors = {}
    allowed = {"title", "description", "is_active", "service_charge", "default_price", "artists"}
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

    for list_name in ("artists",):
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
    if errors:
        raise EventValidationError(errors)
    return charge, default_price


def _scoped_venue(*, actor, venue_id, active_venue_id):
    return access_services.selected_venue(
        user=actor, venue_id=venue_id, active_venue_id=active_venue_id,
    )


def event_defaults(*, actor, venue_id, active_venue_id):
    _scoped_venue(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    return {"service_charge": money_string(get_default_service_charge()), "max_tickets_per_order": get_max_tickets_per_order()}


def list_events(*, actor, venue_id, active_venue_id):
    venue = _scoped_venue(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    return list(Event.objects.filter(venue=venue).prefetch_related("artists"))


def get_event(*, actor, venue_id, event_id, active_venue_id):
    venue = _scoped_venue(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    try:
        identifier = uuid.UUID(str(event_id))
    except (ValueError, TypeError, AttributeError):
        raise access_services.AccessDenied("No tenés acceso a este evento.") from None
    event = Event.objects.filter(venue=venue, id=identifier).prefetch_related("artists").first()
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
    for field in ("title", "description", "is_active"):
        if field in data:
            setattr(event, field, data[field].strip() if field in {"title", "description"} else data[field])
    event.save()
    if "artists" in data:
        event.artists.all().delete()
        EventArtist.objects.bulk_create([
            EventArtist(event=event, name=item["name"].strip(), email=item.get("email", "").strip(), position=index)
            for index, item in enumerate(data["artists"])
        ])
    return get_event(actor=actor, venue_id=venue_id, event_id=event.id, active_venue_id=active_venue_id)


def _clean_image(uploaded):
    if uploaded is None or not hasattr(uploaded, "size") or uploaded.size > MAX_EVENT_IMAGE_BYTES:
        raise EventValidationError({"image": "Subí una imagen de hasta 1 MB."})
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(uploaded)
            image_format = image.format
            if image_format not in IMAGE_EXTENSIONS:
                raise EventValidationError({"image": "Subí un JPEG, PNG o WebP válido."})
            if image.width > 4096 or image.height > 4096:
                raise EventValidationError({"image": "La imagen no puede superar 4096 × 4096 píxeles."})
            if getattr(image, "is_animated", False) or getattr(image, "n_frames", 1) > 1:
                raise EventValidationError({"image": "Las imágenes animadas no están permitidas. Subí una imagen estática."})
            image.load()
            image = ImageOps.exif_transpose(image)
            has_alpha = image.mode in {"RGBA", "LA"} or "transparency" in image.info
            alpha = image.convert("RGBA").getchannel("A") if has_alpha else None
            icc = image.info.get("icc_profile")
            if icc:
                source_profile = ImageCms.ImageCmsProfile(io.BytesIO(icc))
                clean = ImageCms.profileToProfile(
                    image.convert("RGB") if has_alpha or image.mode == "P" else image,
                    source_profile, ImageCms.createProfile("sRGB"), outputMode="RGB",
                )
            else:
                clean = image.convert("RGB")
            if alpha is not None and image_format != "JPEG":
                clean.putalpha(alpha)
            clean.info.clear()
            output = io.BytesIO()
            options = {"quality": 80} if image_format in {"JPEG", "WEBP"} else {}
            clean.save(output, format=image_format, **options)
    except (OSError, ValueError, ImageCms.PyCMSError, Image.DecompressionBombWarning, Image.DecompressionBombError):
        raise EventValidationError({"image": "Subí un JPEG, PNG o WebP válido."}) from None
    finally:
        uploaded.seek(0)
    if output.tell() > MAX_EVENT_IMAGE_BYTES:
        raise EventValidationError({"image": "La imagen procesada supera 1 MB. Elegí otra o recortala."})
    return IMAGE_EXTENSIONS[image_format], ContentFile(output.getvalue())


@transaction.atomic
def save_event_image(*, actor, venue_id, event_id, active_venue_id, uploaded, alt):
    scoped = get_event(actor=actor, venue_id=venue_id, event_id=event_id, active_venue_id=active_venue_id)
    if not isinstance(alt, str) or not alt.strip() or len(alt.strip()) > 250:
        raise EventValidationError({"image_alt": "Describí la imagen en hasta 250 caracteres."})
    extension, clean_file = _clean_image(uploaded)
    event = Event.objects.select_for_update().get(pk=scoped.pk)
    old_name = event.image.name
    storage = event.image.storage
    event.image.save(f"{event.id}/{uuid.uuid4()}.{extension}", clean_file, save=False)
    new_name = event.image.name
    event.image_alt = alt.strip()
    try:
        event.save(update_fields=["image", "image_alt", "updated_at"])
    except Exception:
        try:
            storage.delete(new_name)
        except Exception:
            logger.exception("Immediate cleanup failed for %s; reconciliation will retry", new_name)
        raise
    if old_name:
        _schedule_image_deletion(old_name, storage)
    return event


@transaction.atomic
def update_event_image_alt(*, actor, venue_id, event_id, active_venue_id, alt, image_version):
    scoped = get_event(actor=actor, venue_id=venue_id, event_id=event_id, active_venue_id=active_venue_id)
    if not isinstance(alt, str) or not alt.strip() or len(alt.strip()) > 250:
        raise EventValidationError({"image_alt": "Describí la imagen en hasta 250 caracteres."})
    event = Event.objects.select_for_update().get(pk=scoped.pk)
    if not event.image:
        raise EventValidationError({"image": "El evento no tiene imagen para describir."})
    if not isinstance(image_version, str) or image_version != event.image.name:
        raise EventValidationError({"image_version": "La imagen cambió. Actualizá la página antes de editar su descripción."})
    event.image_alt = alt.strip()
    event.save(update_fields=["image_alt", "updated_at"])
    return event


@transaction.atomic
def delete_event_image(*, actor, venue_id, event_id, active_venue_id):
    scoped = get_event(actor=actor, venue_id=venue_id, event_id=event_id, active_venue_id=active_venue_id)
    event = Event.objects.select_for_update().get(pk=scoped.pk)
    old_name = event.image.name
    if old_name:
        storage = event.image.storage
        event.image = ""
        event.image_alt = ""
        event.save(update_fields=["image", "image_alt", "updated_at"])
        _schedule_image_deletion(old_name, storage)
    return event
