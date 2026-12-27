from django.urls import path
from .views import (
    DoctorDashboardView, DoctorAppointmentsView, DoctorAppointmentDetailView,
    DoctorScheduleView, DoctorAvailabilityView, DoctorAvailabilityDetailView,
    DoctorProfileView, DoctorPatientsView, DoctorPatientDetailView,
    DoctorPatientAppointmentsView, DoctorMedicalRecordsView,
    DoctorMedicalRecordDetailView, PublicDoctorListView,
    DoctorWhatsAppWebhookView, DoctorWhatsAppConfirmView, DoctorWhatsAppActionsView,
)

urlpatterns = [
    path("dashboard/", DoctorDashboardView.as_view(), name="doctor-dashboard"),
    path("appointments/", DoctorAppointmentsView.as_view(), name="doctor-appointments"),
    path("appointments/<str:appointment_id>/", DoctorAppointmentDetailView.as_view(), name="doctor-appointment-detail"),
    path("schedule/", DoctorScheduleView.as_view(), name="doctor-schedule"),
    path("availability/", DoctorAvailabilityView.as_view(), name="doctor-availability"),
    path("availability/<str:exception_id>/", DoctorAvailabilityDetailView.as_view(), name="doctor-availability-detail"),
    path("profile/", DoctorProfileView.as_view(), name="doctor-profile"),
    path("patients/", DoctorPatientsView.as_view(), name="doctor-patients"),
    path("patients/<str:patient_id>/", DoctorPatientDetailView.as_view(), name="doctor-patient-detail"),
    path("patients/<str:patient_id>/appointments/", DoctorPatientAppointmentsView.as_view(), name="doctor-patient-appointments"),
    path("medical-records/", DoctorMedicalRecordsView.as_view(), name="doctor-medical-records"),
    path("medical-records/<str:record_id>/", DoctorMedicalRecordDetailView.as_view(), name="doctor-medical-record-detail"),
    path("whatsapp/webhook/", DoctorWhatsAppWebhookView.as_view(), name="doctor-whatsapp-webhook"),
    path("whatsapp/actions/", DoctorWhatsAppActionsView.as_view(), name="doctor-whatsapp-actions"),
    path("whatsapp/confirm/", DoctorWhatsAppConfirmView.as_view(), name="doctor-whatsapp-confirm"),
    path("doctors/", PublicDoctorListView.as_view(), name="public-doctors"),
]
