from datetime import datetime,date,timedelta,timezone
import json, os, urllib.request, urllib.error
from . import repositories as repo
from doctor_panel import repositories as doctor_repo


def _name(doc): return f"{doc.get('first_name','')} {doc.get('last_name','')}".strip()
def _clock(value):
    raw=str(value or "").strip().upper()
    for fmt in ("%H:%M","%H:%M:%S","%I:%M %p","%I:%M:%S %p"):
        try: return datetime.strptime(raw,fmt).time()
        except ValueError: pass
    return None

def _appointment(doc):
    if not doc: return None
    keys=("patient_id","patient_name","patient_email","doctor_id","doctor_name","doctor_email","department","specialization","appointment_date","appointment_time","appointment_type","reason","notes","status")
    result={k:doc.get(k,"") for k in keys}; result["id"]=str(doc.get("_id"))
    result["created_at"]=repo.iso(doc.get("created_at")); result["updated_at"]=repo.iso(doc.get("updated_at"))
    return result

def _doctor(doc):
    if not doc:return None
    fee=doc.get("consultation_fee")
    try: fee=float(fee) if fee is not None else None
    except (TypeError,ValueError): fee=None
    return {"id":str(doc["_id"]),"first_name":doc.get("first_name",""),"last_name":doc.get("last_name",""),"name":_name(doc),"email":doc.get("email",""),"phone":doc.get("phone",""),"department":doc.get("department",""),"specialization":doc.get("specialization",""),"qualification":doc.get("qualification",""),"experience":doc.get("experience",0),"profile_image":doc.get("profile_image",""),"about":doc.get("about",""),"languages":doc.get("languages",[]),"consultation_fee":fee}

def _record(doc):
    if not doc:return None
    return {"id":str(doc.get("_id")),"patient_id":str(doc.get("patient_id","")),"title":doc.get("title",""),"type":doc.get("type",""),"description":doc.get("description",""),"doctor_id":str(doc.get("doctor_id","")),"doctor_name":doc.get("doctor_name",""),"doctor_email":doc.get("doctor_email",""),"specialization":doc.get("specialization",""),"department":doc.get("department",""),"date":repo.iso(doc.get("date")) or "","status":doc.get("status","available"),"notes":doc.get("notes",""),"file_name":doc.get("file_name"),"file_url":doc.get("file_url"),"created_at":repo.iso(doc.get("created_at")),"updated_at":repo.iso(doc.get("updated_at"))}

def dashboard(patient_id):
    patient=repo.get_patient(patient_id)
    if not patient:return None
    recent=repo.get_appointments(patient_id)
    upcoming=repo.get_upcoming_appointment(patient_id)
    return {"patient":{"id":str(patient["_id"]),"first_name":patient.get("first_name",""),"last_name":patient.get("last_name",""),"full_name":_name(patient),"email":patient.get("email",""),"phone":patient.get("phone",""),"gender":patient.get("gender",""),"date_of_birth":patient.get("date_of_birth",""),"profile_image":patient.get("profile_image","")},"quick_actions":{"appointments":repo.appointments.count_documents({"patient_id":str(patient_id)}),"doctors":len(doctor_repo.get_public_doctors()),"departments":repo.departments.count_documents({"status":"active"})},"appointment_summary":repo.appointment_counts(patient_id),"medical_record_summary":repo.medical_record_counts(patient_id),"recent_appointments":[_appointment(x) for x in recent[:5]],"upcoming_appointment":_appointment(upcoming),"appointment_reminder":{"has_reminder":True,"appointment_id":str(upcoming["_id"]),"doctor_name":upcoming.get("doctor_name",""),"department":upcoming.get("department",""),"date":upcoming.get("appointment_date",""),"time":upcoming.get("appointment_time",""),"status":upcoming.get("status","")} if upcoming else {"has_reminder":False}}

def doctors(): return [_doctor(x) for x in doctor_repo.get_public_doctors()]
def doctor_detail(doctor_id): return _doctor(repo.get_public_doctor(doctor_id))

