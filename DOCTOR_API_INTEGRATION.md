# MediCare-AI Doctor Panel API

This package is an update to the uploaded `doctor_panel` Django app. It reuses the existing MongoDB collections and the project's `MongoJWTAuthentication` implementation.

## URL prefix

The endpoints below are relative to the doctor app's include path. If the project currently includes this app at `path("api/doctor/", include("doctor_panel.urls"))`, the full URLs are exactly as shown in the examples below.

## Authentication

All doctor-only endpoints require:

`Authorization: Bearer <doctor_access_token>`

Only authenticated, active users with `role: "doctor"` are allowed. The public doctors endpoint does not require authentication.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/doctor/dashboard/` | Doctor dashboard summary |
| GET | `/api/doctor/appointments/` | List appointments; supports `search`, `status`, `date` query params |
| GET | `/api/doctor/appointments/<appointment_id>/` | Appointment details |
| PATCH | `/api/doctor/appointments/<appointment_id>/` | Update appointment status |
| GET | `/api/doctor/patients/` | Patients associated through appointments; supports `search` |
| GET | `/api/doctor/patients/<patient_id>/` | Patient details, only if associated with doctor |
| GET | `/api/doctor/patients/<patient_id>/appointments/` | Patient's appointment history with this doctor |
| GET | `/api/doctor/medical-records/` | Doctor-authored records; optional `type` filter |
| POST | `/api/doctor/medical-records/` | Create a record for an associated patient |
| GET | `/api/doctor/medical-records/<record_id>/` | Record details owned by this doctor |
| PATCH | `/api/doctor/medical-records/<record_id>/` | Update record owned by this doctor |
| DELETE | `/api/doctor/medical-records/<record_id>/` | Delete record owned by this doctor |
| GET | `/api/doctor/schedule/` | Get weekly schedule |
| PATCH | `/api/doctor/schedule/` | Update weekly schedule |
| GET | `/api/doctor/availability/` | Alias for weekly schedule/availability |
| PATCH | `/api/doctor/availability/` | Alias for weekly schedule/availability |
| GET | `/api/doctor/profile/` | Doctor profile |
| PATCH | `/api/doctor/profile/` | Update editable profile fields |
| GET | `/api/doctor/doctors/` | Public active and verified doctor list |

## Appointment status payload

```json
{
  "status": "confirmed"
}
```

Allowed values match the existing Admin appointment statuses: `pending`, `confirmed`, `completed`, `cancelled`.

## Schedule PATCH payload

```json
{
  "weekly_availability": [
    {"day": "Monday", "enabled": true, "start_time": "09:00 AM", "end_time": "05:00 PM"},
    {"day": "Tuesday", "enabled": true, "start_time": "09:00 AM", "end_time": "05:00 PM"},
    {"day": "Wednesday", "enabled": true, "start_time": "09:00 AM", "end_time": "05:00 PM"},
    {"day": "Thursday", "enabled": true, "start_time": "09:00 AM", "end_time": "05:00 PM"},
    {"day": "Friday", "enabled": true, "start_time": "09:00 AM", "end_time": "05:00 PM"},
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

Time values use `HH:MM AM/PM`. Enabled days require valid start/end times. The availability endpoint is deliberately an alias of the weekly schedule collection so the app does not maintain duplicate schedule data.

## Medical record POST payload

```json
{
  "patient_id": "<patient MongoDB ObjectId as string>",
  "type": "consultation",
  "title": "Follow-up consultation",
  "description": "Patient follow-up notes",
  "department": "Cardiology",
  "specialization": "Cardiology",
  "date": "2026-12-21",
  "status": "available",
  "notes": "Follow up in two weeks",
  "file_name": null,
  "file_url": null
}
```

Record types accepted: `consultation`, `lab_report`, `prescription`. A doctor can create/read/update/delete only their own medical records, and can create a record only for a patient who has an appointment with that doctor.

## Existing collections reused

- `users`
- `appointments`
- `medical_records`
- `doctor_schedules`

No Admin collections or Admin endpoints are changed by this app update.

## Frontend integration notes

- Keep the doctor's access token in the existing auth flow and send it through the configured Angular auth interceptor.
- Use `success` plus the relevant response property (`dashboard`, `appointments`, `data`, `schedule`, or `profile`) when mapping API responses.
- The appointment list returns `statistics`, `appointments`, and `count` at the top level.
- The patient list returns `data.total` and `data.patients`.
- The medical record list returns `data.total` and `data.records`.

## Validation performed

Python syntax compilation (`compileall`) passed for the app files in this archive. A live Django/MongoDB integration test was not possible from this app-only ZIP because the full project settings, database configuration, and runtime credentials were not included.
