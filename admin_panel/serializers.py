from rest_framework import serializers


class DoctorCreateSerializer(serializers.Serializer):

    first_name = serializers.CharField(max_length=50)
    last_name = serializers.CharField(max_length=50)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=20)
    password = serializers.CharField(write_only=True, min_length=8)

    department = serializers.CharField(max_length=100)
    specialization = serializers.CharField(max_length=100)
    experience = serializers.IntegerField(min_value=0)

    qualification = serializers.CharField(
        max_length=150
    )

    profile_image = serializers.ImageField(
        required=False,
        allow_null=True
    )

    about = serializers.CharField(
        required=False,
        allow_blank=True
    )

    languages = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        allow_empty=True
    )

    consultation_fee = serializers.IntegerField(
        min_value=0
    )

    def validate_first_name(self, value):
        return value.strip()

    def validate_last_name(self, value):
        return value.strip()

    def validate_email(self, value):
        return value.strip().lower()

    def validate_phone(self, value):
        return value.strip()

    def validate_department(self, value):
        return value.strip()

    def validate_specialization(self, value):
        return value.strip()

    def validate_qualification(self, value):
        return value.strip()

    def validate_about(self, value):
        return value.strip()

    def validate_languages(self, value):
        return list(dict.fromkeys(
            language.strip()
            for language in value
            if language.strip()
        ))


class DoctorUpdateSerializer(serializers.Serializer):

    first_name = serializers.CharField(
        max_length=50,
        required=False
    )

    last_name = serializers.CharField(
        max_length=50,
        required=False
    )

    email = serializers.EmailField(
        required=False
    )

    phone = serializers.CharField(
        max_length=20,
        required=False
    )

    department = serializers.CharField(
        max_length=100,
        required=False
    )

    specialization = serializers.CharField(
        max_length=100,
        required=False
    )

    experience = serializers.IntegerField(
        min_value=0,
        required=False
    )

    qualification = serializers.CharField(
        max_length=150,
        required=False
    )

    profile_image = serializers.ImageField(
        required=False,
        allow_null=True
    )

    about = serializers.CharField(
        required=False,
        allow_blank=True
    )

    languages = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        allow_empty=True
    )

    consultation_fee = serializers.IntegerField(
        min_value=0,
        required=False
    )

    status = serializers.ChoiceField(
        choices=["active", "inactive"],
        required=False
    )

    def validate_first_name(self, value):
        return value.strip()

    def validate_last_name(self, value):
        return value.strip()

    def validate_email(self, value):
        return value.strip().lower()

    def validate_phone(self, value):
        return value.strip()

    def validate_department(self, value):
        return value.strip()

    def validate_specialization(self, value):
        return value.strip()

    def validate_qualification(self, value):
        return value.strip()

    def validate_about(self, value):
        return value.strip()

    def validate_languages(self, value):
        return list(dict.fromkeys(
            language.strip()
            for language in value
            if language.strip()
        ))


# PATIENT SERIALIZERS
class PatientUpdateSerializer(serializers.Serializer):

    first_name = serializers.CharField(
        max_length=50,
        required=False
    )

    last_name = serializers.CharField(
        max_length=50,
        required=False
    )

    email = serializers.EmailField(
        required=False
    )

    phone = serializers.CharField(
        max_length=20,
        required=False,
        allow_blank=True
    )

    gender = serializers.ChoiceField(
        choices=[
            "male",
            "female",
            "other"
        ],
        required=False
    )

    date_of_birth = serializers.CharField(
        required=False,
        allow_blank=True
    )

    status = serializers.ChoiceField(
        choices=[
            "active",
            "inactive"
        ],
        required=False
    )

    def validate_first_name(self, value):
        return value.strip()

    def validate_last_name(self, value):
        return value.strip()

    def validate_email(self, value):
        return value.strip().lower()

    def validate_phone(self, value):
        return value.strip()

    def validate_date_of_birth(self, value):
        return value.strip()




