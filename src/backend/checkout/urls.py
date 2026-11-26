from django.urls import path

from .rest import ConfirmInvitationView, ReserveOrderView

urlpatterns = [
    path("performances/<uuid:performance_pk>/orders/", ReserveOrderView.as_view()),
    path("orders/<uuid:order_pk>/confirm-invitation/", ConfirmInvitationView.as_view()),
]
