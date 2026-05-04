from fastapi import FastAPI, HTTPException, Body, Query, Request
import os
from dotenv import load_dotenv

load_dotenv()
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator
import math, re, time
from collections import Counter

from Database.db import (
    get_all_teachers, get_teacher_rating, get_teacher_sections, get_teacher_subjects,
    get_teachers_by_course_code, get_teachers_by_section, get_teachers_by_subject,
    get_subject_by_course_code, search_teachers_full_text, get_teacher_reviews,
    add_teacher as db_add_teacher, bulk_add_teachers as db_bulk_add_teachers, update_teacher as db_update_teacher, remove_teacher as db_remove_teacher, 
    add_review as db_add_review, init_db,
    get_all_reviews, add_timetable, get_timetable, add_syllabus, get_syllabus
)
from llm import extract_teachers_from_schedule as llm_extract_teachers, extract_teachers_from_image as llm_extract_teachers_from_image, extract_raw_text_from_image as llm_extract_raw_text_from_image

app = FastAPI(
    title="AI College Assistant API",
    description="Microservice backend separating UI and Database.",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow React app origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    print("Initializing Database...")
    try:
        init_db()
        print("Database initialized successfully.")
    except Exception as e:
        print(f"Warning: Database initialization failed: {e}")
        print("The server will start, but database-dependent features may fail until the connection is restored.")

# ── Teachers CRUD ────────────────────────────────────────────
@app.get("/api/teachers/all")
def api_get_all_teachers():
    return {"data": get_all_teachers()}

@app.get("/api/teachers/{teacher_name}/rating")
def api_get_teacher_rating(teacher_name: str):
    return {"data": get_teacher_rating(teacher_name)}

@app.get("/api/teachers/{teacher_name}/sections")
def api_get_teacher_sections(teacher_name: str):
    return {"data": get_teacher_sections(teacher_name)}

@app.get("/api/teachers/{teacher_name}/subjects")
def api_get_teacher_subjects(teacher_name: str):
    return {"data": get_teacher_subjects(teacher_name)}

@app.get("/api/teachers/course/{code}")
def api_get_teachers_by_course_code(code: str):
    return {"data": get_teachers_by_course_code(code)}

@app.get("/api/teachers/section/{section}")
def api_get_teachers_by_section(section: str):
    return {"data": get_teachers_by_section(section)}

@app.get("/api/teachers/subject/{subject}")
def api_get_teachers_by_subject(subject: str):
    return {"data": get_teachers_by_subject(subject)}

@app.get("/api/subject/course/{code}")
def api_get_subject_by_course_code(code: str):
    return {"data": get_subject_by_course_code(code)}

@app.get("/api/search")
def api_search_teachers_full_text(q: str, limit: int = 20):
    return {"data": search_teachers_full_text(q, limit)}

@app.get("/api/teachers/{teacher_name}/reviews")
def api_get_teacher_reviews(teacher_name: str, limit: int = 5):
    return {"data": get_teacher_reviews(teacher_name, limit)}

@app.post("/api/teachers")
def api_add_teacher(payload: dict = Body(...)):
    section = payload.get("section")
    subject = payload.get("subject")
    course_code = payload.get("course_code", "")
    teacher = payload.get("teacher")
    cabin = payload.get("cabin", "")
    lectures = payload.get("lectures", 0)
    tutorials = payload.get("tutorials", 0)
    practicals = payload.get("practicals", 0)
    credits = payload.get("credits", 0)

    if not (section and subject and teacher):
        raise HTTPException(status_code=400, detail="Missing fields")
    try:
        db_add_teacher(section, subject, course_code, teacher, cabin, lectures, tutorials, practicals, credits)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/teachers/bulk")
def api_bulk_add_teachers(payload: List[dict] = Body(...)):
    if not payload:
        raise HTTPException(status_code=400, detail="Empty payload")
    try:
        count = db_bulk_add_teachers(payload)
        return {"status": "success", "added_count": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/teachers")
def api_update_teacher(payload: dict = Body(...)):
    old_sec = payload.get("old_section")
    old_subj = payload.get("old_subject")
    old_teacher = payload.get("old_teacher")
    new_sec = payload.get("new_section")
    new_subj = payload.get("new_subject")
    new_code = payload.get("new_course_code", "")
    new_teacher = payload.get("new_teacher")
    cabin = payload.get("cabin", "")
    lectures = payload.get("lectures", 0)
    tutorials = payload.get("tutorials", 0)
    practicals = payload.get("practicals", 0)
    credits = payload.get("credits", 0)
    
    if not (old_sec and old_subj and old_teacher and new_sec and new_subj and new_teacher):
        raise HTTPException(status_code=400, detail="Missing required fields")
    try:
        db_update_teacher(old_sec, old_subj, old_teacher, new_sec, new_subj, new_code, new_teacher, cabin, lectures, tutorials, practicals, credits)
        return {"status": "success"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/teachers")
def api_remove_teacher(payload: dict = Body(...)):
    section = payload.get("section")
    subject = payload.get("subject")
    teacher = payload.get("teacher")
    if not (section and subject and teacher):
        raise HTTPException(status_code=400, detail="Missing fields")
    try:
        db_remove_teacher(section, subject, teacher)
        return {"status": "success"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Reviews ──────────────────────────────────────────────────
@app.get("/api/reviews/all")
def api_get_all_reviews():
    return {"data": get_all_reviews()}

@app.post("/api/reviews")
def api_add_review(payload: dict = Body(...)):
    section = payload.get("section")
    subject = payload.get("subject")
    teacher = payload.get("teacher")
    rating = payload.get("rating")
    review_text = payload.get("review_text", "")
    if not (section and subject and teacher and rating):
        raise HTTPException(status_code=400, detail="Missing fields")
    try:
        db_add_review(section, subject, teacher, rating, review_text)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Timetables ───────────────────────────────────────────────
@app.get("/api/timetables/{section}")
def api_get_timetable(section: str):
    return {"data": get_timetable(section)}

@app.post("/api/timetables")
def api_add_timetable(payload: dict = Body(...)):
    section = payload.get("section")
    content = payload.get("content")
    if not (section and content):
        raise HTTPException(status_code=400, detail="Missing section or content")
    try:
        add_timetable(section, content)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Syllabi ──────────────────────────────────────────────────
@app.get("/api/syllabi/{subject}")
def api_get_syllabus(subject: str):
    return {"data": get_syllabus(subject)}

@app.post("/api/syllabi")
def api_add_syllabus(payload: dict = Body(...)):
    subject = payload.get("subject")
    content = payload.get("content")
    if not (subject and content):
        raise HTTPException(status_code=400, detail="Missing subject or content")
    try:
        add_syllabus(subject, content)
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Semantic Search ──────────────────────────────────────────
def text_to_vector(text: str):
    words = re.findall(r'\w+', text.lower())
    return Counter(words)

def get_cosine(vec1, vec2):
    intersection = set(vec1.keys()) & set(vec2.keys())
    numerator = sum([vec1[x] * vec2[x] for x in intersection])
    sum1 = sum([val**2 for val in vec1.values()])
    sum2 = sum([val**2 for val in vec2.values()])
    denominator = math.sqrt(sum1) * math.sqrt(sum2)
    return float(numerator) / denominator if denominator else 0.0

@app.get("/api/reviews/semantic_search")
def api_semantic_search_reviews(q: str, limit: int = 5):
    from Database.db import get_recent_reviews
    all_reviews = get_recent_reviews(limit=2000)
    query_vec = text_to_vector(q)
    results = []
    
    for rev in all_reviews:
        text = rev[4]
        if not text: continue
        rev_vec = text_to_vector(text)
        sim = get_cosine(query_vec, rev_vec)
        if sim > 0:
            results.append({
                "similarity": sim,
                "teacher": rev[2],
                "subject": rev[1],
                "rating": rev[3],
                "review_text": text
            })
            
    results.sort(key=lambda x: x["similarity"], reverse=True)
    return {"data": results[:limit]}

@app.post("/api/teachers/extract")
def api_extract_teachers(payload: dict = Body(...)):
    text = payload.get("text")
    if not text:
        raise HTTPException(status_code=400, detail="Missing text")
    try:
        teachers = llm_extract_teachers(text)
        return {"data": teachers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/teachers/extract_image")
def api_extract_teachers_from_image(payload: dict = Body(...)):
    image_b64 = payload.get("image_b64")
    mime_type = payload.get("mime_type", "image/jpeg")
    if not image_b64:
        raise HTTPException(status_code=400, detail="Missing base64 image")
    try:
        teachers = llm_extract_teachers_from_image(image_b64, mime_type)
        return {"data": teachers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/extract_raw_text_from_image")
def api_extract_raw_text_from_image(payload: dict = Body(...)):
    image_b64 = payload.get("image_b64")
    mime_type = payload.get("mime_type", "image/jpeg")
    if not image_b64:
        raise HTTPException(status_code=400, detail="Missing base64 image")
    try:
        text = llm_extract_raw_text_from_image(image_b64, mime_type)
        return {"data": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class ChatRequest(BaseModel):
    query: str
    history: List[List[str]] = []
    memory: Dict[str, Optional[str]] = {"last_section": None, "last_subject": None, "last_teacher": None}

@app.post("/api/chat")
def api_chat(payload: ChatRequest):
    from utils import (
        normalize, detect_intent, detect_teaching_intent, extract_section_code, 
        extract_subject_or_course, generate_smalltalk_response, 
        rewrite_query, unpack_teacher_row, resolve_subject_name, resolve_teacher_name
    )
    from llm import generate_rag_response, generate_ollama_fallback, generate_teaching_response
    
    raw_query = payload.query.strip()
    if not raw_query: return {"response": "", "memory": payload.memory}
    
    user_query = rewrite_query(raw_query, payload.memory)
    user_query_norm = normalize(user_query)
    
    smalltalk = generate_smalltalk_response(user_query_norm)
    if smalltalk:
        return {"response": smalltalk, "memory": payload.memory}

    # ── Teaching Mode ─────────────────────────────────────────
    if detect_teaching_intent(user_query_norm):
        # Try to find relevant syllabus — by subject extracted from query or memory
        subject_code = extract_subject_or_course(user_query_norm)
        all_rows = get_all_teachers()
        candidates = [unpack_teacher_row(r) for r in all_rows]
        if not subject_code:
            subject_code = resolve_subject_name(user_query_norm, candidates)
        
        # Try looking up syllabus by subject name or last known subject
        syll_key = subject_code or payload.memory.get("last_subject")
        syllabus_content = get_syllabus(syll_key) if syll_key else None
        
        if not syllabus_content:
            # No syllabus found — ask user to upload/clarify
            return {
                "response": (
                    "📚 I'm in **Teaching Mode** and ready to help you study! "
                    "However, I couldn't find a syllabus for that subject in my database.\n\n"
                    "Please ask an Admin to upload the syllabus via the **Admin Panel → Document Uploads**, "
                    "or clarify which subject/unit you'd like to study."
                ),
                "memory": payload.memory
            }
        
        if subject_code: payload.memory["last_subject"] = subject_code
        resp_gen = generate_teaching_response(user_query, syllabus_content, payload.history)
        return {"response": "".join(list(resp_gen)), "memory": payload.memory}

    intent = detect_intent(user_query_norm)
    section_code = extract_section_code(user_query_norm)
    subject_code = extract_subject_or_course(user_query_norm)
    
    all_rows = get_all_teachers()
    candidates = [unpack_teacher_row(r) for r in all_rows]

    if not subject_code:
        subject_code = resolve_subject_name(user_query_norm, candidates)

    if section_code: payload.memory["last_section"] = section_code
    if subject_code: payload.memory["last_subject"] = subject_code

    db_res = ""
    if subject_code:
        matches = [c for c in candidates if (subject_code.upper() in c[3].upper() or subject_code.upper() in c[1].upper())]
        if section_code:
            sec_matches = [m for m in matches if section_code.upper() == m[0].upper()]
            if sec_matches: matches = sec_matches
        if matches:
            t_names = sorted({m[2] for m in matches})
            db_res = f"Teachers for {subject_code}: {', '.join(t_names)}. "
            for m in matches:
                cabin_str = f" (Cabin: {m[4]})" if m[4] else ""
                credit_str = f" [Credits: {m[8]}, L:{m[5]} T:{m[6]} P:{m[7]}]" if m[8] else ""
                db_res += f"{m[2]}{cabin_str} teaches {m[1]} ({m[3]}) in {m[0]}{credit_str}. "
            payload.memory["last_teacher"] = t_names[0]

    if not db_res:
        t_name = resolve_teacher_name(user_query_norm, candidates)
        if t_name:
            t_matches = [m for m in candidates if m[2] == t_name]
            details = []
            for m in t_matches:
                cabin_str = f" (Cabin: {m[4]})" if len(m) > 4 and m[4] else ""
                credit_str = f" [Credits: {m[8]}, L:{m[5]} T:{m[6]} P:{m[7]}]" if len(m) > 8 and m[8] else ""
                details.append(f"{m[2]}{cabin_str} teaches {m[1]} ({m[3]}) in {m[0]}{credit_str}.")
            payload.memory["last_teacher"] = t_name
            db_res = " ".join(details)

    if not db_res and section_code and intent != "timetable":
        sec_matches = [c for c in candidates if c[0].upper() == section_code.upper()]
        if sec_matches:
            details = []
            for m in sec_matches:
                cabin_str = f" [Cabin: {m[4]}]" if len(m) > 4 and m[4] else ""
                details.append(f"- {m[2]} teaches {m[1]} ({m[3]}){cabin_str}")
            db_res = f"Teachers for section {section_code}:\n" + "\n".join(details)
            payload.memory["last_section"] = section_code

    # ── Rating / Review intent: fetch REAL student data from DB ──
    is_rating_query = (
        intent in ("rating", "review", "highest_rating")
        or any(w in user_query_norm for w in ("RATING", "REVIEW", "FEEDBACK", "STARS", "SCORE"))
    )
    if is_rating_query:
        target_teacher = payload.memory.get("last_teacher") or resolve_teacher_name(user_query_norm, candidates)

        if intent == "highest_rating":
            all_names = list({c[2] for c in candidates})
            best_name, best_avg = None, 0
            for name in all_names:
                r = get_teacher_rating(name)
                if r and r.get("total_reviews", 0) > 0:
                    avg = r.get("average_rating", 0)
                    if avg > best_avg:
                        best_avg, best_name = avg, name
            if best_name:
                reviews = get_teacher_reviews(best_name, 5)
                review_lines = "\n".join(
                    [f"  - {rv[0]}/5 stars — \"{rv[1]}\"" for rv in reviews if rv[1]]
                ) or "  - No text reviews."
                ctx = (
                    f"REAL STUDENT DATA — Highest Rated Teacher:\n"
                    f"Teacher: {best_name}\n"
                    f"Average Rating: {best_avg:.1f}/5.0\n"
                    f"Student Reviews:\n{review_lines}"
                )
                resp_gen = generate_rag_response(user_query, "rating", ctx, ctx, payload.history)
                return {"response": "".join(list(resp_gen)), "memory": payload.memory}

        elif target_teacher:
            payload.memory["last_teacher"] = target_teacher
            rating_data = get_teacher_rating(target_teacher)
            reviews = get_teacher_reviews(target_teacher, 10)
            if not rating_data or rating_data.get("total_reviews", 0) == 0:
                return {
                    "response": f"No student ratings have been submitted for **{target_teacher}** yet.",
                    "memory": payload.memory
                }
            avg = rating_data.get("average_rating", 0)
            total = rating_data.get("total_reviews", 0)
            review_lines = "\n".join(
                [f"  - {rv[0]}/5 stars — \"{rv[1]}\"" for rv in reviews if rv[1]]
            ) or "  - No text reviews yet."
            ctx = (
                f"REAL STUDENT DATA for {target_teacher}:\n"
                f"Average Rating: {avg:.1f}/5.0 (from {total} student review{'s' if total != 1 else ''})\n"
                f"Student Reviews:\n{review_lines}"
            )
            resp_gen = generate_rag_response(user_query, "rating", ctx, ctx, payload.history)
            return {"response": "".join(list(resp_gen)), "memory": payload.memory}

    if intent == "timetable" and not db_res:
        sec_key = section_code or payload.memory.get("last_section")
        if not sec_key:
            return {
                "response": (
                    "📅 I'd love to show you the timetable! Could you tell me your **section code**?\n\n"
                    "For example: *'Show timetable for K24KP'* or *'My section is K24CP'*"
                ),
                "memory": payload.memory
            }
        tt = get_timetable(sec_key)
        if tt:
            resp_gen = generate_rag_response(user_query, "timetable", tt, f"Schedule for {sec_key}:", payload.history)
            return {"response": "".join(list(resp_gen)), "memory": payload.memory}
        else:
            return {
                "response": (
                    f"📅 No timetable found for section **{sec_key}**.\n\n"
                    "Please ask an Admin to upload it via **Admin Panel → Document Uploads → Full Timetable Text**."
                ),
                "memory": payload.memory
            }

    if intent == "syllabus":
        sub_name = subject_code or payload.memory.get("last_subject")
        if not sub_name:
            return {
                "response": (
                    "📘 I can look up the syllabus for you! Which **subject** are you asking about?\n\n"
                    "For example: *'Syllabus of JAVA'* or *'What topics are in CSE211?'*"
                ),
                "memory": payload.memory
            }
        syll = get_syllabus(sub_name)
        if syll:
            resp_gen = generate_rag_response(user_query, "syllabus", syll, f"Syllabus for {sub_name}:", payload.history)
            return {"response": "".join(list(resp_gen)), "memory": payload.memory}
        else:
            return {
                "response": (
                    f"📘 No syllabus found for **{sub_name}** in my database.\n\n"
                    "Please ask an Admin to upload it via **Admin Panel → Document Uploads → Subject Syllabus**.\n"
                    "Once uploaded, I'll be able to answer syllabus and teaching questions for this subject! 🎓"
                ),
                "memory": payload.memory
            }

    if db_res:
        resp_gen = generate_rag_response(user_query, intent, db_res, db_res, payload.history)
        return {"response": "".join(list(resp_gen)), "memory": payload.memory}

    resp_gen = generate_ollama_fallback(user_query, payload.history, payload.memory)
    return {"response": "".join(list(resp_gen)), "memory": payload.memory}


if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
