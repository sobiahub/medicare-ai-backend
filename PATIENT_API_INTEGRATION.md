# MediCare-AI Patient API Integration

All endpoints use `/api/patient/` and require `Authorization: Bearer <patient_access_token>`. The backend enforces the `patient` role and scopes appointments, records, support tickets and chat conversations to the authenticated patient.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `dashboard/` | Patient dashboard, counts, recent and nearest upcoming appointment |
| GET | `doctors/` | Active, verified doctors available for booking |
| GET | `doctors/{doctor_id}/` | Doctor details |
| GET | `doctors/{doctor_id}/availability/?date=YYYY-MM-DD` | Available time slots calculated from doctor schedule, breaks, exceptions and existing appointments |
| POST | `appointments/` | Book an appointment request; status is always `pending` |
| GET | `appointments/?period=upcoming` | Upcoming appointments |
| GET | `appointments/?period=past` | Past/completed/cancelled appointments |
| GET | `appointments/?status=pending` | Status filter; also accepts `confirmed`, `completed`, `cancelled` |
| GET | `appointments/{appointment_id}/` | Appointment detail belonging to current patient |
| PATCH | `appointments/{appointment_id}/cancel/` | Cancel a future pending/confirmed appointment |
| GET | `medical-records/` | All records; optional `?type=prescription`, `lab_report`, `consultation` |
| GET | `medical-records/{record_id}/` | Record details |
| GET | `medical-records/{record_id}/download/` | Securely returns attachment metadata/URL for an owned record |
| GET | `profile/` | Patient profile |
| PATCH | `profile/` | Update name, phone, gender, DOB and address |
| GET | `support/` | Patient's own support requests |
| POST | `support/` | Submit a support ticket |
| POST | `chat/` | Send a patient assistant message |
| GET | `chat/conversations/` | List patient's own conversations |
| GET | `chat/conversations/{conversation_id}/` | Retrieve one of patient's own conversations |

### Booking body

```json
{
  "doctor_id": "MONGODB_DOCTOR_ID",
  "appointment_date": "2027-01-05",
  "appointment_time": "09:30",
  "reason": "General consultation"
}
```

The chosen time must be one of the slots returned by the availability endpoint. Booking is revalidated server-side. Appointment status is set by the backend to `pending`; the patient cannot set it to confirmed/completed.

### Profile body

```json
{
  "first_name": "Patient",
  "last_name": "Name",
  "phone": "03XXXXXXXXX",
  "gender": "female",
  "date_of_birth": "2000-01-01",
  "address": "Bahawalpur"
}
```

### Support body

```json
{
  "subject": "Unable to view prescription",
  "category": "medical_records",
  "message": "I cannot open the prescription added to my account. Please help."
}
```

### Chat body

```json
{
  "message": "How can I book an appointment?"
}
```

To continue an existing conversation, also send `conversation_id` from the previous response.

## Chatbot safety and current capability

The assistant works in two modes. Without an API key, it uses built-in patient-guidance replies. To enable generative AI, configure `OPENAI_API_KEY` and optionally `OPENAI_MODEL` in the backend environment. When enabled, only the current chat message is sent to the OpenAI API; patient profile, appointments and medical records are not included. Disclose this external processing in your app privacy notice and review provider data-retention settings before production. The assistant does not diagnose or prescribe medicines; urgent symptoms are directed to emergency care. If the provider is unavailable, built-in guidance remains available.

## MongoDB collections used/created

Existing: `users`, `appointments`, `medical_records`, `departments`, `doctor_schedules`, `doctor_availability_exceptions`, `notifications`.
New: `patient_support_requests`, `patient_chat_conversations`.

## Notes

- No Django ORM migration is required for these MongoDB collections.
- Patient appointment and record IDs are always checked against the logged-in patient's ID.
- Patient cancellation is limited to future `pending`/`confirmed` appointments.
- Actual file hosting remains controlled by the `file_url` saved by the doctor. The download endpoint returns that URL only after verifying record ownership; it does not proxy arbitrary remote URLs.
- The uploaded ZIP's `settings.py` referenced a `chatbot` app but did not include its package. A minimal AppConfig package is included so Django can load `INSTALLED_APPS`; the patient assistant endpoints live in `patient_panel`.
