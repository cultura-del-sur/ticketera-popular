from django.urls import path

from .rest import ReserveOrderView

urlpatterns = [
    path("performances/<uuid:performance_pk>/orders/", ReserveOrderView.as_view()),
]
