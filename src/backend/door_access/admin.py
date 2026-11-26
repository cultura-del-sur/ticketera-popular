from django.contrib import admin

from .models import DoorAssignment


@admin.register(DoorAssignment)
class DoorAssignmentAdmin(admin.ModelAdmin):
    list_display = ("user", "performance", "granted_at", "revoked_at")
    list_filter = ("revoked_at",)
    search_fields = ("user__username", "performance__event__title")
    readonly_fields = ("granted_at", "granted_by", "revoked_at", "revoked_by")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
