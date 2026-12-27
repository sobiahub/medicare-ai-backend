import hashlib
import hmac
import json
import os
import re
import urllib.request
from datetime import datetime, date, time

from django.conf import settings
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import MongoJWTAuthentication
from .permissions import IsDoctorUser
from .serializers import (
    AppointmentStatusSerializer, DoctorProfileUpdateSerializer,
    DoctorScheduleUpdateSerializer, AvailabilityExceptionSerializer,
    MedicalRecordCreateSerializer, MedicalRecordUpdateSerializer,
    MedicalRecordFilterSerializer, WhatsAppConfirmSerializer,
)
from . import repositories as repo


def doctor_id(request):
    return request.user.id


def api_error(message, code=status.HTTP_400_BAD_REQUEST, errors=None):
    body = {"success": False, "message": message}
    if errors is not None:
        body["errors"] = errors
    return Response(body, status=code)


def doctor_name(user):
    return f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()


def _display_time(value):
    if not value:
        return ""
    raw = str(value)
    for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p"):
        try:
            return datetime.strptime(raw.upper(), fmt).strftime("%I:%M %p")
        except ValueError:
            pass
    return raw


def _store_time(value):
    return value.strftime("%H:%M") if hasattr(value, "strftime") else str(value or "")


def serializable_schedule(doc):
    if not doc:
        return {}
    result = {k: v for k, v in doc.items() if k not in ("_id", "doctor_id")}
    result["weekly_availability"] = [
        {
            "day": d.get("day"),
            "enabled": bool(d.get("enabled")),
            "start_time": _display_time(d.get("start_time")),
            "end_time": _display_time(d.get("end_time")),
        }
        for d in doc.get("weekly_availability", [])
    ]
    result["break_start"] = _display_time(doc.get("break_start"))
    result["break_end"] = _display_time(doc.get("break_end"))
    result["updated_at"] = repo.iso(doc.get("updated_at"))
    result["available_days"] = sum(1 for d in result["weekly_availability"] if d["enabled"])
    return result


def serialize_exception(doc):
    return {
        "id": str(doc.get("_id")),
        "date": str(doc.get("date", "")),
        "type": doc.get("type", ""),
        "start_time": str(doc.get("start_time") or ""),
        "end_time": str(doc.get("end_time") or ""),
        "delay_minutes": doc.get("delay_minutes"),
        "reason": doc.get("reason", ""),
        "source": doc.get("source", "dashboard"),
        "created_at": repo.iso(doc.get("created_at")),
    }


def notify_doctor_change(doctor, message, appointment_docs=None):
    """Create in-app notifications and send WhatsApp only when Cloud API is configured."""
    doctor_label = doctor_name(doctor) or "Your doctor"
    for admin in repo.users.find({"role": "admin"}, {"_id": 1}):
        repo.add_notification(admin["_id"], "Doctor availability update", message,
                              "schedule", {"doctor_id": str(doctor["_id"])})
    for appointment in appointment_docs or []:
        patient_id = appointment.get("patient_id")
        if patient_id:
            repo.add_notification(
                patient_id, "Appointment update", message, "appointment",
                {"appointment_id": str(appointment.get("_id")), "doctor_id": str(doctor["_id"])}
            )
        phone = appointment.get("patient_phone")
        if not phone and patient_id:
            patient = repo.get_patient_for_doctor(doctor["_id"], patient_id)
            phone = patient.get("phone") if patient else None
        if phone:
            send_whatsapp_message(phone, message)


def send_whatsapp_message(to, message):
    token = getattr(settings, "WHATSAPP_ACCESS_TOKEN", os.getenv("WHATSAPP_ACCESS_TOKEN"))
    phone_id = getattr(settings, "WHATSAPP_PHONE_NUMBER_ID", os.getenv("WHATSAPP_PHONE_NUMBER_ID"))
    version = getattr(settings, "WHATSAPP_GRAPH_VERSION", os.getenv("WHATSAPP_GRAPH_VERSION", "v21.0"))
    if not token or not phone_id:
        return False
    payload = json.dumps({
        "messaging_product": "whatsapp",
        "to": repo.normalize_phone(to),
        "type": "text",
        "text": {"body": message}
    }).encode()
    request = urllib.request.Request(
        f"https://graph.facebook.com/{version}/{phone_id}/messages",
        data=payload,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            return 200 <= response.status < 300
    except Exception:
        return False


class DoctorDashboardView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request):
        return Response({
            "success": True,
            "message": "Doctor dashboard retrieved successfully.",
            "dashboard": repo.get_dashboard(doctor_id(request))
        })


