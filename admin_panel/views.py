from django.core.files.storage import default_storage

from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


from accounts.authentication import MongoJWTAuthentication
from .permissions import IsAdminUser

from .serializers import (
    DoctorCreateSerializer,
    DoctorUpdateSerializer,
    PatientUpdateSerializer,
    AppointmentCreateSerializer,
    AppointmentUpdateSerializer,
    DepartmentCreateSerializer,
    DepartmentUpdateSerializer,
    AdminUserUpdateSerializer,
    DashboardStatsSerializer,
    RecentAppointmentSerializer,
    ReportSerializer,
    ServiceCreateSerializer,
    ServiceUpdateSerializer,
)

from .services import (
    create_new_doctor,
    get_doctors,
    get_doctor,
    update_existing_doctor,
    remove_doctor,

    get_patients,
    get_patient,
    update_existing_patient,
    remove_patient,

    create_new_appointment,
    get_appointments,
    get_appointment,
    update_existing_appointment,
    remove_appointment,

    create_new_department,
    get_departments,
    get_department,
    update_existing_department,
    remove_department,

    get_users,
    get_user,
    update_existing_user,
    remove_user,

    get_admin_dashboard_statistics,
    get_admin_recent_appointments,
    generate_report,

    create_new_service,
    get_services,
    get_service,
    update_existing_service,
    remove_service,
)



class DoctorListCreateView(APIView):

    def get_authenticators(self):
        if self.request.method == "GET":
            return []

        return [MongoJWTAuthentication()]

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]

        return [IsAdminUser()]

    # GET ALL DOCTORS - PUBLIC
    def get(self, request):

        doctors = get_doctors()
        doctor_list = []

        for doctor in doctors:

            first_name = doctor.get("first_name", "")
            last_name = doctor.get("last_name", "")

            doctor_list.append({
                "id": str(doctor["_id"]),
                "first_name": first_name,
                "last_name": last_name,
                "name": f"Dr. {first_name} {last_name}".strip(),
                "email": doctor.get("email", ""),
                "phone": doctor.get("phone", ""),
                "department": doctor.get("department", ""),
                "specialization": doctor.get("specialization", ""),
                "experience": doctor.get("experience", 0),
                "qualification": doctor.get("qualification", ""),
                "image": get_doctor_image_url(request, doctor),
                "about": doctor.get("about", ""),
                "languages": doctor.get("languages", []),
                "consultation_fee": doctor.get("consultation_fee", 0),
                "status": doctor.get("status", "active"),
                "is_active": doctor.get("is_active", True),
            })

        return Response({
            "success": True,
            "count": len(doctor_list),
            "doctors": doctor_list,
        }, status=status.HTTP_200_OK)

    # CREATE DOCTOR - ADMIN ONLY
    def post(self, request):

        serializer = DoctorCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            doctor = create_new_doctor(serializer.validated_data)

        except ValueError as error:
            return Response({
                "success": False,
                "message": str(error),
            }, status=status.HTTP_400_BAD_REQUEST)

        first_name = doctor.get("first_name", "")
        last_name = doctor.get("last_name", "")

        return Response({
            "success": True,
            "message": "Doctor created successfully.",
            "doctor": {
                "id": str(doctor["_id"]),
                "first_name": first_name,
                "last_name": last_name,
                "name": f"Dr. {first_name} {last_name}".strip(),
                "email": doctor.get("email", ""),
                "phone": doctor.get("phone", ""),
                "department": doctor.get("department", ""),
                "specialization": doctor.get("specialization", ""),
                "experience": doctor.get("experience", 0),
                "qualification": doctor.get("qualification", ""),
                "image": get_doctor_image_url(request, doctor),
                "about": doctor.get("about", ""),
                "languages": doctor.get("languages", []),
                "consultation_fee": doctor.get("consultation_fee", 0),
                "status": doctor.get("status", "active"),
                "is_active": doctor.get("is_active", True),
            }
        }, status=status.HTTP_201_CREATED)


# COMMON DOCTOR IMAGE URL
def get_doctor_image_url(request, doctor):

    image_path = doctor.get("profile_image")

    if not image_path:
        return None

    image_url = default_storage.url(image_path)

    return request.build_absolute_uri(image_url)


