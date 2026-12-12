from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from catalog.publication_rest import PublicAvailabilityView
from catalog.publication_rest import PublicEventListView, PublicEventDetailView, PublicVenueView
from payments.urls import public_urlpatterns as payment_public_urls, venue_urlpatterns as payment_venue_urls
from artist_access.urls import managed_urlpatterns as artist_managed_urls, artist_urlpatterns
from door_access.urls import venue_urlpatterns as door_venue_urls, door_urlpatterns
from cash_sales import urls as cash_sales_urls
from .health import live, ready
from platform_config.public import public_config

urlpatterns = [
    path("health/live/", live),
    path("health/ready/", ready),
    path("admin/", admin.site.urls),
    path("api/v1/", include("access.urls")),
    path("api/v1/public/", include("pricing.urls")),
    path("api/v1/public/", include("checkout.urls")),
    path("api/v1/public/", include(payment_public_urls)),
    path("api/v1/venues/<uuid:venue_pk>/", include("catalog.urls")),
    path("api/v1/venues/<uuid:venue_pk>/", include("coupons.urls")),
    path("api/v1/venues/<uuid:venue_pk>/", include(payment_venue_urls)),
    path("api/v1/venues/<uuid:venue_pk>/", include(artist_managed_urls)),
    path("api/v1/venues/<uuid:venue_pk>/", include(door_venue_urls)),
    path("api/v1/venues/<uuid:venue_pk>/", include(cash_sales_urls.venue_urlpatterns)),
    path("api/v1/artists/", include(artist_urlpatterns)),
    path("api/v1/door/", include(door_urlpatterns)),
    path("api/v1/door/", include(cash_sales_urls)),
    path("api/v1/public/config/", public_config),
    path("api/v1/public/performances/<uuid:performance_pk>/availability/", PublicAvailabilityView.as_view()),
    path("api/v1/public/venues/<str:venue_ref>/", PublicVenueView.as_view()),
    path("api/v1/public/venues/<str:venue_ref>/events/", PublicEventListView.as_view()),
    path("api/v1/public/venues/<str:venue_ref>/events/<uuid:event_pk>/", PublicEventDetailView.as_view()),
]

if settings.DEPLOY_ENV == "local" and settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
