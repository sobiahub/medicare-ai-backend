from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.authentication import MongoJWTAuthentication
from .permissions import IsPatientUser
from . import services
from .serializers import AppointmentBookingSerializer,DoctorAvailabilityQuerySerializer,PatientProfileUpdateSerializer,PatientSupportSerializer,PatientChatSerializer

def error(message,code=status.HTTP_400_BAD_REQUEST,errors=None):
    data={"success":False,"message":message}
    if errors is not None:data["errors"]=errors
    return Response(data,status=code)
def pid(request):return str(request.user.get("_id"))

class PatientDashboardView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request):
        data=services.dashboard(pid(request))
        return error("Patient account not found.",status.HTTP_404_NOT_FOUND) if not data else Response({"success":True,"data":data})

class PatientDoctorListView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request):
        data=services.doctors(); return Response({"success":True,"count":len(data),"doctors":data})

class PatientDoctorDetailView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request,doctor_id):
        data=services.doctor_detail(doctor_id)
        return error("Doctor not found or not accepting appointments.",status.HTTP_404_NOT_FOUND) if not data else Response({"success":True,"doctor":data})

class PatientDoctorAvailabilityView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request,doctor_id):
        s=DoctorAvailabilityQuerySerializer(data=request.query_params)
        if not s.is_valid():return error("A valid date is required (YYYY-MM-DD).",errors=s.errors)
        day=s.validated_data["date"]
        try:slots=services.available_slots(doctor_id,day)
        except ValueError as e:return error(str(e),status.HTTP_404_NOT_FOUND)
        from doctor_panel.repositories import get_schedule
        schedule=get_schedule(doctor_id)
        return Response({"success":True,"doctor_id":doctor_id,"date":day.isoformat(),"slot_duration":schedule.get("slot_duration",30),"available_slots":slots,"count":len(slots)})

class PatientAppointmentsView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request):
        sf=(request.query_params.get("status") or "").strip().lower() or None
        period=(request.query_params.get("period") or "").strip().lower() or None
        if sf == "upcoming":
            period = period or "upcoming"
            sf = None
        if sf not in (None,"pending","confirmed","completed","cancelled"):return error("Invalid appointment status filter.")
        if period not in (None,"upcoming","past"):return error("Period must be 'upcoming' or 'past'.")
        return Response({"success":True,"data":services.appointments_list(pid(request),sf,period)})
    def post(self,request):
        s=AppointmentBookingSerializer(data=request.data)
        if not s.is_valid():return error("Invalid appointment details.",errors=s.errors)
        try:data=services.book_appointment(pid(request),s.validated_data)
        except ValueError as e:return error(str(e))
        return Response({"success":True,"message":"Appointment request submitted successfully.","appointment":data},status=status.HTTP_201_CREATED)

class PatientAppointmentDetailView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request,appointment_id):
        data=services.appointment_detail(pid(request),appointment_id)
        return error("Appointment not found.",status.HTTP_404_NOT_FOUND) if not data else Response({"success":True,"data":data,"appointment":data})

class CancelPatientAppointmentView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def patch(self,request,appointment_id):
        try:data=services.cancel_patient_appointment(pid(request),appointment_id)
        except ValueError as e:return error(str(e))
        return Response({"success":True,"message":"Appointment cancelled successfully.","appointment":data})

class PatientMedicalRecordsView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request):
        kind=(request.query_params.get("type") or "").strip().lower() or None
        if kind not in (None,"consultation","lab_report","prescription"):return error("Invalid record type. Allowed: consultation, lab_report, prescription.")
        return Response({"success":True,"data":services.medical_records(pid(request),kind)})

class PatientMedicalRecordDetailView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request,record_id):
        data=services.medical_record(pid(request),record_id)
        return error("Medical record not found.",status.HTTP_404_NOT_FOUND) if not data else Response({"success":True,"data":data,"record":data})

class PatientMedicalRecordDownloadView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request,record_id):
        data=services.medical_record(pid(request),record_id)
        if not data:return error("Medical record not found.",status.HTTP_404_NOT_FOUND)
        if not data.get("file_url"):return error("No file is attached to this medical record.",status.HTTP_404_NOT_FOUND)
        return Response({"success":True,"data":{"id":data["id"],"file_name":data.get("file_name"),"file_url":data.get("file_url")}})

class PatientProfileView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request):
        data=services.profile(pid(request))
        return error("Patient profile not found.",status.HTTP_404_NOT_FOUND) if not data else Response({"success":True,"profile":data})
    def patch(self,request):
        s=PatientProfileUpdateSerializer(data=request.data,partial=True)
        if not s.is_valid():return error("Invalid profile details.",errors=s.errors)
        if not s.validated_data:return error("No profile fields were provided.")
        try:data=services.update_profile(pid(request),s.validated_data)
        except ValueError as e:return error(str(e))
        return Response({"success":True,"message":"Profile updated successfully.","profile":data})

class PatientSupportView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request):
        data=services.support_list(pid(request)); return Response({"success":True,"count":len(data),"requests":data})
    def post(self,request):
        s=PatientSupportSerializer(data=request.data)
        if not s.is_valid():return error("Invalid support request.",errors=s.errors)
        try:data=services.submit_support(pid(request),s.validated_data)
        except ValueError as e:return error(str(e),status.HTTP_404_NOT_FOUND)
        return Response({"success":True,"message":"Your support request has been submitted.","request":data},status=status.HTTP_201_CREATED)

class PatientChatView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def post(self,request):
        s=PatientChatSerializer(data=request.data)
        if not s.is_valid():return error("Invalid chat message.",errors=s.errors)
        try:data=services.chat(pid(request),s.validated_data["message"],s.validated_data.get("conversation_id") or None)
        except ValueError as e:return error(str(e),status.HTTP_404_NOT_FOUND)
        return Response({"success":True,**data})

class PatientChatConversationsView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request):
        data=services.chat_conversations(pid(request)); return Response({"success":True,"count":len(data),"conversations":data})

class PatientChatConversationDetailView(APIView):
    authentication_classes=[MongoJWTAuthentication]; permission_classes=[IsPatientUser]
    def get(self,request,conversation_id):
        data=services.chat_conversation(pid(request),conversation_id)
        return error("Conversation not found.",status.HTTP_404_NOT_FOUND) if not data else Response({"success":True,"conversation":data})
