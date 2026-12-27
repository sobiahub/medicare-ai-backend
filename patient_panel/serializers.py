from bson import ObjectId
from bson.errors import InvalidId
from rest_framework import serializers

class AppointmentBookingSerializer(serializers.Serializer):
    doctor_id = serializers.CharField()
    appointment_date = serializers.DateField()
    appointment_time = serializers.TimeField()
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)
    def validate_doctor_id(self, value):
        try: ObjectId(value)
        except (InvalidId, TypeError): raise serializers.ValidationError("Invalid doctor ID.")
        return value
    def validate_reason(self, value): return value.strip()

class DoctorAvailabilityQuerySerializer(serializers.Serializer):
    date = serializers.DateField()

class PatientProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=50, required=False)
    last_name = serializers.CharField(max_length=50, required=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    gender = serializers.ChoiceField(choices=["male", "female", "other"], required=False)
    date_of_birth = serializers.CharField(max_length=30, required=False, allow_blank=True)
    address = serializers.CharField(max_length=300, required=False, allow_blank=True)
    def validate_first_name(self, value): return value.strip()
    def validate_last_name(self, value): return value.strip()
    def validate_phone(self, value): return value.strip()
    def validate_date_of_birth(self, value): return value.strip()
    def validate_address(self, value): return value.strip()

class PatientSupportSerializer(serializers.Serializer):
    subject = serializers.CharField(max_length=120)
    category = serializers.ChoiceField(choices=["appointment", "account", "medical_records", "technical", "general"])
    message = serializers.CharField(max_length=3000)
    def validate_subject(self, value):
        value=value.strip()
        if len(value)<3: raise serializers.ValidationError("Subject must contain at least 3 characters.")
        return value
    def validate_message(self, value):
        value=value.strip()
        if len(value)<10: raise serializers.ValidationError("Message must contain at least 10 characters.")
        return value

class PatientChatSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=2000)
    conversation_id = serializers.CharField(required=False, allow_blank=True)
    def validate_message(self, value):
        value=value.strip()
        if not value: raise serializers.ValidationError("Please enter a message.")
        return value
