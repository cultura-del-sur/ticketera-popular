"""Audited backfill of marks on an immutable paper admission list."""

import hashlib
import json
import uuid
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from access.models import VenueMembership
from access.services import AccessDenied
from catalog.models import Performance
from checkout.models import Ticket

from .models import DoorControl, PaperAdmission, PaperBackfillBatch, PaperSnapshot
from .paper import _performance


class PaperAttendanceError(Exception):
    def __init__(self, code, message, status=409):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def _scope(*, actor, venue_id, event_id, performance_id, active_venue_id):
    performance = _performance(actor=actor, venue_id=venue_id, event_id=event_id,
                               performance_id=performance_id, active_venue_id=active_venue_id)
    snapshot = PaperSnapshot.objects.filter(performance=performance).first()
    if snapshot is None:
        raise PaperAttendanceError("snapshot_missing", "La lista de papel todavía no fue generada.", 404)
    control = DoorControl.objects.filter(performance=performance).first()
    if control is None or control.mode != DoorControl.Mode.PAPER or control.locked_at is None:
        raise PaperAttendanceError("paper_mode_required", "La función no está bloqueada en modo papel.")
    return performance, snapshot


def attendance_status(*, actor, venue_id, event_id, performance_id, active_venue_id):
    performance, snapshot = _scope(actor=actor, venue_id=venue_id, event_id=event_id,
                                   performance_id=performance_id, active_venue_id=active_venue_id)
    admissions = {str(item.ticket_id): item for item in PaperAdmission.objects.filter(
        snapshot=snapshot,
    ).select_related("admitted_by")}
    rows = []
    for item in snapshot.document.get("confirmed_tickets", []):
        admission = admissions.get(item["ticket_id"])
        rows.append({**item, "admission": {
            "id": str(admission.id), "admitted_at": admission.admitted_at.isoformat(),
            "recorded_at": admission.recorded_at.isoformat(),
            "recorded_by": admission.admitted_by.get_username(),
        } if admission else None})
    return {"performance_id": str(performance.id), "snapshot_id": str(snapshot.id),
            "snapshot_generated_at": snapshot.generated_at.isoformat(),
            "venue_timezone": performance.event.venue.timezone,
            "event_title": snapshot.document.get("event_title", performance.event.title),
            "rows": rows}


def _input(data, snapshot):
    if not isinstance(data, dict):
        raise PaperAttendanceError("invalid_request", "Seleccioná las marcas que querés registrar.", 400)
    try:
        key = uuid.UUID(str(data.get("idempotency_key")))
    except (TypeError, ValueError, AttributeError):
        raise PaperAttendanceError("invalid_request", "La clave de reintento no es válida.", 400) from None
    ids = data.get("ticket_ids")
    if not isinstance(ids, list) or not 1 <= len(ids) <= 100 or any(
        not isinstance(item, str) or not 1 <= len(item) <= 128 for item in ids
    ):
        raise PaperAttendanceError("invalid_request", "Elegí entre 1 y 100 entradas de la lista.", 400)
    raw_at = data.get("actual_entry_at")
    try:
        actual_at = parse_datetime(raw_at) if isinstance(raw_at, str) else None
    except ValueError:
        actual_at = None
    if actual_at is None or timezone.is_naive(actual_at):
        raise PaperAttendanceError("invalid_request", "Ingresá fecha y hora de ingreso con zona horaria.", 400)
    if actual_at < snapshot.generated_at or actual_at > timezone.now() + timedelta(minutes=5):
        raise PaperAttendanceError("invalid_request", "La hora de ingreso debe ser posterior a la lista y no futura.", 400)
    fingerprint = hashlib.sha256(json.dumps(
        [str(snapshot.id), ids, actual_at.isoformat()], separators=(",", ":"),
    ).encode()).hexdigest()
    return key, ids, actual_at, fingerprint


def record_attendance(*, actor, venue_id, event_id, performance_id, active_venue_id, data):
    scoped, snapshot_ref = _scope(actor=actor, venue_id=venue_id, event_id=event_id,
                                  performance_id=performance_id, active_venue_id=active_venue_id)
    key, ids, actual_at, fingerprint = _input(data, snapshot_ref)
    with transaction.atomic():
        performance = Performance.objects.select_for_update().get(pk=scoped.pk)
        if not VenueMembership.objects.select_for_update().filter(
            user=actor, venue_id=venue_id, revoked_at__isnull=True,
        ).exists():
            raise AccessDenied("No tenés acceso a esta función.")
        control = DoorControl.objects.select_for_update().get(performance=performance)
        if control.mode != DoorControl.Mode.PAPER or control.locked_at is None:
            raise PaperAttendanceError("paper_mode_required", "La función no está bloqueada en modo papel.")
        snapshot = PaperSnapshot.objects.get(pk=snapshot_ref.pk, performance=performance)
        previous = PaperBackfillBatch.objects.filter(idempotency_key=key).first()
        if previous is not None:
            if previous.snapshot_id != snapshot.id or previous.request_fingerprint != fingerprint:
                raise PaperAttendanceError("idempotency_conflict", "Esta clave ya corresponde a otro lote.")
            return {"batch_id": str(previous.id), "outcomes": previous.outcomes}

        printed_ids = {row.get("ticket_id") for row in snapshot.document.get("confirmed_tickets", [])}
        parsed = {}
        for raw in ids:
            try:
                parsed[raw] = uuid.UUID(raw)
            except ValueError:
                pass
        tickets = {str(ticket.id): ticket for ticket in Ticket.objects.filter(
            pk__in=parsed.values(), order__performance=performance,
        )}
        existing = {str(item.ticket_id): item for item in PaperAdmission.objects.filter(
            ticket_id__in=[ticket.pk for ticket in tickets.values()],
        )}
        now = timezone.now()
        batch = PaperBackfillBatch.objects.create(
            snapshot=snapshot, idempotency_key=key, request_fingerprint=fingerprint,
            submitted_by=actor, submitted_at=now, actual_entry_at=actual_at, outcomes=[],
        )
        outcomes = []
        seen = set()
        for raw in ids:
            identifier = str(parsed[raw]) if raw in parsed else None
            if identifier is None or identifier not in printed_ids or identifier not in tickets:
                outcomes.append({"ticket_id": raw, "result": "invalid"})
            elif identifier in seen:
                outcomes.append({"ticket_id": raw, "result": "duplicate_in_batch"})
            elif identifier in existing:
                item = existing[identifier]
                outcomes.append({"ticket_id": raw, "result": "already_recorded",
                                 "admission_id": str(item.id),
                                 "admitted_at": item.admitted_at.isoformat(),
                                 "recorded_at": item.recorded_at.isoformat(),
                                 "recorded_by": item.admitted_by.get_username()})
            else:
                admission = PaperAdmission.objects.create(
                    ticket=tickets[identifier], snapshot=snapshot, batch=batch,
                    admitted_by=actor, admitted_at=actual_at, recorded_at=now,
                )
                outcomes.append({"ticket_id": raw, "result": "saved", "admission_id": str(admission.id),
                                 "admitted_at": actual_at.isoformat(), "recorded_at": now.isoformat(),
                                 "recorded_by": actor.get_username()})
            if identifier:
                seen.add(identifier)
        batch.outcomes = outcomes
        batch.save(update_fields=["outcomes"])
        return {"batch_id": str(batch.id), "outcomes": outcomes}
