"""The venue's event table: filters, per-event summaries and the fixed order (story 6.12)."""

import unicodedata
from dataclasses import dataclass
from datetime import timezone as dt_timezone

from django.db.models import Case, Count, F, IntegerField, Max, OuterRef, Q, Subquery, Sum, Value, When
from django.db.models.functions import Coalesce
from django.utils import timezone

from cash_sales.models import CashAdmission
from checkout.models import Order, Ticket

from .models import Event, Performance
from .publication import event_publication
from .services import EventValidationError, _scoped_venue

STATUSES = ("draft", "scheduled", "public", "hidden")
PERIODS = ("upcoming", "past")
MAX_QUERY = 200


@dataclass(frozen=True)
class TableFilters:
    q: str = ""
    status: str = ""
    period: str = ""

    @classmethod
    def parse(cls, params):
        """Read `q`, `status` and `period`; empty values mean «Todos»."""
        def read(name):
            value = params.get(name, "") if params is not None else ""
            return value.strip() if isinstance(value, str) else ""

        q, status, period = read("q"), read("status"), read("period")
        errors = {}
        if len(q) > MAX_QUERY:
            errors["q"] = f"La búsqueda no puede superar {MAX_QUERY} caracteres."
        if status and status not in STATUSES:
            errors["status"] = "Elegí un estado de publicación válido."
        if period and period not in PERIODS:
            errors["period"] = "Elegí próximos o pasados."
        if errors:
            raise EventValidationError(errors)
        return cls(q=q, status=status, period=period)


def fold(text):
    """Lowercase without accents, so «Peña» matches «pena» and «PEÑA»."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _status_q(status, now):
    # Mirrors publication.event_publication.
    hidden = Q(is_active=False) | Q(status="hidden")
    released = Q(is_active=True, status="public", publication_at__isnull=False)
    return {
        "hidden": hidden,
        "draft": ~hidden & ~(Q(status="public") & Q(publication_at__isnull=False)),
        "scheduled": released & Q(publication_at__gt=now),
        "public": released & Q(publication_at__lte=now),
    }[status]


def _per_event(queryset, value):
    """One aggregate per event, as a correlated subquery."""
    return Subquery(queryset.order_by().values("event_key").annotate(value=value).values("value")[:1])


def _annotated(queryset, now):
    performances = Performance.objects.filter(event=OuterRef("pk")).annotate(event_key=F("event_id"))
    tickets = Ticket.objects.filter(
        order__performance__event=OuterRef("pk"), order__status=Order.Status.ISSUED,
    ).annotate(event_key=F("order__performance__event_id"))
    cash = CashAdmission.objects.filter(
        sale__performance__event=OuterRef("pk"),
    ).annotate(event_key=F("sale__performance__event_id"))
    next_start = Performance.objects.filter(event=OuterRef("pk"), starts_at__gt=now).order_by("starts_at").values("starts_at")[:1]
    return queryset.annotate(
        performance_count=Coalesce(_per_event(performances, Count("pk")), Value(0)),
        capacity_total=Coalesce(_per_event(performances, Sum("capacity")), Value(0)),
        last_start=_per_event(performances, Max("starts_at")),
        next_start=Subquery(next_start),
        sold_online=Coalesce(_per_event(tickets, Count("pk")), Value(0)),
        sold_cash=Coalesce(_per_event(cash, Count("pk")), Value(0)),
    ).annotate(
        table_group=Case(
            When(next_start__isnull=False, then=Value(0)),
            When(performance_count=0, then=Value(1)),
            default=Value(2), output_field=IntegerField(),
        ),
    )


def event_period(event):
    """«upcoming» when a performance has not started yet or there are none; otherwise «past»."""
    return "upcoming" if event.next_start is not None or event.performance_count == 0 else "past"


def _instant(value):
    return value.astimezone(dt_timezone.utc).isoformat().replace("+00:00", "Z") if value else None


def event_summary(event, *, now):
    """The table fields of one row; its publication status is read at `now`, the instant the filters used."""
    publication_status = event_publication(event, now=now)
    return {
        "status": publication_status["state"],
        "publication_status": publication_status,
        "performance_count": event.performance_count,
        "next_starts_at": _instant(event.next_start),
        "last_starts_at": _instant(event.last_start),
        "period": event_period(event),
        "sold": event.sold_online + event.sold_cash,
        "capacity": event.capacity_total,
    }


def list_event_rows(*, actor, venue_id, active_venue_id, query=None, now=None):
    """The venue's events, filtered and in the table's fixed order, plus the unfiltered venue total."""
    venue = _scoped_venue(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    filters = TableFilters.parse(query)
    now = now or timezone.now()
    scope = Event.objects.filter(venue=venue)
    total = scope.count()
    rows = scope
    if filters.q:
        needle = fold(filters.q)
        rows = rows.filter(id__in=[
            identifier for identifier, title in scope.values_list("id", "title") if needle in fold(title)
        ])
    if filters.status:
        rows = rows.filter(_status_q(filters.status, now))
    rows = _annotated(rows, now)
    if filters.period == "upcoming":
        rows = rows.filter(table_group__in=[0, 1])
    elif filters.period == "past":
        rows = rows.filter(table_group=2)
    rows = rows.select_related("venue").prefetch_related("artists", "images").order_by(
        "table_group", F("next_start").asc(nulls_last=True), F("last_start").desc(nulls_last=True), "-created_at", "id",
    )
    return list(rows), total
