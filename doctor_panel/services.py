"""Service-layer compatibility wrappers for the Doctor Panel API."""
from . import repositories as repo


def get_doctor_dashboard(doctor_id):
    return repo.get_dashboard(doctor_id)


def get_doctor_appointments_data(doctor_id, search=None, status_filter=None, appointment_date=None):
    return repo.list_appointments(doctor_id, search, status_filter, appointment_date)


def get_doctor_schedule_data(doctor_id):
    return repo.get_schedule(doctor_id)


def update_doctor_schedule_data(doctor_id, schedule_data):
    return repo.update_schedule(doctor_id, schedule_data)


def get_doctor_profile_data(doctor_id):
    return repo.doctor_user(doctor_id)



from datetime import datetime
from decimal import Decimal


def update_doctor_profile_data(doctor_id, data):
    update_data = dict(data)

    # Convert Decimal values before saving to MongoDB
    if isinstance(update_data.get("consultation_fee"), Decimal):
        update_data["consultation_fee"] = float(
            update_data["consultation_fee"]
        )

    update_data["updated_at"] = datetime.utcnow()

    repo.users.update_one(
        {
            "_id": repo.oid(doctor_id),
            "role": "doctor"
        },
        {
            "$set": update_data
        }
    )

    return repo.doctor_user(doctor_id)



def get_doctor_patients_data(doctor_id, search=None):
    patients = repo.get_patients(doctor_id, search)
    return {"total": len(patients), "patients": [repo.serialize_patient(p) for p in patients]}


def get_doctor_patient_data(doctor_id, patient_id):
    patient = repo.get_patient_for_doctor(doctor_id, patient_id)
    return repo.serialize_patient(patient) if patient else None


def get_doctor_patient_appointments_data(doctor_id, patient_id):
    return repo.patient_appointments(doctor_id, patient_id)


def create_medical_record_data(doctor_id, doctor, data):
    return repo.create_record(doctor_id, doctor, data)


def get_doctor_medical_records_data(doctor_id, record_type=None):
    return repo.list_records(doctor_id, record_type)


def get_doctor_medical_record_data(doctor_id, record_id):
    return repo.get_record(doctor_id, record_id)


def update_medical_record_data(doctor_id, record_id, data):
    return repo.update_record(doctor_id, record_id, data)


def delete_medical_record_data(doctor_id, record_id):
    return repo.delete_record(doctor_id, record_id)