class DoctorDetailView(APIView):

    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAdminUser]

    # DOCTOR IMAGE URL
    def get_doctor_image_url(self, request, doctor):

        image_path = doctor.get("profile_image")

        if not image_path:
            return None

        image_url = default_storage.url(image_path)

        return request.build_absolute_uri(image_url)

    # DOCTOR RESPONSE DATA
    def get_doctor_data(self, request, doctor):

        return {
            "id": str(doctor["_id"]),
            "first_name": doctor.get("first_name", ""),
            "last_name": doctor.get("last_name", ""),
            "name": f"Dr. {doctor.get('first_name', '')} {doctor.get('last_name', '')}".strip(),
            "email": doctor.get("email", ""),
            "phone": doctor.get("phone", ""),
            "department": doctor.get("department", ""),
            "specialization": doctor.get("specialization", ""),
            "experience": doctor.get("experience", 0),
            "qualification": doctor.get("qualification", ""),
            "image": self.get_doctor_image_url(request, doctor),
            "about": doctor.get("about", ""),
            "languages": doctor.get("languages", []),
            "consultation_fee": doctor.get("consultation_fee", 0),
            "status": doctor.get("status", "active"),
            "is_active": doctor.get("is_active", True),
            "created_at": doctor.get("created_at"),
            "updated_at": doctor.get("updated_at"),
        }

    # GET SINGLE DOCTOR
    def get(self, request, doctor_id):

        doctor = get_doctor(doctor_id)

        if not doctor:
            return Response(
                {
                    "success": False,
                    "message": "Doctor not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,
                "doctor": self.get_doctor_data(request, doctor)
            },
            status=status.HTTP_200_OK
        )

    # UPDATE DOCTOR
    def patch(self, request, doctor_id):

        serializer = DoctorUpdateSerializer(
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)

        try:
            updated_doctor = update_existing_doctor(
                doctor_id,
                serializer.validated_data
            )

        except ValueError as error:
            return Response(
                {
                    "success": False,
                    "message": str(error)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if not updated_doctor:
            return Response(
                {
                    "success": False,
                    "message": "Doctor not found or no valid changes provided."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,
                "message": "Doctor updated successfully.",
                "doctor": self.get_doctor_data(request, updated_doctor)
            },
            status=status.HTTP_200_OK
        )

    # DELETE DOCTOR
    def delete(self, request, doctor_id):

        deleted = remove_doctor(doctor_id)

        if not deleted:
            return Response(
                {
                    "success": False,
                    "message": "Doctor not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,
                "message": "Doctor deleted successfully."
            },
            status=status.HTTP_200_OK
        )


# COMMON DOCTOR IMAGE URL
def get_doctor_image_url(request, doctor):

    image_path = doctor.get("profile_image")

    if not image_path:
        return None

    image_url = default_storage.url(image_path)

    return request.build_absolute_uri(image_url)





class PatientListView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAdminUser
    ]

    def get(self, request):

        patients = get_patients()

        patient_list = []

        for patient in patients:

            patient_list.append({

                "id":
                    str(patient["_id"]),

                "first_name":
                    patient.get(
                        "first_name",
                        ""
                    ),

                "last_name":
                    patient.get(
                        "last_name",
                        ""
                    ),

                "name":
                    f"{patient.get('first_name', '')} "
                    f"{patient.get('last_name', '')}".strip(),

                "email":
                    patient.get(
                        "email",
                        ""
                    ),

                "phone":
                    patient.get(
                        "phone",
                        ""
                    ),

                "gender":
                    patient.get(
                        "gender",
                        ""
                    ),

                "date_of_birth":
                    patient.get(
                        "date_of_birth",
                        ""
                    ),

                "status":
                    patient.get(
                        "status",
                        "active"
                    ),

                "is_active":
                    patient.get(
                        "is_active",
                        True
                    ),

                "is_verified":
                    patient.get(
                        "is_verified",
                        False
                    ),

                "created_at":
                    patient.get(
                        "created_at"
                    ),
            })

        return Response(
            {
                "success": True,
                "count": len(patient_list),
                "patients": patient_list,
            },
            status=status.HTTP_200_OK
        )



    

class PatientDetailView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAdminUser
    ]

    # GET SINGLE PATIENT
    def get(
        self,
        request,
        patient_id
    ):

        patient = get_patient(
            patient_id
        )

        if not patient:

            return Response(
                {
                    "success": False,
                    "message":
                        "Patient not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,

                "patient": {
                    "id":
                        str(patient["_id"]),

                    "first_name":
                        patient.get(
                            "first_name",
                            ""
                        ),

                    "last_name":
                        patient.get(
                            "last_name",
                            ""
                        ),

                    "name":
                        f"{patient.get('first_name', '')} "
                        f"{patient.get('last_name', '')}".strip(),

                    "email":
                        patient.get(
                            "email",
                            ""
                        ),

                    "phone":
                        patient.get(
                            "phone",
                            ""
                        ),

                    "gender":
                        patient.get(
                            "gender",
                            ""
                        ),

                    "date_of_birth":
                        patient.get(
                            "date_of_birth",
                            ""
                        ),

                    "role":
                        patient.get(
                            "role",
                            "patient"
                        ),

                    "status":
                        patient.get(
                            "status",
                            "active"
                        ),

                    "is_active":
                        patient.get(
                            "is_active",
                            True
                        ),

                    "is_verified":
                        patient.get(
                            "is_verified",
                            False
                        ),

                    "created_at":
                        patient.get(
                            "created_at"
                        ),

                    "updated_at":
                        patient.get(
                            "updated_at"
                        ),
                }
            },
            status=status.HTTP_200_OK
        )

    # PUT
    def put(
        self,
        request,
        patient_id
    ):

        serializer = PatientUpdateSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:

            updated_patient = (
                update_existing_patient(
                    patient_id,
                    serializer.validated_data
                )
            )

        except ValueError as error:

            return Response(
                {
                    "success": False,
                    "message": str(error)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if not updated_patient:

            return Response(
                {
                    "success": False,
                    "message":
                        "Patient not found or nothing to update."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return self._patient_response(
            updated_patient,
            "Patient updated successfully."
        )

    # PATCH
    def patch(
        self,
        request,
        patient_id
    ):

        serializer = PatientUpdateSerializer(
            data=request.data,
            partial=True
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:

            updated_patient = (
                update_existing_patient(
                    patient_id,
                    serializer.validated_data
                )
            )

        except ValueError as error:

            return Response(
                {
                    "success": False,
                    "message": str(error)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if not updated_patient:

            return Response(
                {
                    "success": False,
                    "message":
                        "Patient not found or nothing to update."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return self._patient_response(
            updated_patient,
            "Patient updated successfully."
        )

    # DELETE
    def delete(
        self,
        request,
        patient_id
    ):

        patient = get_patient(
            patient_id
        )

        if not patient:

            return Response(
                {
                    "success": False,
                    "message":
                        "Patient not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        deleted = remove_patient(
            patient_id
        )

        if not deleted:

            return Response(
                {
                    "success": False,
                    "message":
                        "Unable to delete patient."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "success": True,
                "message":
                    "Patient deleted successfully."
            },
            status=status.HTTP_200_OK
        )

    # COMMON RESPONSE
    def _patient_response(
        self,
        patient,
        message
    ):

        return Response(
            {
                "success": True,
                "message": message,

                "patient": {
                    "id":
                        str(patient["_id"]),

                    "first_name":
                        patient.get(
                            "first_name",
                            ""
                        ),

                    "last_name":
                        patient.get(
                            "last_name",
                            ""
                        ),

                    "name":
                        f"{patient.get('first_name', '')} "
                        f"{patient.get('last_name', '')}".strip(),

                    "email":
                        patient.get(
                            "email",
                            ""
                        ),

                    "phone":
                        patient.get(
                            "phone",
                            ""
                        ),

                    "gender":
                        patient.get(
                            "gender",
                            ""
                        ),

                    "date_of_birth":
                        patient.get(
                            "date_of_birth",
                            ""
                        ),

                    "status":
                        patient.get(
                            "status",
                            "active"
                        ),

                    "is_active":
                        patient.get(
                            "is_active",
                            True
                        ),
                }
            },
            status=status.HTTP_200_OK
        )





class AppointmentListCreateView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAdminUser
    ]

    # GET ALL APPOINTMENTS
    def get(self, request):

        appointments = get_appointments()

        appointment_list = []

        for appointment in appointments:

            appointment_list.append({

                "id":
                    str(appointment["_id"]),

                "patient_id":
                    appointment.get(
                        "patient_id",
                        ""
                    ),

                "patient_name":
                    appointment.get(
                        "patient_name",
                        ""
                    ),

                "patient_email":
                    appointment.get(
                        "patient_email",
                        ""
                    ),

                "doctor_id":
                    appointment.get(
                        "doctor_id",
                        ""
                    ),

                "doctor_name":
                    appointment.get(
                        "doctor_name",
                        ""
                    ),

                "doctor_email":
                    appointment.get(
                        "doctor_email",
                        ""
                    ),

                "department":
                    appointment.get(
                        "department",
                        ""
                    ),

                "specialization":
                    appointment.get(
                        "specialization",
                        ""
                    ),

                "appointment_date":
                    appointment.get(
                        "appointment_date"
                    ),

                "appointment_time":
                    appointment.get(
                        "appointment_time"
                    ),

                "reason":
                    appointment.get(
                        "reason",
                        ""
                    ),

                "notes":
                    appointment.get(
                        "notes",
                        ""
                    ),

                "status":
                    appointment.get(
                        "status",
                        "pending"
                    ),

                "created_at":
                    appointment.get(
                        "created_at"
                    ),

                "updated_at":
                    appointment.get(
                        "updated_at"
                    ),
            })

        return Response(
            {
                "success": True,
                "count": len(appointment_list),
                "appointments": appointment_list,
            },
            status=status.HTTP_200_OK
        )

    # CREATE APPOINTMENT
    def post(self, request):

        serializer = AppointmentCreateSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:

            appointment = (
                create_new_appointment(
                    serializer.validated_data
                )
            )

        except ValueError as error:

            return Response(
                {
                    "success": False,
                    "message": str(error)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "success": True,

                "message":
                    "Appointment created successfully.",

                "appointment": self.serialize_appointment(
                    appointment
                )
            },
            status=status.HTTP_201_CREATED
        )

    # SERIALIZER
    def serialize_appointment(
        self,
        appointment
    ):

        return {

            "id":
                str(appointment["_id"]),

            "patient_id":
                appointment.get(
                    "patient_id",
                    ""
                ),

            "patient_name":
                appointment.get(
                    "patient_name",
                    ""
                ),

            "patient_email":
                appointment.get(
                    "patient_email",
                    ""
                ),

            "doctor_id":
                appointment.get(
                    "doctor_id",
                    ""
                ),

            "doctor_name":
                appointment.get(
                    "doctor_name",
                    ""
                ),

            "doctor_email":
                appointment.get(
                    "doctor_email",
                    ""
                ),

            "department":
                appointment.get(
                    "department",
                    ""
                ),

            "specialization":
                appointment.get(
                    "specialization",
                    ""
                ),

            "appointment_date":
                appointment.get(
                    "appointment_date"
                ),

            "appointment_time":
                appointment.get(
                    "appointment_time"
                ),

            "reason":
                appointment.get(
                    "reason",
                    ""
                ),

            "notes":
                appointment.get(
                    "notes",
                    ""
                ),

            "status":
                appointment.get(
                    "status",
                    "pending"
                ),

            "created_at":
                appointment.get(
                    "created_at"
                ),

            "updated_at":
                appointment.get(
                    "updated_at"
                ),
        }




class AppointmentDetailView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAdminUser
    ]

    # GET SINGLE APPOINTMENT
    def get(
        self,
        request,
        appointment_id
    ):

        appointment = get_appointment(
            appointment_id
        )

        if not appointment:

            return Response(
                {
                    "success": False,
                    "message":
                        "Appointment not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,
                "appointment":
                    self.serialize_appointment(
                        appointment
                    )
            },
            status=status.HTTP_200_OK
        )

    # PUT
    def put(
        self,
        request,
        appointment_id
    ):

        serializer = AppointmentUpdateSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        updated_appointment = (
            update_existing_appointment(
                appointment_id,
                serializer.validated_data
            )
        )

        if not updated_appointment:

            return Response(
                {
                    "success": False,
                    "message":
                        "Appointment not found or nothing to update."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,
                "message":
                    "Appointment updated successfully.",
                "appointment":
                    self.serialize_appointment(
                        updated_appointment
                    )
            },
            status=status.HTTP_200_OK
        )

    # PATCH
    def patch(
        self,
        request,
        appointment_id
    ):

        serializer = AppointmentUpdateSerializer(
            data=request.data,
            partial=True
        )

        serializer.is_valid(
            raise_exception=True
        )

        updated_appointment = (
            update_existing_appointment(
                appointment_id,
                serializer.validated_data
            )
        )

        if not updated_appointment:

            return Response(
                {
                    "success": False,
                    "message":
                        "Appointment not found or nothing to update."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,
                "message":
                    "Appointment updated successfully.",
                "appointment":
                    self.serialize_appointment(
                        updated_appointment
                    )
            },
            status=status.HTTP_200_OK
        )

    # DELETE
    def delete(
        self,
        request,
        appointment_id
    ):

        appointment = get_appointment(
            appointment_id
        )

        if not appointment:

            return Response(
                {
                    "success": False,
                    "message":
                        "Appointment not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        deleted = remove_appointment(
            appointment_id
        )

        if not deleted:

            return Response(
                {
                    "success": False,
                    "message":
                        "Unable to delete appointment."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "success": True,
                "message":
                    "Appointment deleted successfully."
            },
            status=status.HTTP_200_OK
        )

    # SERIALIZER
    def serialize_appointment(
        self,
        appointment
    ):

        return {

            "id":
                str(appointment["_id"]),

            "patient_id":
                appointment.get(
                    "patient_id",
                    ""
                ),

            "patient_name":
                appointment.get(
                    "patient_name",
                    ""
                ),

            "patient_email":
                appointment.get(
                    "patient_email",
                    ""
                ),

            "doctor_id":
                appointment.get(
                    "doctor_id",
                    ""
                ),

            "doctor_name":
                appointment.get(
                    "doctor_name",
                    ""
                ),

            "doctor_email":
                appointment.get(
                    "doctor_email",
                    ""
                ),

            "department":
                appointment.get(
                    "department",
                    ""
                ),

            "specialization":
                appointment.get(
                    "specialization",
                    ""
                ),

            "appointment_date":
                appointment.get(
                    "appointment_date"
                ),

            "appointment_time":
                appointment.get(
                    "appointment_time"
                ),

            "reason":
                appointment.get(
                    "reason",
                    ""
                ),

            "notes":
                appointment.get(
                    "notes",
                    ""
                ),

            "status":
                appointment.get(
                    "status",
                    "pending"
                ),

            "created_at":
                appointment.get(
                    "created_at"
                ),

            "updated_at":
                appointment.get(
                    "updated_at"
                ),
        }




# DEPARTMENT LIST + CREATE

class DepartmentListCreateView(APIView):

    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_authenticators(self):
        if self.request.method == "GET":
            return []

        return [MongoJWTAuthentication()]

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]

        return [IsAdminUser()]

    def serialize_department(self, department, request=None):

        department_status = department.get("status", "active")
        image = department.get("image", "")

        if image:

            if image.startswith(("http://", "https://")):
                image_url = image

            elif image.startswith("assets/"):
                image_url = f"/{image}"

            elif image.startswith("/"):
                image_url = image

            else:
                image_url = default_storage.url(image)

            if request:
                image_url = request.build_absolute_uri(image_url)

        else:
            image_url = ""

        return {
            "id": str(department["_id"]),
            "name": department.get("name", ""),
            "description": department.get("description", ""),
            "image": image_url,
            "icon": department.get("icon", "bi bi-hospital"),
            "services": department.get("services", []),
            "status": department_status,
            "available": department_status == "active",
            "created_at": department.get("created_at"),
            "updated_at": department.get("updated_at"),
        }

    # GET DEPARTMENTS - PUBLIC
    def get(self, request):

        try:

            departments = get_departments()

            serialized_departments = [
                self.serialize_department(department, request)
                for department in departments
                if department.get("status", "active") == "active"
            ]

            return Response({
                "success": True,
                "count": len(serialized_departments),
                "departments": serialized_departments,
            }, status=status.HTTP_200_OK)

        except Exception as error:

            return Response({
                "success": False,
                "message": str(error),
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # CREATE DEPARTMENT - ADMIN ONLY
    def post(self, request):

        serializer = DepartmentCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                "success": False,
                "errors": serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:

            department = create_new_department(
                serializer.validated_data
            )

            return Response({
                "success": True,
                "message": "Department created successfully.",
                "department": self.serialize_department(
                    department,
                    request
                ),
            }, status=status.HTTP_201_CREATED)

        except ValueError as error:

            return Response({
                "success": False,
                "message": str(error),
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as error:

            return Response({
                "success": False,
                "message": str(error),
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# DEPARTMENT DETAIL

class DepartmentDetailView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def serialize_department(self, department, request=None):
        department_status = department.get("status", "active")
        image = department.get("image", "")

        if image:
            if image.startswith(("http://", "https://")):
                image_url = image
            elif image.startswith("assets/"):
                image_url = f"/{image}"
            elif image.startswith("/"):
                image_url = image
            else:
                image_url = default_storage.url(image)

            if request:
                image_url = request.build_absolute_uri(image_url)
        else:
            image_url = ""

        return {
            "id": str(department["_id"]),
            "name": department.get("name", ""),
            "description": department.get("description", ""),
            "image": image_url,
            "icon": department.get("icon", "bi bi-hospital"),
            "services": department.get("services", []),
            "status": department_status,
            "available": department_status == "active",
            "created_at": department.get("created_at"),
            "updated_at": department.get("updated_at"),
        }

    def get(self, request, department_id):
        try:
            department = get_department(department_id)

            if not department:
                return Response({
                    "success": False,
                    "message": "Department not found.",
                }, status=status.HTTP_404_NOT_FOUND)

            return Response({
                "success": True,
                "department": self.serialize_department(
                    department,
                    request
                ),
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "success": False,
                "message": str(e),
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, department_id):
        serializer = DepartmentUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({
                "success": False,
                "errors": serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            department = update_existing_department(
                department_id,
                serializer.validated_data
            )

            if not department:
                return Response({
                    "success": False,
                    "message": "Department not found or nothing to update.",
                }, status=status.HTTP_404_NOT_FOUND)

            return Response({
                "success": True,
                "message": "Department updated successfully.",
                "department": self.serialize_department(
                    department,
                    request
                ),
            }, status=status.HTTP_200_OK)

        except ValueError as e:
            return Response({
                "success": False,
                "message": str(e),
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "success": False,
                "message": str(e),
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def patch(self, request, department_id):
        serializer = DepartmentUpdateSerializer(
            data=request.data,
            partial=True
        )

        if not serializer.is_valid():
            return Response({
                "success": False,
                "errors": serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            department = update_existing_department(
                department_id,
                serializer.validated_data
            )

            if not department:
                return Response({
                    "success": False,
                    "message": "Department not found or nothing to update.",
                }, status=status.HTTP_404_NOT_FOUND)

            return Response({
                "success": True,
                "message": "Department updated successfully.",
                "department": self.serialize_department(
                    department,
                    request
                ),
            }, status=status.HTTP_200_OK)

        except ValueError as e:
            return Response({
                "success": False,
                "message": str(e),
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "success": False,
                "message": str(e),
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, department_id):
        try:
            deleted = remove_department(department_id)

            if not deleted:
                return Response({
                    "success": False,
                    "message": "Department not found.",
                }, status=status.HTTP_404_NOT_FOUND)

            return Response({
                "success": True,
                "message": "Department deleted successfully.",
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "success": False,
                "message": str(e),
            }, status=status.HTTP_400_BAD_REQUEST)



# ADMIN USERS
class AdminUserListView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAdminUser
    ]

    def get(self, request):

        users = get_users()

        user_list = []

        for user in users:

            user_list.append(
                self.serialize_user(user)
            )

        return Response(
            {
                "success": True,
                "count": len(user_list),
                "users": user_list,
            },
            status=status.HTTP_200_OK
        )

    def serialize_user(
        self,
        user
    ):

        return {

            "id":
                str(user["_id"]),

            "first_name":
                user.get(
                    "first_name",
                    ""
                ),

            "last_name":
                user.get(
                    "last_name",
                    ""
                ),

            "email":
                user.get(
                    "email",
                    ""
                ),

            "phone":
                user.get(
                    "phone",
                    ""
                ),

            "role":
                user.get(
                    "role",
                    ""
                ),

            "is_active":
                user.get(
                    "is_active",
                    True
                ),

            "is_verified":
                user.get(
                    "is_verified",
                    False
                ),

            "created_at":
                user.get(
                    "created_at"
                ),
        }



class AdminUserDetailView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAdminUser
    ]

    # GET SINGLE USER
    def get(
        self,
        request,
        user_id
    ):

        user = get_user(
            user_id
        )

        if not user:

            return Response(
                {
                    "success": False,
                    "message":
                        "User not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,
                "user":
                    self.serialize_user(user)
            },
            status=status.HTTP_200_OK
        )

    # PATCH USER
    def patch(
        self,
        request,
        user_id
    ):

        serializer = AdminUserUpdateSerializer(
            data=request.data,
            partial=True
        )

        serializer.is_valid(
            raise_exception=True
        )

        updated_user = (
            update_existing_user(
                user_id,
                serializer.validated_data
            )
        )

        if not updated_user:

            return Response(
                {
                    "success": False,
                    "message":
                        "User not found or nothing to update."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {
                "success": True,
                "message":
                    "User updated successfully.",
                "user":
                    self.serialize_user(
                        updated_user
                    )
            },
            status=status.HTTP_200_OK
        )

    # DELETE USER
    def delete(
        self,
        request,
        user_id
    ):

        user = get_user(
            user_id
        )

        if not user:

            return Response(
                {
                    "success": False,
                    "message":
                        "User not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # Prevent admin from deleting themselves

        if str(user["_id"]) == str(
            request.user["_id"]
        ):

            return Response(
                {
                    "success": False,
                    "message":
                        "You cannot delete your own account."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        deleted = remove_user(
            user_id
        )

        if not deleted:

            return Response(
                {
                    "success": False,
                    "message":
                        "Unable to delete user."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "success": True,
                "message":
                    "User deleted successfully."
            },
            status=status.HTTP_200_OK
        )

    # SERIALIZER
    def serialize_user(
        self,
        user
    ):

        return {

            "id":
                str(user["_id"]),

            "first_name":
                user.get(
                    "first_name",
                    ""
                ),

            "last_name":
                user.get(
                    "last_name",
                    ""
                ),

            "email":
                user.get(
                    "email",
                    ""
                ),

            "phone":
                user.get(
                    "phone",
                    ""
                ),

            "role":
                user.get(
                    "role",
                    ""
                ),

            "is_active":
                user.get(
                    "is_active",
                    True
                ),

            "is_verified":
                user.get(
                    "is_verified",
                    False
                ),

            "created_at":
                user.get(
                    "created_at"
                ),
        }





# ADMIN DASHBOARD STATISTICS
class AdminDashboardStatsView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAdminUser
    ]

    def get(self, request):

        statistics = (
            get_admin_dashboard_statistics()
        )

        serializer = DashboardStatsSerializer(
            data=statistics
        )

        serializer.is_valid(
            raise_exception=True
        )

        return Response(
            {
                "success": True,
                "message":
                    "Dashboard statistics retrieved successfully.",
                "statistics":
                    serializer.validated_data
            },
            status=status.HTTP_200_OK
        )




# RECENT APPOINTMENTS
class AdminRecentAppointmentsView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAdminUser
    ]

    def get(self, request):

        appointments = (
            get_admin_recent_appointments(
                limit=5
            )
        )

        appointment_list = []

        for appointment in appointments:

            appointment_data = {

                "id":
                    str(
                        appointment["_id"]
                    ),

                "patient_id":
                    str(
                        appointment.get(
                            "patient_id",
                            ""
                        )
                    ),

                "patient_name":
                    appointment.get(
                        "patient_name",
                        ""
                    ),

                "patient_email":
                    appointment.get(
                        "patient_email",
                        ""
                    ),

                "doctor_id":
                    str(
                        appointment.get(
                            "doctor_id",
                            ""
                        )
                    ),

                "doctor_name":
                    appointment.get(
                        "doctor_name",
                        ""
                    ),

                "doctor_email":
                    appointment.get(
                        "doctor_email",
                        ""
                    ),

                "department":
                    appointment.get(
                        "department",
                        ""
                    ),

                "specialization":
                    appointment.get(
                        "specialization",
                        ""
                    ),

                "appointment_date":
                    appointment.get(
                        "appointment_date",
                        ""
                    ),

                "appointment_time":
                    appointment.get(
                        "appointment_time",
                        ""
                    ),

                "reason":
                    appointment.get(
                        "reason",
                        ""
                    ),

                "notes":
                    appointment.get(
                        "notes",
                        ""
                    ),

                "status":
                    appointment.get(
                        "status",
                        "pending"
                    ),

                "created_at":
                    (
                        appointment.get(
                            "created_at"
                        ).isoformat()
                        if appointment.get(
                            "created_at"
                        )
                        else ""
                    ),
            }

            serializer = RecentAppointmentSerializer(
                data=appointment_data
            )

            serializer.is_valid(
                raise_exception=True
            )

            appointment_list.append(
                serializer.validated_data
            )

        return Response(
            {
                "success": True,

                "count":
                    len(appointment_list),

                "appointments":
                    appointment_list,
            },

            status=status.HTTP_200_OK
        )






class AdminReportsView(APIView):

    authentication_classes = [
        MongoJWTAuthentication
    ]

    permission_classes = [
        IsAuthenticated
    ]

    def get(self, request):

        print("================================")
        print("REPORT API STARTED")
        print("================================")

        period = request.query_params.get(
            "period",
            "This Month"
        )

        print("Requested period:", period)

        serializer = ReportSerializer(
            data={
                "period": period
            }
        )

        serializer.is_valid(
            raise_exception=True
        )

        period = serializer.validated_data[
            "period"
        ]

        print("Validated period:", period)

        report = generate_report(
            period
        )

        print("Report generated successfully")

        return Response(
            {
                "success": True,
                "message":
                    "Report generated successfully.",
                "report": report
            },
            status=status.HTTP_200_OK
        )









# ==========================================
# SERVICE IMAGE URL
# ==========================================

def get_service_image_url(request, service):

    image_path = service.get("image", "")

    if not image_path:
        return ""

    # Uploaded service images
    if image_path.startswith("services/"):

        image_url = default_storage.url(image_path)

        return request.build_absolute_uri(image_url)

    # Preserve existing static or external image paths
    return image_path


# ==========================================
# SERVICE RESPONSE SERIALIZER
# ==========================================

def serialize_service(request, service):

    service_status = service.get("status", "active")

    return {
        "id": str(service["_id"]),
        "title": service.get("title", ""),
        "category": service.get("category", ""),
        "image": get_service_image_url(request, service),
        "description": service.get("description", ""),
        "longDescription": service.get("longDescription", ""),
        "doctors": service.get("doctors", 0),
        "patients": service.get("patients", "0"),
        "features": service.get("features", []),
        "status": service_status,
        "available": service_status == "active",
        "featured": service.get("featured", False),

        "created_at": (
            service["created_at"].isoformat()
            if service.get("created_at") else None
        ),

        "updated_at": (
            service["updated_at"].isoformat()
            if service.get("updated_at") else None
        ),
    }


# ==========================================
# ADMIN SERVICES LIST + CREATE
# ==========================================

class ServiceListCreateView(APIView):

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_authenticators(self):
        if self.request.method == "GET":
            return []

        return [MongoJWTAuthentication()]

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]

        return [IsAdminUser()]

    # GET SERVICES - PUBLIC
    def get(self, request):

        services = get_services(active_only=True)

        return Response({
            "success": True,
            "count": len(services),
            "services": [
                serialize_service(request, service)
                for service in services
            ]
        }, status=status.HTTP_200_OK)

    # CREATE SERVICE - ADMIN ONLY
    def post(self, request):

        serializer = ServiceCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:

            service = create_new_service(
                serializer.validated_data
            )

            return Response({
                "success": True,
                "message": "Service created successfully.",
                "service": serialize_service(request, service)
            }, status=status.HTTP_201_CREATED)

        except ValueError as error:

            return Response({
                "success": False,
                "message": str(error)
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as error:

            return Response({
                "success": False,
                "message": str(error)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



# ==========================================
# ADMIN SERVICE DETAIL + UPDATE + DELETE
# ==========================================

class ServiceDetailView(APIView):

    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAdminUser]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request, service_id):

        service = get_service(service_id)

        if not service:

            return Response({
                "success": False,
                "message": "Service not found."
            }, status=status.HTTP_404_NOT_FOUND)

        return Response({
            "success": True,
            "service": serialize_service(request, service)
        }, status=status.HTTP_200_OK)

    def put(self, request, service_id):

        serializer = ServiceUpdateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        return self.update_service_data(
            request,
            service_id,
            serializer.validated_data
        )

    def patch(self, request, service_id):

        serializer = ServiceUpdateSerializer(
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)

        return self.update_service_data(
            request,
            service_id,
            serializer.validated_data
        )

    def update_service_data(self, request, service_id, data):

        try:

            service = update_existing_service(
                service_id,
                data
            )

            if not service:

                return Response({
                    "success": False,
                    "message": "Service not found."
                }, status=status.HTTP_404_NOT_FOUND)

            return Response({
                "success": True,
                "message": "Service updated successfully.",
                "service": serialize_service(request, service)
            }, status=status.HTTP_200_OK)

        except ValueError as error:

            return Response({
                "success": False,
                "message": str(error)
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as error:

            return Response({
                "success": False,
                "message": str(error)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, service_id):

        try:

            deleted = remove_service(service_id)

            if not deleted:

                return Response({
                    "success": False,
                    "message": "Service not found."
                }, status=status.HTTP_404_NOT_FOUND)

            return Response({
                "success": True,
                "message": "Service deleted successfully."
            }, status=status.HTTP_200_OK)

        except Exception as error:

            return Response({
                "success": False,
                "message": str(error)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==========================================
# PUBLIC SERVICES
# ==========================================

class PublicServiceListView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):

        services = get_services(active_only=True)

        return Response({
            "success": True,
            "count": len(services),
            "services": [
                serialize_service(request, service)
                for service in services
            ]
        }, status=status.HTTP_200_OK)

class PublicFeaturedServiceListView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):

        services = get_services(
            active_only=True,
            featured_only=True
        )

        return Response({
            "success": True,
            "count": len(services),
            "services": [
                serialize_service(request, service)
                for service in services
            ]
        }, status=status.HTTP_200_OK)