from django.urls import path

from .rest import QuoteView, ValidateQuoteView

urlpatterns = [
    path("performances/<uuid:performance_pk>/quote/", QuoteView.as_view()),
    path("performances/<uuid:performance_pk>/quote/validate/", ValidateQuoteView.as_view()),
]
