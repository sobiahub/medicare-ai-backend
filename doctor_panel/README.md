# MediCare-AI — Updated Doctor Panel API

This package replaces the existing `doctor_panel` Python app files. It continues to use the project's existing MongoDB database and `MongoJWTAuthentication`.

## Install

1. Back up the current `doctor_panel` folder.
2. Replace it with the `doctor_panel/` folder in this archive.
3. Keep the existing project-level `include("doctor_panel.urls")` route. The app prefix should remain `/api/doctor/`.
4. Ensure `doctor_panel` remains in `INSTALLED_APPS`.
5. Run Django's development server and test with a doctor JWT.

No Django ORM migration is required; this app uses MongoDB collections.

## API routes

All routes below are relative to `/api/doctor/`. Except the public doctors list and WhatsApp webhook, endpoints require a valid doctor JWT.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `dashboard/` | Dashboard stats, today's appointments, recent patients |
| GET | `appointments/` | Assigned appointments; supports `search`, `status`, `date=YYYY-MM-DD` |
| GET | `appointments/{appointment_id}/` | Appointment details |
| PATCH | `appointments/{appointment_id}/` | Update status (`pending`, `confirmed`, `completed`, `cancelled`) and optional notes |
| GET | `schedule/` | Weekly schedule and slot settings |
| PATCH | `schedule/` | Update weekly schedule, slot duration, break and daily limit |
| GET | `availability/` | List date-specific exceptions; optional `start_date`, `end_date` |
| POST | `availability/` | Add/update date exception (`unavailable`, `available`, `late`) |
| DELETE | `availability/{exception_id}/` | Remove an exception |
| GET | `profile/` | Doctor profile |
| PATCH | `profile/` | Update profile fields present in the Admin doctor document |
| GET | `patients/` | Assigned patients; optional `search` |
| GET | `patients/{patient_id}/` | Patient profile, appointment history and doctor's records |
| GET | `patients/{patient_id}/appointments/` | Patient's appointments with this doctor |
| GET | `medical-records/` | List records; optional `type`, `patient_id` |
| POST | `medical-records/` | Create a record for an assigned patient |
| GET | `medical-records/{record_id}/` | Record details |
| PATCH | `medical-records/{record_id}/` | Update a record created by this doctor |
| DELETE | `medical-records/{record_id}/` | Delete a record created by this doctor |
| GET | `whatsapp/actions/` | List pending WhatsApp actions |
| POST | `whatsapp/confirm/` | Confirm/reject a pending action from the authenticated doctor panel |
| GET/POST | `whatsapp/webhook/` | Meta WhatsApp Cloud API webhook |
| GET | `doctors/` | Public active/verified doctor list |

## Database collections

Existing collections reused:
- `users`
- `appointments`
- `medical_records`
- `notifications`
- `doctor_schedules`

Additional collections created only for the new functionality:
- `doctor_availability_exceptions`
- `doctor_whatsapp_actions`
- `doctor_whatsapp_messages`

Appointment `doctor_id` and `patient_id` remain strings, matching the Admin appointment documents. Patient lookup converts patient IDs to MongoDB `ObjectId` when querying `users._id`.

## WhatsApp Cloud API configuration

Add these settings to Django settings (prefer environment variables in deployment):

```python
import os

WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "")
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_GRAPH_VERSION = os.getenv("WHATSAPP_GRAPH_VERSION", "v21.0")
```

Configure Meta's webhook URL as:

`https://YOUR_API_DOMAIN/api/doctor/whatsapp/webhook/`

Subscribe to the `messages` webhook field. The `WHATSAPP_VERIFY_TOKEN` is used for Meta's GET challenge; `WHATSAPP_APP_SECRET` validates `X-Hub-Signature-256` on POST. Production must configure the app secret. Cloud API access token and phone-number ID are required for outbound WhatsApp messages.

The registered doctor's `users.phone` should include the country code where possible. Pakistan local numbers beginning with `03` are normalized to `92` for inbound matching and outbound WhatsApp delivery; set `WHATSAPP_DEFAULT_COUNTRY_CODE` if your deployment uses another default.

### Supported inbound commands

- `unavailable 2026-12-28 emergency`
- `emergency leave 2026-12-28`
- `available 2026-12-28 09:00-13:00`
- `running late 30 minutes`
- `cancel appointment MONGODB_APPOINTMENT_ID`

The bot creates a pending action first. The doctor must reply `CONFIRM ACTION_ID` or `REJECT ACTION_ID`; no schedule or appointment change is applied before confirmation. A doctor can also review/confirm actions through `GET whatsapp/actions/` and `POST whatsapp/confirm/`.

Absence/late updates notify admins and patients with appointments on the affected date. Existing appointments are not silently cancelled or rescheduled. An appointment cancellation command is individually confirmed before changing that appointment. Patient messages contain appointment logistics only, not medical-record content.

## Important integration notes

1. **Admin booking validation:** the Doctor API saves the schedule and date exceptions. To stop the Admin booking endpoint from accepting unavailable slots, call `doctor_is_available(doctor_id, appointment_date, appointment_time)` from `doctor_panel.repositories` inside the Admin appointment-create service before inserting the appointment. It returns `(is_available, reason)`. The Admin backend was not included in the uploaded ZIP, so its booking service was not modified here.
2. **Notifications schema:** this app writes notification documents with `user_id`, `title`, `message`, `type`, `is_read`, `metadata`, and `created_at`. Confirm these keys against the existing Admin/Patient notification reader; adjust `add_notification()` if that reader uses a different recipient field or document shape.
3. **Patient WhatsApp delivery:** patient WhatsApp notifications are sent only if Cloud API credentials are configured and a patient phone number is available. In-app notifications are also inserted.
4. **Appointment status workflow:** only these transitions are accepted: pending → confirmed/cancelled; confirmed → completed/cancelled. Completed and cancelled appointments are terminal.
5. **Medical record files:** `file_url` accepts an absolute URL. This API does not upload files; connect it to the project's existing media upload/storage endpoint if file uploads are required.
6. **Testing:** syntax compilation was run on the generated Python files. A live end-to-end test requires your actual Django settings, MongoDB, Admin/Patient notification schema, JWT, and Meta WhatsApp credentials.

## Example requests

Appointment status:
```json
{"status": "confirmed", "notes": "Confirmed by doctor"}
```

Weekly schedule:
```json
{
  "weekly_availability": [
    {"day": "Monday", "enabled": true, "start_time": "09:00 AM", "end_time": "05:00 PM"},
    {"day": "Tuesday", "enabled": true, "start_time": "09:00", "end_time": "17:00"},
    {"day": "Wednesday", "enabled": true, "start_time": "09:00", "end_time": "17:00"},
    {"day": "Thursday", "enabled": true, "start_time": "09:00", "end_time": "17:00"},
    {"day": "Friday", "enabled": true, "start_time": "09:00", "end_time": "17:00"},
    {"day": "Saturday", "enabled": false, "start_time": "", "end_time": ""},
    {"day": "Sunday", "enabled": false, "start_time": "", "end_time": ""}
  ],
  "slot_duration": 30,
  "consultation_type": "Online & In-person",
  "break_start": "01:00 PM",
  "break_end": "02:00 PM",
  "max_patients_per_day": 16
}
```

Date-specific absence:
```json
{
  "date": "2026-12-28",
  "type": "unavailable",
  "reason": "Emergency leave"
}
```

Medical record:
```json
{
  "patient_id": "PATIENT_OBJECT_ID",
  "type": "prescription",
  "title": "Prescription",
  "description": "Treatment plan",
  "date": "2026-12-24",
  "status": "available",
  "notes": ""
}
```
