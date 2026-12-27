from datetime import datetime, date, timezone, timedelta
import re
from bson import ObjectId
from bson.errors import InvalidId
from config.database import db


users = db["users"]
appointments = db["appointments"]
medical_records = db["medical_records"]
schedules = db["doctor_schedules"]
availability_exceptions = db["doctor_availability_exceptions"]
notifications = db["notifications"]
whatsapp_actions = db["doctor_whatsapp_actions"]
whatsapp_messages = db["doctor_whatsapp_messages"]


def oid(value):
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError):
        return None


def iso(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


def doctor_user(doctor_id):
    object_id = oid(doctor_id)
    if not object_id:
        return None
    return users.find_one({"_id": object_id, "role": "doctor"})


def appointment_query(doctor_id, appointment_id=None):
    query = {"doctor_id": str(doctor_id)}
    if appointment_id is not None:
        object_id = oid(appointment_id)
        if not object_id:
            return None
        query["_id"] = object_id
    return query


def serialize_appointment(doc):
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "patient_id": str(doc.get("patient_id", "")),
        "patient_name": doc.get("patient_name", ""),
        "patient_email": doc.get("patient_email", ""),
        "patient_phone": doc.get("patient_phone", ""),
        "doctor_id": str(doc.get("doctor_id", "")),
        "doctor_name": doc.get("doctor_name", ""),
        "department": doc.get("department", ""),
        "specialization": doc.get("specialization", ""),
        "appointment_date": doc.get("appointment_date", ""),
        "appointment_time": doc.get("appointment_time", ""),
        "appointment_type": doc.get("appointment_type", "General Consultation"),
        "reason": doc.get("reason", ""),
        "notes": doc.get("notes", ""),
        "status": doc.get("status", "pending"),
        "created_at": iso(doc.get("created_at")),
        "updated_at": iso(doc.get("updated_at")),
    }


def get_dashboard(doctor_id):
    docs = list(appointments.find({"doctor_id": str(doctor_id)}).sort(
        [("appointment_date", 1), ("appointment_time", 1)]
    ))
    today = date.today().isoformat()
    today_docs = [d for d in docs if str(d.get("appointment_date", ""))[:10] == today]
    unique_patients = {str(d.get("patient_id")) for d in docs if d.get("patient_id")}
    recent = []
    seen = set()
    for doc in sorted(docs, key=lambda x: (str(x.get("appointment_date", "")), str(x.get("appointment_time", ""))), reverse=True):
        pid = str(doc.get("patient_id", ""))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        recent.append({
            "patient_id": pid,
            "patient_name": doc.get("patient_name", ""),
            "patient_email": doc.get("patient_email", ""),
            "appointment_date": doc.get("appointment_date", ""),
            "appointment_time": doc.get("appointment_time", ""),
            "status": doc.get("status", "pending"),
        })
        if len(recent) == 5:
            break
    return {
        "today_appointments": [serialize_appointment(d) for d in today_docs],
        "today_schedule": [serialize_appointment(d) for d in today_docs],
        "total_patients": len(unique_patients),
        "pending_requests": sum(d.get("status") == "pending" for d in docs),
        "completed_today": sum(d.get("status") == "completed" for d in today_docs),
        "recent_patients": recent,
    }


def list_appointments(doctor_id, search=None, status_filter=None, appointment_date=None):
    query = {"doctor_id": str(doctor_id)}
    if status_filter:
        query["status"] = status_filter
    if appointment_date:
        query["appointment_date"] = appointment_date
    docs = list(appointments.find(query).sort(
        [("appointment_date", 1), ("appointment_time", 1)]
    ))
    if search:
        term = search.casefold()
        docs = [d for d in docs if any(
            term in str(d.get(field, "")).casefold()
            for field in ("patient_name", "patient_email", "reason", "patient_phone")
        )]
    counts = {s: 0 for s in ("pending", "confirmed", "completed", "cancelled")}
    total = 0
    for d in appointments.find({"doctor_id": str(doctor_id)}, {"status": 1}):
        total += 1
        key = str(d.get("status", "pending")).lower()
        if key in counts:
            counts[key] += 1
    return {"statistics": {"total": total, **counts}, "appointments": [serialize_appointment(d) for d in docs]}


def get_appointment(doctor_id, appointment_id):
    query = appointment_query(doctor_id, appointment_id)
    return serialize_appointment(appointments.find_one(query)) if query else None


def update_appointment(doctor_id, appointment_id, data):
    query = appointment_query(doctor_id, appointment_id)
    if not query:
        return None
    data = dict(data)
    data["updated_at"] = datetime.utcnow()
    result = appointments.update_one(query, {"$set": data})
    if not result.matched_count:
        return None
    return serialize_appointment(appointments.find_one(query))


