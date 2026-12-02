from django import forms
from django.contrib import admin

from . import services
from .models import Venue, VenueMembership


class MembershipForm(forms.ModelForm):
    active = forms.BooleanField(label="Acceso activo", required=False, initial=True)

    class Meta:
        model = VenueMembership
        fields = ("user", "venue")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance._state.adding:
            self.fields["active"].initial = self.instance.active

    def clean(self):
        cleaned = super().clean()
        if self.instance._state.adding and not cleaned.get("active"):
            raise forms.ValidationError("Un acceso nuevo debe estar activo.")
        return cleaned


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "timezone", "id")
    fields = ("name", "slug", "timezone")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "slug")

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

    def save_model(self, request, obj, form, change):
        saved = services.save_venue(
            actor=request.user, name=form.cleaned_data["name"],
            timezone_name=form.cleaned_data["timezone"], venue=obj if change else None,
            slug=form.cleaned_data["slug"],
        )
        obj.pk = saved.pk


@admin.register(VenueMembership)
class VenueMembershipAdmin(admin.ModelAdmin):
    form = MembershipForm
    fields = ("user", "venue", "active")
    list_display = ("user", "venue", "active_status", "granted_at", "revoked_at")
    list_filter = ("revoked_at",)
    search_fields = ("user__username", "venue__name")

    @admin.display(boolean=True, description="Acceso activo")
    def active_status(self, obj):
        return obj.active

    def get_queryset(self, request):
        if not request.user.is_active or not request.user.is_superuser:
            return VenueMembership.objects.none()
        return services.platform_memberships(actor=request.user)

    def get_readonly_fields(self, request, obj=None):
        return ("user", "venue") if obj else ()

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

    def save_model(self, request, obj, form, change):
        if form.cleaned_data["active"]:
            saved = services.grant_venue_admin(actor=request.user, user=obj.user, venue=obj.venue)
        elif change:
            saved = services.revoke_venue_admin(actor=request.user, user=obj.user, venue=obj.venue)
        else:
            raise AssertionError("MembershipForm must reject an inactive new assignment")
        obj.pk = saved.pk