def available_slots(doctor_id,selected_date):
    if not repo.get_public_doctor(doctor_id): raise ValueError("Doctor not found or not accepting appointments.")
    if selected_date<date.today(): raise ValueError("Please select today or a future date.")
    schedule=doctor_repo.get_schedule(doctor_id)
    exception=doctor_repo.availability_exceptions.find_one({"doctor_id":str(doctor_id),"date":selected_date.isoformat()})
    if exception and exception.get("type")=="unavailable":return []
    day_cfg=next((x for x in schedule.get("weekly_availability",[]) if x.get("day")==selected_date.strftime("%A")),None)
    if exception and exception.get("type")=="available": start,end=_clock(exception.get("start_time")),_clock(exception.get("end_time"))
    else:
        if not day_cfg or not day_cfg.get("enabled"):return []
        start,end=_clock(day_cfg.get("start_time")),_clock(day_cfg.get("end_time"))
    if not start or not end or start>=end:return []
    duration=max(5,int(schedule.get("slot_duration",30))); cursor=datetime.combine(selected_date,start); finish=datetime.combine(selected_date,end); now=datetime.now(); slots=[]
    while cursor+timedelta(minutes=duration)<=finish:
        if selected_date!=date.today() or cursor>now:
            slot=cursor.strftime("%H:%M")
            ok,_=doctor_repo.doctor_is_available(doctor_id,selected_date.isoformat(),slot)
            if ok:slots.append(slot)
        cursor+=timedelta(minutes=duration)
    return slots

def book_appointment(patient_id,data):
    patient=repo.get_patient(patient_id); doctor=repo.get_public_doctor(data["doctor_id"])
    if not patient:raise ValueError("Patient account not found.")
    if not doctor:raise ValueError("Doctor not found or not accepting appointments.")
    day=data["appointment_date"]; tm=data["appointment_time"]
    if day<date.today():raise ValueError("Appointment date cannot be in the past.")
    slot=tm.strftime("%H:%M")
    if slot not in available_slots(data["doctor_id"],day):raise ValueError("This time slot is no longer available. Please choose another slot.")
    ok,reason=doctor_repo.doctor_is_available(data["doctor_id"],day.isoformat(),slot)
    if not ok:raise ValueError(reason or "This time slot is unavailable.")
    now=datetime.now(timezone.utc)
    doc={"patient_id":str(patient["_id"]),"patient_name":_name(patient),"patient_email":patient.get("email",""),"patient_phone":patient.get("phone",""),"doctor_id":str(doctor["_id"]),"doctor_name":_name(doctor),"doctor_email":doctor.get("email",""),"department":doctor.get("department",""),"specialization":doctor.get("specialization",""),"appointment_date":day.isoformat(),"appointment_time":tm.strftime("%H:%M:%S"),"appointment_type":"General Consultation","reason":data.get("reason",""),"notes":"","status":"pending","created_at":now,"updated_at":now}
    result=repo.appointments.insert_one(doc); saved=repo.appointments.find_one({"_id":result.inserted_id})
    repo.add_notification(patient["_id"],"Appointment requested",f"Your appointment request with Dr. {_name(doctor)} has been submitted.","appointment",{"appointment_id":str(result.inserted_id)})
    repo.add_notification(doctor["_id"],"New appointment request",f"{_name(patient)} requested an appointment on {day.isoformat()} at {slot}.","appointment",{"appointment_id":str(result.inserted_id)})
    return _appointment(saved)

def appointments_list(patient_id,status_filter=None,period=None):
    docs=repo.get_appointments(patient_id,status_filter,period)
    return {"summary":repo.appointment_counts(patient_id),"count":len(docs),"appointments":[_appointment(x) for x in docs]}
def appointment_detail(patient_id,appointment_id):return _appointment(repo.get_appointment(patient_id,appointment_id))