def patient_ids_for_doctor(doctor_id):
    return list(appointments.distinct("patient_id", {
        "doctor_id": str(doctor_id), "patient_id": {"$exists": True, "$ne": ""}
    }))


def get_patients(doctor_id, search=None):
    ids = [oid(x) for x in patient_ids_for_doctor(doctor_id)]
    ids = [x for x in ids if x]
    if not ids:
        return []
    query = {"_id": {"$in": ids}, "role": "patient"}
    if search:
        query["$or"] = [
            {"first_name": {"$regex": re.escape(search), "$options": "i"}},
            {"last_name": {"$regex": re.escape(search), "$options": "i"}},
            {"email": {"$regex": re.escape(search), "$options": "i"}},
            {"phone": {"$regex": re.escape(search), "$options": "i"}},
        ]
    return list(users.find(query).sort([("first_name", 1), ("last_name", 1)]))


def patient_has_appointment(doctor_id, patient_id):
    return bool(appointments.find_one({
        "doctor_id": str(doctor_id), "patient_id": str(patient_id)
    }))


def get_patient_for_doctor(doctor_id, patient_id):
    patient_oid = oid(patient_id)
    if not patient_oid or not patient_has_appointment(doctor_id, patient_id):
        return None
    return users.find_one({"_id": patient_oid, "role": "patient"})


def patient_appointments(doctor_id, patient_id):
    return [serialize_appointment(d) for d in appointments.find({
        "doctor_id": str(doctor_id), "patient_id": str(patient_id)
    }).sort([("appointment_date", -1), ("appointment_time", -1)])]


def patient_records(doctor_id, patient_id):
    return list(medical_records.find({
        "doctor_id": str(doctor_id), "patient_id": str(patient_id)
    }).sort([("date", -1), ("created_at", -1)]))


def serialize_patient(doc):
    return {
        "id": str(doc["_id"]),
        "first_name": doc.get("first_name", ""),
        "last_name": doc.get("last_name", ""),
        "name": f"{doc.get('first_name', '')} {doc.get('last_name', '')}".strip(),
        "email": doc.get("email", ""),
        "phone": doc.get("phone", ""),
        "gender": doc.get("gender", ""),
        "date_of_birth": iso(doc.get("date_of_birth")),
        "is_active": doc.get("is_active", True),
        "created_at": iso(doc.get("created_at")),
    }


def serialize_record(doc):
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "patient_id": str(doc.get("patient_id", "")),
        "patient_name": doc.get("patient_name", ""),
        "doctor_id": str(doc.get("doctor_id", "")),
        "doctor_name": doc.get("doctor_name", ""),
        "type": doc.get("type", ""),
        "title": doc.get("title", ""),
        "description": doc.get("description", ""),
        "department": doc.get("department", ""),
        "specialization": doc.get("specialization", ""),
        "date": str(doc.get("date", "")),
        "status": doc.get("status", "available"),
        "notes": doc.get("notes", ""),
        "file_name": doc.get("file_name"),
        "file_url": doc.get("file_url"),
        "created_at": iso(doc.get("created_at")),
        "updated_at": iso(doc.get("updated_at")),
    }


def list_records(doctor_id, record_type=None, patient_id=None):
    query = {"doctor_id": str(doctor_id)}
    if record_type:
        query["type"] = record_type
    if patient_id:
        query["patient_id"] = str(patient_id)
    return [serialize_record(d) for d in medical_records.find(query).sort(
        [("date", -1), ("created_at", -1)]
    )]


def create_record(doctor_id, doctor, data):
    patient_id = str(data["patient_id"])
    patient = get_patient_for_doctor(doctor_id, patient_id)
    if not patient:
        raise ValueError("Patient not found or not associated with this doctor.")
    now = datetime.utcnow()
    doc = {
        **data,
        "patient_id": patient_id,
        "patient_name": f"{patient.get('first_name', '')} {patient.get('last_name', '')}".strip(),
        "doctor_id": str(doctor_id),
        "doctor_name": f"{doctor.get('first_name', '')} {doctor.get('last_name', '')}".strip(),
        "doctor_email": doctor.get("email", ""),
        "date": str(data["date"]),
        "created_at": now,
        "updated_at": now,
    }
    doc.pop("patient_id", None)
    doc["patient_id"] = patient_id
    result = medical_records.insert_one(doc)
    return serialize_record(medical_records.find_one({"_id": result.inserted_id}))


