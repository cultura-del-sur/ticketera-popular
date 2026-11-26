from django.urls import path

from .rest import ArtistEventDetailView, ArtistEventListView, ManagedArtistAssignmentsView, RevokeArtistAssignmentView


managed_urlpatterns = [
    path("events/<uuid:event_pk>/artist-access/", ManagedArtistAssignmentsView.as_view()),
    path("events/<uuid:event_pk>/artist-access/<uuid:assignment_pk>/revoke/", RevokeArtistAssignmentView.as_view()),
]

artist_urlpatterns = [
    path("events/", ArtistEventListView.as_view()),
    path("events/<uuid:event_pk>/", ArtistEventDetailView.as_view()),
]
