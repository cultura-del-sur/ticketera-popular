from django.contrib import admin

from .models import Event, EventArtist, EventImage, Performance


class EventArtistInline(admin.TabularInline):
    model = EventArtist
    extra = 0
    readonly_fields = ("name", "email", "position")
    can_delete = False


class EventImageInline(admin.TabularInline):
    model = EventImage
    extra = 0
    readonly_fields = ("url", "alt", "position")
    can_delete = False


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "venue", "status", "is_active", "fee_kind", "fee_value")
    list_filter = ("venue", "status", "is_active")
    search_fields = ("title", "venue__name")
    readonly_fields = ("venue", "title", "description", "is_active", "status", "fee_kind", "fee_value", "created_at", "updated_at")
    inlines = (EventArtistInline, EventImageInline)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Performance)
class PerformanceAdmin(admin.ModelAdmin):
    list_display = ("event", "starts_at", "capacity", "base_price_minor", "status")
    list_filter = ("event__venue", "status")
    readonly_fields = ("event", "starts_at", "capacity", "base_price_minor", "status", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
