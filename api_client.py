import requests
import urllib.parse
from typing import List, Dict, Any
import os

# Use environment variable for the API URL, default to localhost for development
BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8002/api")

def init_db():
    pass # Managed by FastAPI startup

def get_all_teachers():
    try:
        res = requests.get(f"{BASE_URL}/teachers/all", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_teacher_rating(teacher_name: str):
    try:
        name = urllib.parse.quote(teacher_name)
        res = requests.get(f"{BASE_URL}/teachers/{name}/rating", timeout=5)
        return res.json().get("data", {"average_rating": None, "total_reviews": 0}) if res.status_code == 200 else {"average_rating": None, "total_reviews": 0}
    except Exception: return {"average_rating": None, "total_reviews": 0}

def get_teacher_sections(teacher_name: str):
    try:
        name = urllib.parse.quote(teacher_name)
        res = requests.get(f"{BASE_URL}/teachers/{name}/sections", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_teacher_subjects(teacher_name: str):
    try:
        name = urllib.parse.quote(teacher_name)
        res = requests.get(f"{BASE_URL}/teachers/{name}/subjects", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_teachers_by_course_code(code: str):
    try:
        c = urllib.parse.quote(code)
        res = requests.get(f"{BASE_URL}/teachers/course/{c}", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_teachers_by_section(section: str):
    try:
        sec = urllib.parse.quote(section)
        res = requests.get(f"{BASE_URL}/teachers/section/{sec}", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_teachers_by_subject(subject: str):
    try:
        sub = urllib.parse.quote(subject)
        res = requests.get(f"{BASE_URL}/teachers/subject/{sub}", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_subject_by_course_code(code: str):
    try:
        c = urllib.parse.quote(code)
        res = requests.get(f"{BASE_URL}/subject/course/{c}", timeout=5)
        return res.json().get("data") if res.status_code == 200 else None
    except Exception: return None

def search_teachers_full_text(query: str, limit: int = 20):
    try:
        q = urllib.parse.quote(query)
        res = requests.get(f"{BASE_URL}/search?q={q}&limit={limit}", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_teacher_reviews(teacher_name: str, limit: int = 5):
    try:
        name = urllib.parse.quote(teacher_name)
        res = requests.get(f"{BASE_URL}/teachers/{name}/reviews?limit={limit}", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def add_teacher(section: str, subject: str, course_code: str, teacher: str, cabin: str="", lectures: int=0, tutorials: int=0, practicals: int=0, credits: int=0):
    res = requests.post(f"{BASE_URL}/teachers", json={
        "section": section, "subject": subject, "course_code": course_code, "teacher": teacher,
        "cabin": cabin, "lectures": lectures, "tutorials": tutorials, "practicals": practicals, "credits": credits
    }, timeout=5)
    if res.status_code != 200:
        raise Exception("Failed to add teacher to API")

def bulk_add_teachers(teacher_list: List[Dict[str, Any]]):
    res = requests.post(f"{BASE_URL}/teachers/bulk", json=teacher_list, timeout=10)
    if res.status_code != 200:
        raise Exception(f"Bulk add failed: {res.text}")
    return res.json().get("added_count", 0)

def update_teacher(old_sec: str, old_subj: str, old_teacher: str, new_sec: str, new_subj: str, new_code: str, new_teacher: str, cabin: str="", lectures: int=0, tutorials: int=0, practicals: int=0, credits: int=0):
    res = requests.put(f"{BASE_URL}/teachers", json={
        "old_section": old_sec, "old_subject": old_subj, "old_teacher": old_teacher,
        "new_section": new_sec, "new_subject": new_subj, "new_course_code": new_code, "new_teacher": new_teacher,
        "cabin": cabin, "lectures": lectures, "tutorials": tutorials, "practicals": practicals, "credits": credits
    }, timeout=5)
    if res.status_code != 200:
        err = res.json().get("detail", "Failed to update teacher via API") if res.content else "Failed to update teacher via API"
        raise Exception(err)

def remove_teacher(section: str, subject: str, teacher: str):
    res = requests.delete(f"{BASE_URL}/teachers", json={
        "section": section, "subject": subject, "teacher": teacher
    }, timeout=5)
    if res.status_code != 200:
        err = res.json().get("detail", "Failed to remove teacher from API") if res.content else "Failed to remove teacher from API"
        raise Exception(err)


def add_review(section: str, subject: str, teacher: str, rating: int, review_text: str=""):
    res = requests.post(f"{BASE_URL}/reviews", json={
        "section": section, "subject": subject, "teacher": teacher, "rating": rating, "review_text": review_text
    }, timeout=5)
    if res.status_code != 200:
        raise Exception("Failed to add review to API")

def semantic_search_reviews(query: str, limit: int = 5):
    try:
        q = urllib.parse.quote(query)
        res = requests.get(f"{BASE_URL}/reviews/semantic_search?q={q}&limit={limit}", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_all_reviews():
    try:
        res = requests.get(f"{BASE_URL}/reviews/all", timeout=5)
        return res.json().get("data", []) if res.status_code == 200 else []
    except Exception: return []

def get_timetable(section: str):
    try:
        sec = urllib.parse.quote(section)
        res = requests.get(f"{BASE_URL}/timetables/{sec}", timeout=5)
        return res.json().get("data") if res.status_code == 200 else None
    except Exception: return None

def add_timetable(section: str, content: str):
    res = requests.post(f"{BASE_URL}/timetables", json={"section": section, "content": content}, timeout=15)
    if res.status_code != 200:
        err = res.json().get("detail", "Failed to add timetable to API") if res.content else "Failed to add timetable to API"
        raise Exception(err)

def get_syllabus(subject: str):
    try:
        sub = urllib.parse.quote(subject)
        res = requests.get(f"{BASE_URL}/syllabi/{sub}", timeout=5)
        return res.json().get("data") if res.status_code == 200 else None
    except Exception: return None

def add_syllabus(subject: str, content: str):
    res = requests.post(f"{BASE_URL}/syllabi", json={"subject": subject, "content": content}, timeout=15)
    if res.status_code != 200:
        err = res.json().get("detail", "Failed to add syllabus to API") if res.content else "Failed to add syllabus to API"
        raise Exception(err)

def extract_teachers_ai(text: str):
    res = requests.post(f"{BASE_URL}/teachers/extract", json={"text": text}, timeout=45)
    if res.status_code != 200:
        raise Exception(f"Extraction failed: {res.text}")
    return res.json().get("data", [])

def extract_teachers_from_image(image_b64: str, mime_type: str = "image/jpeg"):
    res = requests.post(f"{BASE_URL}/teachers/extract_image", json={"image_b64": image_b64, "mime_type": mime_type}, timeout=60)
    if res.status_code != 200:
        raise Exception(f"Image Extraction failed: {res.text}")
    return res.json().get("data", [])

def extract_raw_text_from_image(image_b64: str, mime_type: str = "image/jpeg"):
    res = requests.post(f"{BASE_URL}/extract_raw_text_from_image", json={"image_b64": image_b64, "mime_type": mime_type}, timeout=60)
    if res.status_code != 200:
        raise Exception(f"Image Raw Text Extraction failed: {res.text}")
    return res.json().get("data", "")
