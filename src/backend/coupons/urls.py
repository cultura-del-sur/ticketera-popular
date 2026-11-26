from django.urls import path

from .rest import CouponDetailView, CouponListView


urlpatterns = [
    path("events/<uuid:event_pk>/coupons/", CouponListView.as_view()),
    path("events/<uuid:event_pk>/coupons/<uuid:coupon_pk>/", CouponDetailView.as_view()),
]
