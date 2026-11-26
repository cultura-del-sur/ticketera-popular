from django.urls import path

from .rest import AdmitTicketView, DoorAssignmentDetailView, DoorAssignmentsView, DoorPerformanceView, DoorTicketSearchView, DoorWorkspaceView, MobileDoorSignInView, PaperClosureView, PaperSnapshotView, PendingBuyerCaseView, PendingBuyerRefreshView, PaperAttendanceView


venue_urlpatterns = [
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/paper/attendance/", PaperAttendanceView.as_view()),
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/paper/pending/<uuid:order_pk>/", PendingBuyerCaseView.as_view()),
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/paper/pending/<uuid:order_pk>/refresh/", PendingBuyerRefreshView.as_view()),
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/paper/closure/", PaperClosureView.as_view()),
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/paper/snapshot/", PaperSnapshotView.as_view()),
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/door-assignments/", DoorAssignmentsView.as_view()),
    path("events/<uuid:event_pk>/performances/<uuid:performance_pk>/door-assignments/<int:user_pk>/", DoorAssignmentDetailView.as_view()),
]

door_urlpatterns = [
    path("mobile-sign-in/", MobileDoorSignInView.as_view()),
    path("performances/", DoorWorkspaceView.as_view()),
    path("performances/<uuid:performance_pk>/", DoorPerformanceView.as_view()),
    path("performances/<uuid:performance_pk>/admissions/", AdmitTicketView.as_view()),
    path("performances/<uuid:performance_pk>/tickets/", DoorTicketSearchView.as_view()),
]
