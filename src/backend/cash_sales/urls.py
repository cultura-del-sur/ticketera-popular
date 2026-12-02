from django.urls import path

from .rest import ConnectedCashSalesView, OfflineCashSalesView


urlpatterns = [
    path("performances/<uuid:performance_pk>/cash-sales/", ConnectedCashSalesView.as_view()),
]

venue_urlpatterns = [
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/offline-cash-sales/",
         OfflineCashSalesView.as_view()),
]
