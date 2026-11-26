from django.urls import path

from .rest import DestinationView, MercadoPagoWebhookView, OrderStatusView, PaymentExceptionsView, ReconcileOrderView, StartPaymentView, VerifyDestinationView

venue_urlpatterns = [
    path("payment-destination/", DestinationView.as_view()),
    path("payment-destination/verify/", VerifyDestinationView.as_view()),
    path("orders/<uuid:order_pk>/reconcile/", ReconcileOrderView.as_view()),
    path("payment-exceptions/", PaymentExceptionsView.as_view()),
]

public_urlpatterns = [
    path("orders/<uuid:order_pk>/", OrderStatusView.as_view()),
    path("orders/<uuid:order_pk>/payment/", StartPaymentView.as_view()),
    path("payments/mercadopago/webhook/", MercadoPagoWebhookView.as_view()),
]