class DoctorAppointmentsView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request):
        status_filter = request.query_params.get("status")
        if status_filter and status_filter not in ("pending", "confirmed", "completed", "cancelled"):
            return api_error("Invalid appointment status.")
        appointment_date = request.query_params.get("date")
        if appointment_date:
            try:
                date.fromisoformat(appointment_date)
            except ValueError:
                return api_error("date must use YYYY-MM-DD format.")
        data = repo.list_appointments(
            doctor_id(request), request.query_params.get("search"),
            status_filter, appointment_date
        )
        return Response({"success": True, **data})


class DoctorAppointmentDetailView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request, appointment_id):
        appointment = repo.get_appointment(doctor_id(request), appointment_id)
        if not appointment:
            return api_error("Appointment not found.", status.HTTP_404_NOT_FOUND)
        return Response({"success": True, "data": appointment})

    def patch(self, request, appointment_id):
        serializer = AppointmentStatusSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error("Invalid appointment update.", errors=serializer.errors)
        appointment = repo.get_appointment(doctor_id(request), appointment_id)
        if not appointment:
            return api_error("Appointment not found.", status.HTTP_404_NOT_FOUND)
        current_status = appointment["status"]
        next_status = serializer.validated_data["status"]
        allowed_transitions = {
            "pending": {"confirmed", "cancelled"},
            "confirmed": {"completed", "cancelled"},
            "completed": set(),
            "cancelled": set(),
        }
        if next_status != current_status and next_status not in allowed_transitions.get(current_status, set()):
            return api_error(f"Appointment cannot move from {current_status} to {next_status}.")
        updated = repo.update_appointment(doctor_id(request), appointment_id, serializer.validated_data)
        patient_message = (
            f"Your appointment with Dr. {doctor_name(request.user)} on "
            f"{updated['appointment_date']} at {updated['appointment_time']} is now "
            f"{updated['status']}."
        )
        patient = repo.get_patient_for_doctor(doctor_id(request), updated["patient_id"])
        if patient:
            repo.add_notification(patient["_id"], "Appointment status updated", patient_message,
                                  "appointment", {"appointment_id": updated["id"]})
            if patient.get("phone"):
                send_whatsapp_message(patient["phone"], patient_message)
        return Response({"success": True, "message": "Appointment updated successfully.", "data": updated})


class DoctorScheduleView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request):
        schedule = repo.get_schedule(doctor_id(request))
        return Response({"success": True, "schedule": serializable_schedule(schedule)})

    def patch(self, request):
        serializer = DoctorScheduleUpdateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return api_error("Invalid schedule data.", errors=serializer.errors)
        data = dict(serializer.validated_data)
        if "weekly_availability" in data:
            data["weekly_availability"] = [
                {**day,
                 "start_time": day.get("start_time").strftime("%H:%M") if day.get("start_time") else "",
                 "end_time": day.get("end_time").strftime("%H:%M") if day.get("end_time") else ""}
                for day in data["weekly_availability"]
            ]
        for key in ("break_start", "break_end"):
            if key in data and data[key]:
                data[key] = _store_time(data[key])
        updated = repo.update_schedule(doctor_id(request), data)
        return Response({"success": True, "message": "Schedule updated.", "schedule": serializable_schedule(updated)})


class DoctorAvailabilityView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request):
        start = request.query_params.get("start_date")
        end = request.query_params.get("end_date")
        for value in (start, end):
            if value:
                try: date.fromisoformat(value)
                except ValueError: return api_error("Dates must use YYYY-MM-DD format.")
        docs = repo.list_exceptions(doctor_id(request), start, end)
        return Response({"success": True, "count": len(docs),
                         "availability": [serialize_exception(d) for d in docs]})

    def post(self, request):
        serializer = AvailabilityExceptionSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error("Invalid availability data.", errors=serializer.errors)
        data = dict(serializer.validated_data)
        data["date"] = data["date"].isoformat()
        for key in ("start_time", "end_time"):
            if data.get(key):
                data[key] = _store_time(data[key])
        saved = repo.save_exception(doctor_id(request), data)
        notify_doctor_change(request.user,
            f"Dr. {doctor_name(request.user)} updated availability for {saved['date']}: {saved['type']}."
        )
        return Response({"success": True, "message": "Availability updated.",
                         "availability": serialize_exception(saved)}, status=status.HTTP_201_CREATED)