def get_record(doctor_id, record_id):
    record_oid = oid(record_id)
    if not record_oid:
        return None
    return serialize_record(medical_records.find_one({
        "_id": record_oid, "doctor_id": str(doctor_id)
    }))


def update_record(doctor_id, record_id, data):
    record_oid = oid(record_id)
    if not record_oid:
        return None
    updates = dict(data)
    if "date" in updates:
        updates["date"] = str(updates["date"])
    updates["updated_at"] = datetime.utcnow()
    query = {"_id": record_oid, "doctor_id": str(doctor_id)}
    result = medical_records.update_one(query, {"$set": updates})
    return serialize_record(medical_records.find_one(query)) if result.matched_count else None


def delete_record(doctor_id, record_id):
    record_oid = oid(record_id)
    if not record_oid:
        return False
    return medical_records.delete_one({
        "_id": record_oid, "doctor_id": str(doctor_id)
    }).deleted_count > 0


DEFAULT_WEEK = [
    {"day": d, "enabled": d not in ("Saturday", "Sunday"),
     "start_time": "09:00", "end_time": "17:00"}
    for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
]


def get_schedule(doctor_id):
    doc = schedules.find_one({"doctor_id": str(doctor_id)})
    if doc:
        return doc
    now = datetime.utcnow()
    doc = {
        "doctor_id": str(doctor_id),
        "weekly_availability": DEFAULT_WEEK,
        "slot_duration": 30,
        "consultation_type": "Online & In-person",
        "break_start": "13:00",
        "break_end": "14:00",
        "max_patients_per_day": 16,
        "created_at": now,
        "updated_at": now,
    }
    schedules.update_one({"doctor_id": str(doctor_id)}, {"$setOnInsert": doc}, upsert=True)
    return schedules.find_one({"doctor_id": str(doctor_id)})


def update_schedule(doctor_id, data):
    get_schedule(doctor_id)
    data = dict(data)
    data["updated_at"] = datetime.utcnow()
    schedules.update_one({"doctor_id": str(doctor_id)}, {"$set": data}, upsert=True)
    return get_schedule(doctor_id)


def list_exceptions(doctor_id, start_date=None, end_date=None):
    query = {"doctor_id": str(doctor_id)}
    if start_date or end_date:
        query["date"] = {}
        if start_date: query["date"]["$gte"] = start_date
        if end_date: query["date"]["$lte"] = end_date
    return list(availability_exceptions.find(query).sort("date", 1))


def save_exception(doctor_id, data, source="dashboard"):
    payload = dict(data)
    payload["date"] = str(payload["date"])
    payload["doctor_id"] = str(doctor_id)
    payload["source"] = source
    payload["updated_at"] = datetime.utcnow()
    availability_exceptions.update_one(
        {"doctor_id": str(doctor_id), "date": payload["date"]},
        {"$set": payload, "$setOnInsert": {"created_at": datetime.utcnow()}},
        upsert=True
    )
    return availability_exceptions.find_one({
        "doctor_id": str(doctor_id), "date": payload["date"]
    })


def add_notification(user_id, title, message, notification_type="appointment", metadata=None):
    # Keep the notification document additive; existing Admin/Patient readers can ignore extra fields.
    doc = {
        "user_id": str(user_id),
        "title": title,
        "message": message,
        "type": notification_type,
        "is_read": False,
        "metadata": metadata or {},
        "created_at": datetime.utcnow(),
    }
    notifications.insert_one(doc)
    return doc


def create_whatsapp_action(doctor_id, sender, action_type, payload, message_text):
    now = datetime.utcnow()
    doc = {
        "doctor_id": str(doctor_id),
        "sender": sender,
        "action_type": action_type,
        "payload": payload,
        "message": message_text,
        "status": "pending",
        "created_at": now,
        "expires_at": datetime.utcnow() + timedelta(hours=24),
    }
    result = whatsapp_actions.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


def get_whatsapp_action(doctor_id, action_id):
    action_oid = oid(action_id)
    if not action_oid:
        return None
    return whatsapp_actions.find_one({
        "_id": action_oid, "doctor_id": str(doctor_id), "status": "pending",
        "expires_at": {"$gt": datetime.utcnow()}
    })


def finish_whatsapp_action(action_id, status_value):
    action_oid = oid(action_id)
    if not action_oid:
        return
    whatsapp_actions.update_one(
        {"_id": action_oid, "status": "pending"},
        {"$set": {"status": status_value, "resolved_at": datetime.utcnow()}}
    )