def cancel_patient_appointment(patient_id,appointment_id):
    old=repo.get_appointment(patient_id,appointment_id)
    if not old:raise ValueError("Appointment not found.")
    if str(old.get("status","")).lower() not in ("pending","confirmed"):raise ValueError("Only pending or confirmed appointments can be cancelled.")
    try: day=date.fromisoformat(str(old.get("appointment_date",""))[:10])
    except ValueError:raise ValueError("Appointment has an invalid date and cannot be cancelled.")
    if day<date.today():raise ValueError("Past appointments cannot be cancelled.")
    if day == date.today():
        appt_time = _clock(old.get("appointment_time"))
        if appt_time and appt_time <= datetime.now().time():
            raise ValueError("An appointment whose time has passed cannot be cancelled.")
    updated=repo.cancel_appointment(patient_id,appointment_id)
    if not updated:raise ValueError("Appointment could not be cancelled. Refresh and try again.")
    if old.get("doctor_id"):
        repo.add_notification(old["doctor_id"],"Appointment cancelled",f"{old.get('patient_name','A patient')} cancelled the appointment on {old.get('appointment_date','')} at {old.get('appointment_time','')}.","appointment",{"appointment_id":str(old["_id"])})
    return _appointment(updated)

def medical_records(patient_id,record_type=None):
    docs=repo.get_medical_records(patient_id,record_type)
    return {"summary":repo.medical_record_counts(patient_id),"count":len(docs),"records":[_record(x) for x in docs]}
def medical_record(patient_id,record_id):return _record(repo.get_medical_record(patient_id,record_id))

def profile(patient_id):
    p=repo.get_patient(patient_id)
    if not p:return None
    return {"id":str(p["_id"]),"first_name":p.get("first_name",""),"last_name":p.get("last_name",""),"email":p.get("email",""),"phone":p.get("phone",""),"gender":p.get("gender",""),"date_of_birth":p.get("date_of_birth",""),"address":p.get("address",""),"profile_image":p.get("profile_image",""),"created_at":repo.iso(p.get("created_at")),"updated_at":repo.iso(p.get("updated_at"))}
def update_profile(patient_id,data):
    updated=repo.update_patient(patient_id,data)
    if not updated:raise ValueError("Unable to update patient profile.")
    return profile(patient_id)

def submit_support(patient_id,data):
    p=repo.get_patient(patient_id)
    if not p:raise ValueError("Patient account not found.")
    doc=repo.create_support_request(patient_id,p,data)
    return {"id":str(doc["_id"]),"subject":doc["subject"],"category":doc["category"],"message":doc["message"],"status":doc["status"],"created_at":repo.iso(doc["created_at"])}
def support_list(patient_id):
    return [{"id":str(x["_id"]),"subject":x.get("subject",""),"category":x.get("category",""),"message":x.get("message",""),"status":x.get("status","open"),"response":x.get("response",""),"created_at":repo.iso(x.get("created_at")),"updated_at":repo.iso(x.get("updated_at"))} for x in repo.list_support_requests(patient_id)]

