from django.urls import path

from .rest import AdmitTicketView, DoorAssignmentDetailView, DoorAssignmentsView, DoorPerformanceView, DoorWorkspaceView


venue_urlpatterns = [
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/door-assignments/", DoorAssignmentsView.as_view()),
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/door-assignments/<int:user_pk>/", DoorAssignmentDetailView.as_view()),
]

door_urlpatterns = [
    path("performances/", DoorWorkspaceView.as_view()),
    path("performances/<uuid:performance_pk>/", DoorPerformanceView.as_view()),
    path("performances/<uuid:performance_pk>/admissions/", AdmitTicketView.as_view()),
]
