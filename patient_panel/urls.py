from django.urls import path
from .views import (PatientDashboardView,PatientDoctorListView,PatientDoctorDetailView,PatientDoctorAvailabilityView,PatientAppointmentsView,PatientAppointmentDetailView,CancelPatientAppointmentView,PatientMedicalRecordsView,PatientMedicalRecordDetailView,PatientMedicalRecordDownloadView,PatientProfileView,PatientSupportView,PatientChatView,PatientChatConversationsView,PatientChatConversationDetailView)
urlpatterns=[
 path("dashboard/",PatientDashboardView.as_view(),name="patient-dashboard"),
 path("doctors/",PatientDoctorListView.as_view(),name="patient-doctors"),
 path("doctors/<str:doctor_id>/",PatientDoctorDetailView.as_view(),name="patient-doctor-detail"),
 path("doctors/<str:doctor_id>/availability/",PatientDoctorAvailabilityView.as_view(),name="patient-doctor-availability"),
 path("appointments/",PatientAppointmentsView.as_view(),name="patient-appointments"),
 path("appointments/<str:appointment_id>/",PatientAppointmentDetailView.as_view(),name="patient-appointment-detail"),
 path("appointments/<str:appointment_id>/cancel/",CancelPatientAppointmentView.as_view(),name="patient-appointment-cancel"),
 path("medical-records/",PatientMedicalRecordsView.as_view(),name="patient-medical-records"),
 path("medical-records/<str:record_id>/",PatientMedicalRecordDetailView.as_view(),name="patient-medical-record-detail"),
 path("medical-records/<str:record_id>/download/",PatientMedicalRecordDownloadView.as_view(),name="patient-medical-record-download"),
 path("profile/",PatientProfileView.as_view(),name="patient-profile"),
 path("support/",PatientSupportView.as_view(),name="patient-support"),
 path("chat/",PatientChatView.as_view(),name="patient-chat"),
 path("chat/conversations/",PatientChatConversationsView.as_view(),name="patient-chat-conversations"),
 path("chat/conversations/<str:conversation_id>/",PatientChatConversationDetailView.as_view(),name="patient-chat-conversation-detail"),
]
