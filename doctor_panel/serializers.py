from bson import ObjectId
from bson.errors import InvalidId
from rest_framework import serializers
from datetime import datetime, time


class FlexibleTimeField(serializers.CharField):
    def to_internal_value(self, value):
        if isinstance(value, time):
            return value
        raw = str(value).strip()
        for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M:%S %p"):
            try:
                return datetime.strptime(raw.upper(), fmt).time()
            except ValueError:
                continue
        raise serializers.ValidationError("Use HH:MM or HH:MM AM/PM time format.")


APPOINTMENT_STATUSES = ("pending", "confirmed", "completed", "cancelled")
RECORD_TYPES = ("consultation", "lab_report", "prescription")


class DoctorDashboardSerializer(serializers.Serializer):
    today_appointments = serializers.ListField()
    today_schedule = serializers.ListField()
    total_patients = serializers.IntegerField()
    pending_requests = serializers.IntegerField()
    completed_today = serializers.IntegerField()
    recent_patients = serializers.ListField()


class AppointmentStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=APPOINTMENT_STATUSES)
    notes = serializers.CharField(required=False, allow_blank=True)


class DoctorProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=False, max_length=100)
    last_name = serializers.CharField(required=False, max_length=100)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30)
    specialization = serializers.CharField(required=False, allow_blank=True, max_length=150)
    department = serializers.CharField(required=False, allow_blank=True, max_length=150)
    qualification = serializers.CharField(required=False, allow_blank=True, max_length=150)
    profile_image = serializers.CharField(required=False, allow_blank=True)
    about = serializers.CharField(required=False, allow_blank=True)
    languages = serializers.ListField(
        child=serializers.CharField(), required=False
    )
    consultation_fee = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, min_value=0
    )


class WeeklyDaySerializer(serializers.Serializer):
    day = serializers.ChoiceField(choices=[
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday"
    ])
    enabled = serializers.BooleanField()
    start_time = FlexibleTimeField(required=False, allow_null=True, allow_blank=True)
    end_time = FlexibleTimeField(required=False, allow_null=True, allow_blank=True)


class DoctorScheduleUpdateSerializer(serializers.Serializer):
    weekly_availability = WeeklyDaySerializer(many=True, required=False)
    slot_duration = serializers.IntegerField(required=False, min_value=5, max_value=240)
    consultation_type = serializers.ChoiceField(
        choices=["Online", "In-person", "Online & In-person"], required=False
    )
    break_start = FlexibleTimeField(required=False, allow_null=True, allow_blank=True)
    break_end = FlexibleTimeField(required=False, allow_null=True, allow_blank=True)
    max_patients_per_day = serializers.IntegerField(required=False, min_value=1, max_value=500)

    def validate_weekly_availability(self, value):
        days = [item["day"] for item in value]
        if len(days) != len(set(days)):
            raise serializers.ValidationError("Each weekday can only appear once.")
        for item in value:
            if item["enabled"]:
                start, end = item.get("start_time"), item.get("end_time")
                if not start or not end or start >= end:
                    raise serializers.ValidationError(
                        f"Valid start_time and end_time are required for {item['day']}."
                    )
        return value


class AvailabilityExceptionSerializer(serializers.Serializer):
    date = serializers.DateField()
    type = serializers.ChoiceField(choices=["unavailable", "available", "late"])
    start_time = FlexibleTimeField(required=False, allow_null=True, allow_blank=True)
    end_time = FlexibleTimeField(required=False, allow_null=True, allow_blank=True)
    delay_minutes = serializers.IntegerField(required=False, min_value=1, max_value=1440)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)

    def validate(self, attrs):
        if attrs["type"] == "late" and not attrs.get("delay_minutes"):
            raise serializers.ValidationError({"delay_minutes": "Required for late arrival."})
        if attrs["type"] == "available":
            start, end = attrs.get("start_time"), attrs.get("end_time")
            if not start or not end or start >= end:
                raise serializers.ValidationError("Valid start_time and end_time are required.")
        return attrs


class MedicalRecordCreateSerializer(serializers.Serializer):
    patient_id = serializers.CharField()
    type = serializers.ChoiceField(choices=RECORD_TYPES)
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)
    department = serializers.CharField(required=False, allow_blank=True)
    specialization = serializers.CharField(required=False, allow_blank=True)
    date = serializers.DateField()
    status = serializers.ChoiceField(
        choices=["available", "pending", "archived"], default="available"
    )
    notes = serializers.CharField(required=False, allow_blank=True)
    file_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    file_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)

    def validate_patient_id(self, value):
        try:
            ObjectId(value)
        except (InvalidId, TypeError):
            raise serializers.ValidationError("Invalid patient ID.")
        return value


class MedicalRecordUpdateSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=RECORD_TYPES, required=False)
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    department = serializers.CharField(required=False, allow_blank=True)
    specialization = serializers.CharField(required=False, allow_blank=True)
    date = serializers.DateField(required=False)
    status = serializers.ChoiceField(
        choices=["available", "pending", "archived"], required=False
    )
    notes = serializers.CharField(required=False, allow_blank=True)
    file_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    file_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)


class MedicalRecordFilterSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=RECORD_TYPES, required=False)
    patient_id = serializers.CharField(required=False)


class WhatsAppConfirmSerializer(serializers.Serializer):
    action_id = serializers.CharField()
    decision = serializers.ChoiceField(choices=["confirm", "reject"])