def pending_whatsapp_actions(doctor_id):
    return list(whatsapp_actions.find({
        "doctor_id": str(doctor_id), "status": "pending",
        "expires_at": {"$gt": datetime.utcnow()}
    }).sort("created_at", -1))


def save_whatsapp_message(doctor_id, wa_id, text, direction="inbound", metadata=None):
    whatsapp_messages.insert_one({
        "doctor_id": str(doctor_id), "wa_id": wa_id, "text": text,
        "direction": direction, "metadata": metadata or {},
        "created_at": datetime.utcnow()
    })


def normalize_phone(phone):
    digits = "".join(ch for ch in str(phone or "") if ch.isdigit())
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("0"):
        country_code = str(__import__("os").getenv("WHATSAPP_DEFAULT_COUNTRY_CODE", "92"))
        digits = country_code + digits[1:]
    return digits


def find_doctor_by_whatsapp(phone):
    digits = normalize_phone(phone)
    for user in users.find({"role": "doctor"}):
        stored = normalize_phone(user.get("phone", ""))
        if stored and stored == digits:
            return user
    return None


def get_public_doctors():
    return list(users.find({
        "role": "doctor", "status": "active",
        "is_active": True, "is_verified": True
    }).sort("created_at", -1))


def _parse_clock(value):
    from datetime import datetime as dt
    raw = str(value or "").strip().upper()
    for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M:%S %p"):
        try:
            return dt.strptime(raw, fmt).time()
        except ValueError:
            continue
    return None


def doctor_is_available(doctor_id, appointment_date, appointment_time):
    """
    Booking validation helper for the Admin appointment-create service.
    Returns (bool, reason). Does not create or modify appointments.
    """
    try:
        target_date = date.fromisoformat(str(appointment_date)[:10])
    except ValueError:
        return False, "Invalid appointment date."

    target_time = _parse_clock(appointment_time)
    if not target_time:
        return False, "Invalid appointment time."

    exception = availability_exceptions.find_one({
        "doctor_id": str(doctor_id), "date": target_date.isoformat()
    })
    if exception and exception.get("type") == "unavailable":
        return False, exception.get("reason") or "Doctor is unavailable on this date."

    schedule = get_schedule(doctor_id)
    day_name = target_date.strftime("%A")
    day_config = next(
        (d for d in schedule.get("weekly_availability", []) if d.get("day") == day_name),
        None
    )

    if exception and exception.get("type") == "available":
        start = _parse_clock(exception.get("start_time"))
        end = _parse_clock(exception.get("end_time"))
    else:
        if not day_config or not day_config.get("enabled"):
            return False, "Doctor is not available on this weekday."
        start = _parse_clock(day_config.get("start_time"))
        end = _parse_clock(day_config.get("end_time"))
        if exception and exception.get("type") == "late" and start:
            from datetime import datetime as dt, timedelta
            start = (dt.combine(target_date, start) + timedelta(
                minutes=int(exception.get("delay_minutes", 0))
            )).time()

    if not start or not end or not (start <= target_time < end):
        return False, "Requested time is outside the doctor's working hours."

    slot_duration = int(schedule.get("slot_duration", 30))
    from datetime import datetime as dt, timedelta
    slot_end = (dt.combine(target_date, target_time) + timedelta(minutes=slot_duration)).time()
    if slot_end > end:
        return False, "Appointment slot exceeds the doctor's working hours."

    break_start = _parse_clock(schedule.get("break_start"))
    break_end = _parse_clock(schedule.get("break_end"))
    if break_start and break_end and target_time < break_end and slot_end > break_start:
        return False, "Requested time overlaps the doctor's break."

    daily_count = appointments.count_documents({
        "doctor_id": str(doctor_id),
        "appointment_date": target_date.isoformat(),
        "status": {"$nin": ["cancelled"]}
    })
    max_per_day = int(schedule.get("max_patients_per_day", 0) or 0)
    if max_per_day and daily_count >= max_per_day:
        return False, "Doctor's daily appointment limit has been reached."

    target_start_minutes = target_time.hour * 60 + target_time.minute
    target_end_minutes = target_start_minutes + slot_duration
    same_day = appointments.find({
        "doctor_id": str(doctor_id),
        "appointment_date": target_date.isoformat(),
        "status": {"$nin": ["cancelled"]}
    }, {"appointment_time": 1})
    for booked in same_day:
        booked_time = _parse_clock(booked.get("appointment_time"))
        if not booked_time:
            continue
        booked_start = booked_time.hour * 60 + booked_time.minute
        booked_end = booked_start + slot_duration
        if target_start_minutes < booked_end and booked_start < target_end_minutes:
            return False, "Requested time overlaps an existing appointment."

    return True, ""