def _chat_answer(message):
    # Optional generative mode: enabled only when an API key is explicitly configured.
    # Only the current message is sent; no profile, appointment or medical-record data is shared.
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if api_key:
        try:
            payload = {
                "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                "messages": [
                    {"role": "system", "content": (
                        "You are MediCare-AI's patient navigation assistant. Help with appointment booking, "
                        "finding doctors, medical-record navigation, profile and support workflows, and "
                        "general health education. Do not diagnose, prescribe, recommend dosages, or claim "
                        "to replace a clinician. For chest pain, breathing difficulty, stroke signs, loss "
                        "of consciousness, severe bleeding, or other urgent symptoms, tell the user to seek "
                        "emergency medical care immediately. Do not ask for passwords, OTPs, payment details, "
                        "or unnecessary identifying/medical information. Keep responses concise and clear."
                    )},
                    {"role": "user", "content": message},
                ],
                "temperature": 0.3,
            }
            request = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=18) as response:
                result = json.loads(response.read().decode("utf-8"))
            answer = result["choices"][0]["message"]["content"].strip()
            if answer:
                return answer
        except Exception:
            # Keep the patient experience available if the model provider is temporarily unavailable.
            pass
    q=message.casefold()
    if any(x in q for x in ("chest pain","can't breathe","cannot breathe","difficulty breathing","unconscious","severe bleeding","stroke")):
        return "This may be an emergency. Please seek emergency medical care now or contact your local emergency service. Do not wait for a chatbot response. Ask someone nearby to help you if possible."
    if any(x in q for x in ("book","appointment","schedule","doctor","available slot")):
        return "To book an appointment, open Book Appointment, choose a doctor, select a date, and choose one of the available time slots. Your request is submitted as pending until the clinic confirms it. You can track it under My Appointments."
    if any(x in q for x in ("cancel","cancellation")):
        return "Open My Appointments, select the future appointment, and choose Cancel. Only pending or confirmed future appointments can be cancelled from your patient account."
    if any(x in q for x in ("prescription","medical record","lab report","report")):
        return "Your prescriptions, consultation notes, and lab reports appear under Medical Records after your doctor adds them. Open a record to view its details or its attachment, if one is available."
    if any(x in q for x in ("profile","phone","email","personal details","update details")):
        return "You can update your name, phone number, gender, date of birth, and address from My Profile. Your login email and account role are protected."
    if any(x in q for x in ("support","help","contact","problem","issue")):
        return "Open Help & Support and submit a request under appointments, account, medical records, technical, or general support. Include a short subject and explain the issue."
    if any(x in q for x in ("fever","headache","pain","medicine","medication","symptom","diagnose")):
        return "I can provide general healthcare information, but I cannot diagnose a condition or recommend personal medicines or dosages. Please contact a qualified healthcare professional, especially if symptoms are new, worsening, or concerning. Seek emergency care for severe or urgent symptoms."
    return "I’m your MediCare-AI patient assistant. I can guide you through booking or cancelling appointments, finding doctors, viewing prescriptions and lab reports, updating your profile, and contacting support. I cannot diagnose conditions or prescribe medicines. What would you like help with?"

def chat(patient_id,message,conversation_id=None):
    conv=repo.get_conversation(patient_id,conversation_id) if conversation_id else None
    if conversation_id and not conv:raise ValueError("Conversation not found.")
    if not conv:conv=repo.create_conversation(patient_id); conversation_id=str(conv["_id"])
    now=datetime.now(timezone.utc); answer=_chat_answer(message)
    user_msg={"role":"user","content":message,"created_at":now}; bot_msg={"role":"assistant","content":answer,"created_at":datetime.now(timezone.utc)}
    updated=repo.append_messages(patient_id,conversation_id,[user_msg,bot_msg],message[:70] if not conv.get("messages") else None)
    return {"conversation_id":conversation_id,"answer":answer,"messages":[{"role":m["role"],"content":m["content"],"created_at":repo.iso(m.get("created_at"))} for m in updated.get("messages",[])[-12:]],"suggestions":["How can I book an appointment?","How do I view my prescription?","How can I contact support?"]}
def chat_conversations(patient_id):
    return [{"id":str(x["_id"]),"title":x.get("title","Conversation"),"last_message":x.get("messages",[{}])[-1].get("content","") if x.get("messages") else "","updated_at":repo.iso(x.get("updated_at"))} for x in repo.list_conversations(patient_id)]
def chat_conversation(patient_id,conversation_id):
    x=repo.get_conversation(patient_id,conversation_id)
    if not x:return None
    return {"id":str(x["_id"]),"title":x.get("title","Conversation"),"messages":[{"role":m.get("role"),"content":m.get("content"),"created_at":repo.iso(m.get("created_at"))} for m in x.get("messages",[])],"created_at":repo.iso(x.get("created_at")),"updated_at":repo.iso(x.get("updated_at"))}