# APPOINTMENT SERIALIZERS
class AppointmentCreateSerializer(serializers.Serializer):

    patient_id = serializers.CharField()

    doctor_id = serializers.CharField()

    appointment_date = serializers.DateField()

    appointment_time = serializers.TimeField()

    reason = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )

    notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True
    )

    status = serializers.ChoiceField(
        choices=[
            "pending",
            "confirmed",
            "completed",
            "cancelled"
        ],
        required=False,
        default="pending"
    )


class AppointmentUpdateSerializer(serializers.Serializer):

    appointment_date = serializers.DateField(
        required=False
    )

    appointment_time = serializers.TimeField(
        required=False
    )

    reason = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )

    notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True
    )

    status = serializers.ChoiceField(
        choices=[
            "pending",
            "confirmed",
            "completed",
            "cancelled"
        ],
        required=False
    )
    




# DEPARTMENT SERIALIZERS

class DepartmentImageValidationMixin:

    def validate_image(self, image):
        if image is None:
            return image

        allowed_types = [
            "image/jpeg",
            "image/png",
            "image/webp",
        ]

        if image.content_type not in allowed_types:
            raise serializers.ValidationError(
                "Only JPG, PNG and WEBP images are allowed."
            )

        if image.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Image size cannot exceed 5 MB."
            )

        return image


class DepartmentCreateSerializer(
    DepartmentImageValidationMixin,
    serializers.Serializer
):

    name = serializers.CharField(max_length=100)

    description = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )

    image = serializers.ImageField(
        required=False,
        allow_null=True
    )

    icon = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True
    )

    services = serializers.ListField(
        child=serializers.CharField(max_length=150),
        required=False,
        default=list,
        allow_empty=True
    )

    status = serializers.ChoiceField(
        choices=["active", "inactive"],
        required=False,
        default="active"
    )

    available = serializers.BooleanField(required=False)

    def validate_name(self, value):
        return value.strip()

    def validate(self, attrs):
        if "available" in attrs and "status" not in attrs:
            attrs["status"] = (
                "active" if attrs["available"] else "inactive"
            )

        return attrs


class DepartmentUpdateSerializer(
    DepartmentImageValidationMixin,
    serializers.Serializer
):

    name = serializers.CharField(
        max_length=100,
        required=False
    )

    description = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )

    image = serializers.ImageField(
        required=False,
        allow_null=True
    )

    icon = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True
    )

    services = serializers.ListField(
        child=serializers.CharField(max_length=150),
        required=False,
        allow_empty=True
    )

    status = serializers.ChoiceField(
        choices=["active", "inactive"],
        required=False
    )

    available = serializers.BooleanField(required=False)

    def validate_name(self, value):
        return value.strip()

    def validate(self, attrs):
        if "available" in attrs and "status" not in attrs:
            attrs["status"] = (
                "active" if attrs["available"] else "inactive"
            )

        return attrs




# ADMIN USER SERIALIZERS
class AdminUserUpdateSerializer(serializers.Serializer):

    first_name = serializers.CharField(
        max_length=50,
        required=False
    )

    last_name = serializers.CharField(
        max_length=50,
        required=False
    )

    email = serializers.EmailField(
        required=False
    )

    phone = serializers.CharField(
        max_length=20,
        required=False,
        allow_blank=True
    )

    role = serializers.ChoiceField(
        choices=[
            "patient",
            "doctor",
            "admin"
        ],
        required=False
    )

    is_active = serializers.BooleanField(
        required=False
    )

    def validate_first_name(self, value):

        return value.strip()

    def validate_last_name(self, value):

        return value.strip()

    def validate_email(self, value):

        return value.strip().lower()

    def validate_phone(self, value):

        return value.strip()