class DoctorAvailabilityDetailView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def delete(self, request, exception_id):
        from .repositories import availability_exceptions
        object_id = repo.oid(exception_id)
        if not object_id:
            return api_error("Invalid availability ID.")
        result = availability_exceptions.delete_one({
            "_id": object_id, "doctor_id": str(doctor_id(request))
        })
        if not result.deleted_count:
            return api_error("Availability entry not found.", status.HTTP_404_NOT_FOUND)
        return Response({"success": True, "message": "Availability entry removed."})


class DoctorProfileView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request):
        user = repo.doctor_user(doctor_id(request))
        if not user:
            return api_error("Doctor profile not found.", status.HTTP_404_NOT_FOUND)
        data = {k: user.get(k) for k in (
            "first_name", "last_name", "email", "phone", "specialization",
            "department", "qualification", "experience", "profile_image",
            "about", "languages", "consultation_fee", "status", "is_active",
            "is_verified", "created_at", "updated_at"
        )}
        data["id"] = str(user["_id"])
        data["name"] = doctor_name(user)
        data["created_at"] = repo.iso(data.get("created_at"))
        data["updated_at"] = repo.iso(data.get("updated_at"))
        return Response({"success": True, "profile": data})

    def patch(self, request):
        serializer = DoctorProfileUpdateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return api_error("Invalid profile data.", errors=serializer.errors)
        allowed = serializer.validated_data
        if not allowed:
            return api_error("No profile fields supplied.")
        from .repositories import users
        users.update_one(
            {"_id": repo.oid(doctor_id(request)), "role": "doctor"},
            {"$set": {**allowed, "updated_at": datetime.utcnow()}}
        )
        return self.get(request)


class DoctorPatientsView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request):
        patients = repo.get_patients(doctor_id(request), request.query_params.get("search"))
        data = [repo.serialize_patient(p) for p in patients]
        return Response({"success": True, "total": len(data), "patients": data})


class DoctorPatientDetailView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request, patient_id):
        patient = repo.get_patient_for_doctor(doctor_id(request), patient_id)
        if not patient:
            return api_error("Patient not found or not associated with this doctor.", status.HTTP_404_NOT_FOUND)
        return Response({"success": True, "patient": repo.serialize_patient(patient),
                         "appointments": repo.patient_appointments(doctor_id(request), patient_id),
                         "medical_records": repo.list_records(doctor_id(request), patient_id=patient_id)})


class DoctorPatientAppointmentsView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request, patient_id):
        if not repo.get_patient_for_doctor(doctor_id(request), patient_id):
            return api_error("Patient not found or not associated with this doctor.", status.HTTP_404_NOT_FOUND)
        data = repo.patient_appointments(doctor_id(request), patient_id)
        return Response({"success": True, "total": len(data), "appointments": data})


class DoctorMedicalRecordsView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request):
        serializer = MedicalRecordFilterSerializer(data=request.query_params)
        if not serializer.is_valid():
            return api_error("Invalid medical record filters.", errors=serializer.errors)
        patient_id = serializer.validated_data.get("patient_id")
        if patient_id and not repo.get_patient_for_doctor(doctor_id(request), patient_id):
            return api_error("Patient not found or not associated with this doctor.", status.HTTP_404_NOT_FOUND)
        records = repo.list_records(doctor_id(request),
            serializer.validated_data.get("type"), patient_id)
        return Response({"success": True, "total": len(records), "records": records})

    def post(self, request):
        serializer = MedicalRecordCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error("Invalid medical record data.", errors=serializer.errors)
        try:
            record = repo.create_record(doctor_id(request), request.user, serializer.validated_data)
        except ValueError as exc:
            return api_error(str(exc), status.HTTP_400_BAD_REQUEST)
        patient = repo.get_patient_for_doctor(doctor_id(request), record["patient_id"])
        if patient:
            repo.add_notification(patient["_id"], "New medical record available",
                f"Dr. {doctor_name(request.user)} added a new medical record to your account.",
                "medical_record", {"record_id": record["id"]})
        return Response({"success": True, "message": "Medical record created.", "data": record},
                        status=status.HTTP_201_CREATED)


