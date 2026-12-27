from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from config.database import db

users=db["users"]; departments=db["departments"]; appointments=db["appointments"]
medical_records=db["medical_records"]; notifications=db["notifications"]
support_requests=db["patient_support_requests"]; chat_conversations=db["patient_chat_conversations"]

def oid(value):
    try: return ObjectId(str(value))
    except (InvalidId,TypeError): return None

def iso(value):
    return value.isoformat() if hasattr(value,"isoformat") else value

def get_patient(patient_id):
    obj=oid(patient_id)
    return users.find_one({"_id":obj,"role":"patient"}) if obj else None

def update_patient(patient_id,data):
    obj=oid(patient_id)
    if not obj: return None
    updates=dict(data); updates["updated_at"]=datetime.now(timezone.utc)
    result=users.update_one({"_id":obj,"role":"patient"},{"$set":updates})
    return get_patient(patient_id) if result.matched_count else None

def get_public_doctors():
    return list(users.find({"role":"doctor","status":"active","is_active":True,"is_verified":True}).sort([("first_name",1),("last_name",1)]))

def get_public_doctor(doctor_id):
    obj=oid(doctor_id)
    return users.find_one({"_id":obj,"role":"doctor","status":"active","is_active":True,"is_verified":True}) if obj else None

def get_appointments(patient_id,status_filter=None,period=None):
    today=datetime.now().date().isoformat(); query={"patient_id":str(patient_id)}
    if period=="upcoming":
        query.update({"appointment_date":{"$gte":today},"status":{"$in":["pending","confirmed","upcoming"]}})
    elif period=="past":
        query["$or"]=[{"appointment_date":{"$lt":today}},{"status":{"$in":["completed","cancelled"]}}]
    if status_filter: query["status"]=status_filter
    direction=1 if period=="upcoming" else -1
    return list(appointments.find(query).sort([("appointment_date",direction),("appointment_time",direction),("created_at",-1)]))

def get_appointment(patient_id,appointment_id):
    obj=oid(appointment_id)
    return appointments.find_one({"_id":obj,"patient_id":str(patient_id)}) if obj else None

def cancel_appointment(patient_id,appointment_id):
    obj=oid(appointment_id)
    if not obj: return None
    now=datetime.now(timezone.utc)
    result=appointments.update_one({"_id":obj,"patient_id":str(patient_id),"status":{"$in":["pending","confirmed"]},"appointment_date":{"$gte":datetime.now().date().isoformat()}},{"$set":{"status":"cancelled","updated_at":now,"cancelled_by":"patient","cancelled_at":now}})
    return get_appointment(patient_id,appointment_id) if result.modified_count else None

def appointment_counts(patient_id):
    base={"patient_id":str(patient_id)}; today=datetime.now().date().isoformat()
    return {"total":appointments.count_documents(base),
            "upcoming":appointments.count_documents({**base,"appointment_date":{"$gte":today},"status":{"$in":["pending","confirmed","upcoming"]}}),
            "completed":appointments.count_documents({**base,"status":"completed"}),
            "cancelled":appointments.count_documents({**base,"status":"cancelled"})}

def get_upcoming_appointment(patient_id):
    return appointments.find_one({"patient_id":str(patient_id),"appointment_date":{"$gte":datetime.now().date().isoformat()},"status":{"$in":["pending","confirmed","upcoming"]}},sort=[("appointment_date",1),("appointment_time",1)])

def get_medical_records(patient_id,record_type=None):
    query={"patient_id":str(patient_id)}
    if record_type: query["type"]=record_type
    return list(medical_records.find(query).sort([("date",-1),("created_at",-1)]))

def get_medical_record(patient_id,record_id):
    obj=oid(record_id)
    return medical_records.find_one({"_id":obj,"patient_id":str(patient_id)}) if obj else None

def medical_record_counts(patient_id):
    base={"patient_id":str(patient_id)}
    return {"total":medical_records.count_documents(base),"consultations":medical_records.count_documents({**base,"type":"consultation"}),"lab_reports":medical_records.count_documents({**base,"type":"lab_report"}),"prescriptions":medical_records.count_documents({**base,"type":"prescription"})}

def add_notification(user_id,title,message,kind,metadata=None):
    doc={"user_id":str(user_id),"title":title,"message":message,"type":kind,"is_read":False,"metadata":metadata or {},"created_at":datetime.now(timezone.utc)}
    notifications.insert_one(doc); return doc

def create_support_request(patient_id,patient,data):
    now=datetime.now(timezone.utc)
    doc={"patient_id":str(patient_id),"patient_name":f"{patient.get('first_name','')} {patient.get('last_name','')}".strip(),"patient_email":patient.get("email",""),"patient_phone":patient.get("phone",""),"subject":data["subject"],"category":data["category"],"message":data["message"],"status":"open","created_at":now,"updated_at":now}
    result=support_requests.insert_one(doc); doc["_id"]=result.inserted_id; return doc

def list_support_requests(patient_id):
    return list(support_requests.find({"patient_id":str(patient_id)}).sort("created_at",-1))

def get_conversation(patient_id,conversation_id):
    obj=oid(conversation_id)
    return chat_conversations.find_one({"_id":obj,"patient_id":str(patient_id)}) if obj else None

def create_conversation(patient_id):
    now=datetime.now(timezone.utc); doc={"patient_id":str(patient_id),"title":"New conversation","messages":[],"created_at":now,"updated_at":now}
    result=chat_conversations.insert_one(doc); return chat_conversations.find_one({"_id":result.inserted_id})

def append_messages(patient_id,conversation_id,messages,title=None):
    obj=oid(conversation_id)
    if not obj: return None
    updates={"$push":{"messages":{"$each":messages}},"$set":{"updated_at":datetime.now(timezone.utc)}}
    if title: updates["$set"]["title"]=title[:80]
    result=chat_conversations.update_one({"_id":obj,"patient_id":str(patient_id)},updates)
    return get_conversation(patient_id,conversation_id) if result.matched_count else None

def list_conversations(patient_id):
    return list(chat_conversations.find({"patient_id":str(patient_id)}).sort("updated_at",-1).limit(30))