# DASHBOARD SERIALIZER
class DashboardStatsSerializer(serializers.Serializer):

    users = serializers.DictField()

    patients = serializers.DictField()

    doctors = serializers.DictField()

    admins = serializers.DictField()

    departments = serializers.DictField()

    appointments = serializers.DictField()





# RECENT APPOINTMENTS SERIALIZER
class RecentAppointmentSerializer(
    serializers.Serializer
):

    id = serializers.CharField()

    patient_id = serializers.CharField(
        required=False,
        allow_blank=True
    )

    patient_name = serializers.CharField(
        required=False,
        allow_blank=True
    )

    patient_email = serializers.EmailField(
        required=False,
        allow_blank=True
    )

    doctor_id = serializers.CharField(
        required=False,
        allow_blank=True
    )

    doctor_name = serializers.CharField(
        required=False,
        allow_blank=True
    )

    doctor_email = serializers.EmailField(
        required=False,
        allow_blank=True
    )

    department = serializers.CharField(
        required=False,
        allow_blank=True
    )

    specialization = serializers.CharField(
        required=False,
        allow_blank=True
    )

    appointment_date = serializers.CharField(
        required=False,
        allow_blank=True
    )

    appointment_time = serializers.CharField(
        required=False,
        allow_blank=True
    )

    reason = serializers.CharField(
        required=False,
        allow_blank=True
    )

    notes = serializers.CharField(
        required=False,
        allow_blank=True
    )

    status = serializers.CharField(
        required=False,
        allow_blank=True
    )

    created_at = serializers.CharField(
        required=False,
        allow_blank=True
    )



# Report Serializer 
class ReportSerializer(serializers.Serializer):

    period = serializers.ChoiceField(
        choices=[
            "Today",
            "This Week",
            "This Month",
            "Last Month",
            "This Year"
        ],
        default="This Month"
    )




from rest_framework import serializers


class ServiceCreateSerializer(serializers.Serializer):

    title = serializers.CharField(max_length=150)

    category = serializers.CharField(max_length=100)

    image = serializers.ImageField(
        required=False,
        allow_null=True
    )

    description = serializers.CharField()

    longDescription = serializers.CharField(
        required=False,
        allow_blank=True
    )

    doctors = serializers.IntegerField(
        required=False,
        min_value=0,
        default=0
    )

    patients = serializers.CharField(
        required=False,
        allow_blank=True,
        default="0"
    )

    features = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list
    )

    status = serializers.ChoiceField(
        choices=["active", "inactive"],
        required=False,
        default="active"
    )

    available = serializers.BooleanField(required=False)

    featured = serializers.BooleanField(
        required=False,
        default=False
    )

    def validate_title(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Service title is required."
            )

        return value

    def validate_category(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Category is required."
            )

        return value

    def validate(self, attrs):

        if "available" in attrs:
            attrs["status"] = (
                "active" if attrs.pop("available") else "inactive"
            )

        return attrs


class ServiceUpdateSerializer(serializers.Serializer):

    title = serializers.CharField(
        max_length=150,
        required=False
    )

    category = serializers.CharField(
        max_length=100,
        required=False
    )

    image = serializers.ImageField(
        required=False,
        allow_null=True
    )

    description = serializers.CharField(required=False)

    longDescription = serializers.CharField(
        required=False,
        allow_blank=True
    )

    doctors = serializers.IntegerField(
        required=False,
        min_value=0
    )

    patients = serializers.CharField(
        required=False,
        allow_blank=True
    )

    features = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )

    status = serializers.ChoiceField(
        choices=["active", "inactive"],
        required=False
    )

    available = serializers.BooleanField(required=False)

    featured = serializers.BooleanField(required=False)

    def validate_title(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Service title cannot be empty."
            )

        return value

    def validate_category(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Category cannot be empty."
            )

        return value

    def validate(self, attrs):

        if "available" in attrs:
            attrs["status"] = (
                "active" if attrs.pop("available") else "inactive"
            )

        return attrs