class DoctorMedicalRecordDetailView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request, record_id):
        record = repo.get_record(doctor_id(request), record_id)
        if not record:
            return api_error("Medical record not found.", status.HTTP_404_NOT_FOUND)
        return Response({"success": True, "data": record})

    def patch(self, request, record_id):
        serializer = MedicalRecordUpdateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return api_error("Invalid medical record data.", errors=serializer.errors)
        record = repo.update_record(doctor_id(request), record_id, serializer.validated_data)
        if not record:
            return api_error("Medical record not found.", status.HTTP_404_NOT_FOUND)
        return Response({"success": True, "message": "Medical record updated.", "data": record})

    def delete(self, request, record_id):
        if not repo.delete_record(doctor_id(request), record_id):
            return api_error("Medical record not found.", status.HTTP_404_NOT_FOUND)
        return Response({"success": True, "message": "Medical record deleted."})


class PublicDoctorListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        doctors = repo.get_public_doctors()
        result = []
        for doc in doctors:
            result.append({
                "id": str(doc["_id"]),
                "first_name": doc.get("first_name", ""),
                "last_name": doc.get("last_name", ""),
                "name": doctor_name(doc),
                "department": doc.get("department", ""),
                "specialty": doc.get("specialization", ""),
                "qualification": doc.get("qualification", ""),
                "experience": doc.get("experience", 0),
                "profile_image": doc.get("profile_image", ""),
            })
        return Response({"success": True, "count": len(result), "doctors": result})


def verify_whatsapp_signature(request):
    app_secret = getattr(settings, "WHATSAPP_APP_SECRET", os.getenv("WHATSAPP_APP_SECRET"))
    if not app_secret:
        # Local development can omit signature verification; production must configure it.
        return not getattr(settings, "DEBUG", False)
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not signature.startswith("sha256="):
        return False
    digest = hmac.new(app_secret.encode(), request.body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature.split("=", 1)[1], digest)


def parse_whatsapp_command(message):
    text = message.strip()
    lower = text.lower()
    match = re.search(r"(?:unavailable|absence|leave|emergency leave)\s+(\d{4}-\d{2}-\d{2})(?:\s+(.*))?$", lower)
    if match:
        return "unavailable", {"date": match.group(1), "type": "unavailable",
                               "reason": (match.group(2) or "Doctor reported absence.")[:500]}
    match = re.search(r"(?:available)\s+(\d{4}-\d{2}-\d{2})\s+(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", lower)
    if match:
        return "available", {"date": match.group(1), "type": "available",
                             "start_time": match.group(2), "end_time": match.group(3)}
    match = re.search(r"(?:running late|late)\s+(\d{1,4})\s*(?:minutes|min)", lower)
    if match:
        return "late", {"date": date.today().isoformat(), "type": "late",
                        "delay_minutes": int(match.group(1)), "reason": "Doctor reported late arrival."}
    match = re.search(r"(?:cancel appointment|cannot attend appointment)\s+([a-f0-9]{24})", lower)
    if match:
        return "appointment_status", {"appointment_id": match.group(1), "status": "cancelled"}
    return None, None


class DoctorWhatsAppWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        verify_token = getattr(settings, "WHATSAPP_VERIFY_TOKEN", os.getenv("WHATSAPP_VERIFY_TOKEN", ""))
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")
        if mode == "subscribe" and verify_token and hmac.compare_digest(token or "", verify_token):
            return HttpResponse(challenge or "", content_type="text/plain")
        return HttpResponse("Webhook verification failed", status=403)

    def post(self, request):
        if not verify_whatsapp_signature(request):
            return HttpResponse("Invalid signature", status=403)
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return HttpResponse("Invalid JSON", status=400)

        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for msg in value.get("messages", []):
                    sender = msg.get("from", "")
                    message_text = msg.get("text", {}).get("body", "").strip()
                    if not sender or not message_text:
                        continue
                    doctor = repo.find_doctor_by_whatsapp(sender)
                    if not doctor:
                        send_whatsapp_message(sender, "Your WhatsApp number is not linked to an active doctor account.")
                        continue
                    repo.save_whatsapp_message(doctor["_id"], sender, message_text)
                    confirm_match = re.match(r"^(confirm|reject)\s+([a-f0-9]{24})$", message_text, re.I)
                    if confirm_match:
                        self.resolve_action(doctor, sender, confirm_match.group(2), confirm_match.group(1).lower())
                        continue
                    action_type, action_payload = parse_whatsapp_command(message_text)
                    if not action_type:
                        send_whatsapp_message(sender,
                            "Command not understood. Use: unavailable YYYY-MM-DD [reason], "
                            "available YYYY-MM-DD HH:MM-HH:MM, running late 30 minutes, "
                            "or cancel appointment APPOINTMENT_ID. Changes require confirmation.")
                        continue
                    if action_type == "appointment_status":
                        appt = repo.get_appointment(doctor["_id"], action_payload["appointment_id"])
                        if not appt:
                            send_whatsapp_message(sender, "That appointment was not found in your account.")
                            continue
                    action = repo.create_whatsapp_action(
                        doctor["_id"], sender, action_type, action_payload, message_text
                    )
                    send_whatsapp_message(sender,
                        f"Please confirm this action: {action_type} {action_payload}. "
                        f"Reply CONFIRM {action['_id']} to apply, or REJECT {action['_id']} to discard.")
        return HttpResponse("EVENT_RECEIVED", status=200)

    def resolve_action(self, doctor, sender, action_id, decision):
        action = repo.get_whatsapp_action(doctor["_id"], action_id)
        if not action:
            send_whatsapp_message(sender, "This action is invalid, expired, or already processed.")
            return
        if decision == "reject":
            repo.finish_whatsapp_action(action_id, "rejected")
            send_whatsapp_message(sender, "Action rejected. No changes were made.")
            return
        kind, data = action["action_type"], action["payload"]
        if kind in ("unavailable", "available", "late"):
            try:
                date.fromisoformat(data["date"])
            except ValueError:
                send_whatsapp_message(sender, "Invalid date. Use YYYY-MM-DD.")
                return
            repo.save_exception(doctor["_id"], data, source="whatsapp")
            # Notify admin and all appointments on the affected date; appointments are not auto-cancelled.
            affected = list(repo.appointments.find({
                "doctor_id": str(doctor["_id"]), "appointment_date": data["date"]
            }))
            note = f"Dr. {doctor_name(doctor)} reported {kind} for {data['date']}. The clinic should review affected appointments."
            notify_doctor_change(doctor, note, affected)
        elif kind == "appointment_status":
            updated = repo.update_appointment(doctor["_id"], data["appointment_id"], {"status": "cancelled"})
            if not updated:
                send_whatsapp_message(sender, "Appointment could not be found. No change was made.")
                return
            patient = repo.get_patient_for_doctor(doctor["_id"], updated["patient_id"])
            if patient:
                msg = f"Your appointment with Dr. {doctor_name(doctor)} on {updated['appointment_date']} at {updated['appointment_time']} was cancelled. Please contact the clinic to reschedule."
                repo.add_notification(patient["_id"], "Appointment cancelled", msg, "appointment",
                                      {"appointment_id": updated["id"]})
                if patient.get("phone"):
                    send_whatsapp_message(patient["phone"], msg)
        repo.finish_whatsapp_action(action_id, "confirmed")
        send_whatsapp_message(sender, "Confirmed. Your update has been applied and relevant users have been notified.")


class DoctorWhatsAppActionsView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def get(self, request):
        actions = repo.pending_whatsapp_actions(doctor_id(request))
        result = [{
            "id": str(item["_id"]),
            "action_type": item.get("action_type"),
            "payload": item.get("payload", {}),
            "message": item.get("message", ""),
            "created_at": repo.iso(item.get("created_at")),
            "expires_at": repo.iso(item.get("expires_at")),
        } for item in actions]
        return Response({"success": True, "total": len(result), "actions": result})


class DoctorWhatsAppConfirmView(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsDoctorUser]

    def post(self, request):
        serializer = WhatsAppConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return api_error("Invalid confirmation.", errors=serializer.errors)
        action_id = serializer.validated_data["action_id"]
        decision = serializer.validated_data["decision"]
        action = repo.get_whatsapp_action(doctor_id(request), action_id)
        if not action:
            return api_error("Pending action not found.", status.HTTP_404_NOT_FOUND)
        webhook = DoctorWhatsAppWebhookView()
        webhook.resolve_action(request.user, action.get("sender", ""), action_id, decision)
        return Response({"success": True, "message": f"Action {decision} processed."})
