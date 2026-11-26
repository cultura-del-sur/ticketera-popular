from django.urls import path

from .rest import ArtistEventDetailView, ArtistEventListView, ManagedArtistAssignmentsView, RevokeArtistAssignmentView
from .report_rest import ArtistSalesReportView, VenueSalesReportView
from .export_rest import ArtistSalesExportView, VenueSalesExportView


managed_urlpatterns = [
    path("events/<uuid:event_pk>/sales/export/", VenueSalesExportView.as_view()),
    path("events/<uuid:event_pk>/sales/", VenueSalesReportView.as_view()),
    path("events/<uuid:event_pk>/artist-access/", ManagedArtistAssignmentsView.as_view()),
    path("events/<uuid:event_pk>/artist-access/<uuid:assignment_pk>/revoke/", RevokeArtistAssignmentView.as_view()),
]

artist_urlpatterns = [
    path("events/", ArtistEventListView.as_view()),
    path("events/<uuid:event_pk>/sales/export/", ArtistSalesExportView.as_view()),
    path("events/<uuid:event_pk>/sales/", ArtistSalesReportView.as_view()),
    path("events/<uuid:event_pk>/", ArtistEventDetailView.as_view()),
]
