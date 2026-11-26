from django.contrib import admin

from . import services
from .models import PaymentAttempt, PaymentDestination


@admin.register(PaymentDestination)
class PaymentDestinationAdmin(admin.ModelAdmin):
    list_display = ("venue", "environment", "expected_seller_id", "verified_at")
    fields = ("venue", "environment", "expected_seller_id", "credential_ref",
              "verified_seller_id", "verified_at")

    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        fields = ("verified_seller_id", "verified_at")
        return fields + (("venue", "environment") if obj else ())

    def save_model(self, request, obj, form, change):
        saved = services.provision_destination(
            actor=request.user, venue=obj.venue, environment=obj.environment,
            expected_seller_id=obj.expected_seller_id, credential_ref=obj.credential_ref,
        )
        obj.pk = saved.pk


@admin.register(PaymentAttempt)
class PaymentAttemptAdmin(admin.ModelAdmin):
    list_display = ("order", "destination", "amount_minor", "status", "provider_order_id", "started_at")
    readonly_fields = ("order", "destination", "provider_idempotency_key", "provider_order_id",
                       "credential_fingerprint",
                       "amount_minor", "currency", "checkout_url", "status", "last_error_code",
                       "started_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
