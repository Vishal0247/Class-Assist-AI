import streamlit as st
import pandas as pd
import altair as alt
import os
import re
import time
import pypdf
from dotenv import load_dotenv

load_dotenv()
from api_client import (
    add_review,
    add_teacher as db_add_teacher,
    get_all_teachers,
    get_all_reviews,
    get_teacher_rating,
    get_teacher_reviews,
    get_teacher_sections,
    get_teacher_subjects,
    get_teachers_by_course_code,
    get_teachers_by_section,
    get_teachers_by_subject,
    get_subject_by_course_code,
    get_syllabus,
    add_timetable,
    add_syllabus,
    init_db,
    search_teachers_full_text,
)
from rapidfuzz import fuzz
import logging

from utils import (
    normalize,
    contains_pronoun,
    extract_section_code,
    extract_subject_or_course,
    detect_intent,
    generate_smalltalk_response,
    rewrite_query
)
from llm import generate_rag_response, generate_ollama_fallback

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cache all DB read operations to improve performance
get_all_teachers = st.cache_data(ttl=300)(get_all_teachers)
get_teacher_rating = st.cache_data(ttl=300)(get_teacher_rating)
get_teacher_sections = st.cache_data(ttl=300)(get_teacher_sections)
get_teacher_subjects = st.cache_data(ttl=300)(get_teacher_subjects)
get_teachers_by_course_code = st.cache_data(ttl=300)(get_teachers_by_course_code)
get_teachers_by_section = st.cache_data(ttl=300)(get_teachers_by_section)
get_teachers_by_subject = st.cache_data(ttl=300)(get_teachers_by_subject)
get_subject_by_course_code = st.cache_data(ttl=300)(get_subject_by_course_code)
get_syllabus = st.cache_data(ttl=300)(get_syllabus)
search_teachers_full_text = st.cache_data(ttl=300)(search_teachers_full_text)

st.set_page_config(
    page_title="AI College Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

def load_css_file(css_path: str = "sidebar/Style.css") -> None:
    try:
        if os.path.exists(css_path):
            with open(css_path, "r", encoding="utf-8") as css_file:
                st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)
    except OSError:
        pass

load_css_file()

def unpack_teacher_row(row):
    """Return (section, subject, teacher, course_code, cabin, lectures, tutorials, practicals, credits)."""
    # get_all_teachers returns 9 columns now: section, subject, teacher, course_code, cabin, lectures, tutorials, practicals, credits
    if len(row) == 9: return row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8]
    if len(row) >= 5: return row[0], row[1], row[2], row[3], row[4], 0, 0, 0, 0
    if len(row) >= 4: return row[0], row[1], row[2], row[3], "", 0, 0, 0, 0
    if len(row) >= 3: return row[0], row[1], row[2], "", "", 0, 0, 0, 0
    return "", "", "", "", "", 0, 0, 0, 0

# Sidebar
st.sidebar.markdown("""
<div class="sidebar-logo">
  <div class="sidebar-logo-inner">
    <div class="sidebar-logo-icon">🎓</div>
    <div>
      <div class="sidebar-logo-text">AI College</div>
      <div class="sidebar-logo-sub">Assistant</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

menu = st.sidebar.radio("Navigation", options=["💬 Chat Assistant", "🔐 Admin Panel"])

if "chat_history" not in st.session_state: st.session_state.chat_history = []
if "admin_logged_in" not in st.session_state: st.session_state.admin_logged_in = False
if "memory" not in st.session_state: st.session_state.memory = {"last_section":None, "last_subject":None, "last_teacher":None}
if "extracted_teachers" not in st.session_state: st.session_state.extracted_teachers = []
if "extraction_section" not in st.session_state: st.session_state.extraction_section = ""

def update_memory(section=None, subject=None, teacher=None):
    if section: st.session_state.memory["last_section"] = section
    if subject: st.session_state.memory["last_subject"] = subject
    if teacher: st.session_state.memory["last_teacher"] = teacher

# Handlers
def add_teacher_handler():
    s, sub, c, t = st.session_state.get("section_input",""), st.session_state.get("subject_input",""), st.session_state.get("course_code_input",""), st.session_state.get("teacher_input","")
    cabin = st.session_state.get("cabin_input","")
    if s and sub and t:
        try:
            from api_client import add_teacher
            add_teacher(s, sub, c, t, cabin=cabin)
            st.cache_data.clear()
            st.success("Data Added Successfully ✅")
        except Exception as e: st.error(str(e))

def bulk_add_handler():
    section = st.session_state.get("bulk_section_input", "").strip().upper()
    bulk_data = st.session_state.get("bulk_text_area", "").strip()
    if section and bulk_data:
        teacher_list = []
        for line in bulk_data.split("\n"):
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 2:
                teacher_list.append({"section": section, "subject": parts[1], "teacher": parts[0], "course_code": parts[2] if len(parts)>2 else ""})
        if teacher_list:
            from api_client import bulk_add_teachers
            bulk_add_teachers(teacher_list)
            st.cache_data.clear()
            st.success(f"Successfully added {len(teacher_list)} teacher entries! ✅")

def edit_teacher_handler():
    old_sec = st.session_state.get("old_section_input", "")
    old_sub = st.session_state.get("old_subject_input", "")
    old_t = st.session_state.get("old_teacher_input", "")
    new_sec = st.session_state.get("new_section_input", "")
    new_sub = st.session_state.get("new_subject_input", "")
    new_c = st.session_state.get("new_course_code_input", "")
    new_t = st.session_state.get("new_teacher_input", "")
    new_cabin = st.session_state.get("new_cabin_input", "")
    
    if old_sec and old_sub and old_t and new_sec and new_sub and new_t:
        try:
            from api_client import update_teacher
            update_teacher(old_sec, old_sub, old_t, new_sec, new_sub, new_c, new_t, cabin=new_cabin)
            st.cache_data.clear()
            st.success("Entry Updated Successfully ✅")
        except Exception as e: st.error(str(e))

def remove_teacher_handler():
    sec = st.session_state.get("rem_section_input", "")
    sub = st.session_state.get("rem_subject_input", "")
    t = st.session_state.get("rem_teacher_input", "")
    if sec and sub and t:
        try:
            from api_client import remove_teacher
            remove_teacher(sec, sub, t)
            st.cache_data.clear()
            st.success("Entry Removed Successfully ✅")
        except Exception as e: st.error(str(e))

# Logic
def resolve_teacher_name(user_query_norm, candidates):
    teacher_names = sorted({row[2] for row in candidates if len(row) >= 3})
    if not teacher_names: return None
    best_teacher, best_score = None, 0
    for t_name in teacher_names:
        score = fuzz.partial_ratio(normalize(t_name), user_query_norm)
        if score > best_score: best_score, best_teacher = score, t_name
    return best_teacher if best_score >= 85 else None

def resolve_subject_name(user_query_norm, candidates):
    subject_names = {row[1] for row in candidates if len(row) >= 2 and row[1]}
    if not subject_names: return None
    
    # 1. Exact substring match (longest first to avoid partial overlap)
    sorted_subjects = sorted(list(subject_names), key=len, reverse=True)
    for s_name in sorted_subjects:
        norm_s = normalize(s_name)
        if norm_s and norm_s in user_query_norm:
            return s_name
            
    # 2. Token overlap match (e.g. "java" -> "PROGRAMMING IN JAVA")
    exclude = {'IN', 'AND', 'OF', 'THE', 'FOR', 'TO', 'A', 'AN', 'ESSENTIALS', 'INTRODUCTION', 'BASIC', 'BASICS', 'ADVANCED', 'LABORATORY', 'LAB', 'I', 'II', 'III'}
    best_subject, best_ratio = None, 0
    
    for s_name in sorted_subjects:
        s_tokens = set(normalize(s_name).split()) - exclude
        if not s_tokens: continue
        q_tokens = set(user_query_norm.split())
        
        # We also allow fuzzy matching on individual tokens (e.g., SYSTEM vs SYSTEMS)
        overlap_count = 0
        for s_tok in s_tokens:
            if s_tok in q_tokens:
                overlap_count += 1
            else:
                # Slight fuzzy tolerance for plurals/typos
                for q_tok in q_tokens:
                    if fuzz.ratio(s_tok, q_tok) >= 85:
                        overlap_count += 1
                        break
                        
        ratio = overlap_count / len(s_tokens)
        if ratio > best_ratio:
            best_ratio = ratio
            best_subject = s_name
            
    return best_subject if best_ratio >= 0.5 else None

def stream_chatbot_response(raw_query, generator_or_string):
    import types
    st.session_state.chat_history.append(("You", raw_query))
    placeholder = st.empty()
    full_text = ""
    if isinstance(generator_or_string, types.GeneratorType):
        for chunk in generator_or_string:
            full_text += chunk
            placeholder.markdown(f'<div class="bot-row"><div class="bot-bubble-label">AI Assistant</div><div class="bot-bubble">\n\n{full_text}▌\n\n</div></div>', unsafe_allow_html=True)
            time.sleep(0.01)
    else:
        full_text = generator_or_string
    placeholder.markdown(f'<div class="bot-row"><div class="bot-bubble-label">AI Assistant</div><div class="bot-bubble">\n\n{full_text}\n\n</div></div>', unsafe_allow_html=True)
    st.session_state.chat_history.append(("Bot", full_text))
    st.session_state.chat_input = ""

def submit_chat():
    raw_query = st.session_state.get("chat_input", "").strip()
    if not raw_query: return
    
    user_query = rewrite_query(raw_query, st.session_state.memory)
    user_query_norm = normalize(user_query)
    
    # 1. Handle Smalltalk
    smalltalk = generate_smalltalk_response(user_query_norm)
    if smalltalk:
        st.session_state.chat_history.append(("You", raw_query))
        st.session_state.chat_history.append(("Bot", smalltalk))
        st.session_state.chat_input = ""
        return

    # 2. Extract context
    intent = detect_intent(user_query_norm)
    section_code = extract_section_code(user_query_norm)
    subject_code = extract_subject_or_course(user_query_norm)
    
    all_rows = get_all_teachers()
    candidates = [unpack_teacher_row(r) for r in all_rows]

    # Try resolving a full subject name if no explicit course code was matched
    if not subject_code:
        subject_code = resolve_subject_name(user_query_norm, candidates)

    update_memory(section=section_code, subject=subject_code)

    # 3. Check for specific Course Code or Subject matches first
    db_res = ""
    # Look for teachers teaching a specific course code (e.g., INT438)
    if subject_code:
        matches = [c for c in candidates if (subject_code.upper() in c[3].upper() or subject_code.upper() in c[1].upper())]
        if section_code: # Further filter by section if provided
            sec_matches = [m for m in matches if section_code.upper() == m[0].upper()]
            if sec_matches: matches = sec_matches
        
        if matches:
            t_names = sorted({m[2] for m in matches})
            db_res = f"Teachers for {subject_code}: {', '.join(t_names)}. "
            for m in matches:
                cabin_str = f" (Cabin: {m[4]})" if m[4] else ""
                credit_str = f" [Credits: {m[8]}, L:{m[5]} T:{m[6]} P:{m[7]}]" if m[8] else ""
                db_res += f"{m[2]}{cabin_str} teaches {m[1]} ({m[3]}) in {m[0]}{credit_str}. "
            update_memory(teacher=t_names[0])

    # 4. If no course match, try fuzzy matching teacher names
    if not db_res:
        t_name = resolve_teacher_name(user_query_norm, candidates)
        if t_name:
            t_matches = [m for m in candidates if m[2] == t_name]
            details = []
            for m in t_matches:
                cabin_str = f" (Cabin: {m[4]})" if len(m) > 4 and m[4] else ""
                credit_str = f" [Credits: {m[8]}, L:{m[5]} T:{m[6]} P:{m[7]}]" if len(m) > 8 and m[8] else ""
                details.append(f"{m[2]}{cabin_str} teaches {m[1]} ({m[3]}) in {m[0]}{credit_str}.")
            update_memory(teacher=t_name)
            db_res = " ".join(details)

    # 4.5. If no teacher match, but a section is specified, list all teachers in that section
    if not db_res and section_code and intent != "timetable":
        sec_matches = [c for c in candidates if c[0].upper() == section_code.upper()]
        if sec_matches:
            details = []
            for m in sec_matches:
                cabin_str = f" [Cabin: {m[4]}]" if len(m) > 4 and m[4] else ""
                details.append(f"- {m[2]} teaches {m[1]} ({m[3]}){cabin_str}")
            db_res = f"Teachers for section {section_code}:\n" + "\n".join(details)
            update_memory(section=section_code)

    # 5. Handle Timetable separately if no teacher match yet
    if intent == "timetable" and not db_res:
        from api_client import get_timetable
        tt = get_timetable(section_code or st.session_state.memory.get("last_section"))
        if tt:
            resp = generate_rag_response(user_query, "timetable", tt, f"Schedule for {section_code or 'section'}:", st.session_state.chat_history)
            return stream_chatbot_response(raw_query, resp)

    # 5.5. Handle Syllabus
    if intent == "syllabus":
        sub_name = subject_code or st.session_state.memory.get("last_subject")
        if sub_name:
            syll = get_syllabus(sub_name)
            if syll:
                resp = generate_rag_response(user_query, "syllabus", syll, f"Syllabus for {sub_name}:", st.session_state.chat_history)
                return stream_chatbot_response(raw_query, resp)

    # 6. Final Retrieval & AI Response
    if db_res:
        resp = generate_rag_response(user_query, intent, db_res, db_res, st.session_state.chat_history)
        return stream_chatbot_response(raw_query, resp)
    
    # 7. Fallback to general AI
    resp = generate_ollama_fallback(user_query, st.session_state.chat_history, st.session_state.memory)
    stream_chatbot_response(raw_query, resp)

# Admin Panel
if menu == "🔐 Admin Panel":
    st.markdown('<div class="top-nav-bar"><div class="top-nav-page-title">🔐 Admin Panel</div></div>', unsafe_allow_html=True)
    if not st.session_state.admin_logged_in:
        with st.form("login"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.form_submit_button("Login"):
                if u == os.getenv("ADMIN_USER","admin") and p == os.getenv("ADMIN_PASS","admin123"):
                    st.session_state.admin_logged_in = True
                    st.rerun()
                else: st.error("Invalid")
    else:
        tab_manage, tab_upload = st.tabs(["📝 Manage Entries", "📤 Document Uploads"])
        with tab_manage:
            col_form, col_info = st.columns([1.2, 1])
            with col_form:
                action = st.radio("Action", ["Add Entry", "Bulk Add", "Edit Entry", "Remove Entry"], horizontal=True)
                st.markdown('<div class="section-card">', unsafe_allow_html=True)
                if action == "Add Entry":
                    st.text_input("Section Name", key="section_input")
                    st.text_input("Subject Name", key="subject_input")
                    st.text_input("Course Code", key="course_code_input")
                    st.text_input("Teacher Name", key="teacher_input")
                    st.text_input("Cabin Number", key="cabin_input")
                    st.button("➕ Add Entry", on_click=add_teacher_handler)
                elif action == "Bulk Add":
                    st.text_input("Common Section", key="bulk_section_input")
                    st.text_area("Teacher Data", key="bulk_text_area", placeholder="Name | Subject | Code")
                    st.button("📦 Process & Bulk Add", on_click=bulk_add_handler)
                elif action == "Edit Entry":
                    st.markdown("**1. Identify Existing Entry**")
                    st.text_input("Old Section Name", key="old_section_input")
                    st.text_input("Old Subject Name", key="old_subject_input")
                    st.text_input("Old Teacher Name", key="old_teacher_input")
                    st.markdown("**2. Enter New Details**")
                    st.text_input("New Section Name", key="new_section_input")
                    st.text_input("New Subject Name", key="new_subject_input")
                    st.text_input("New Course Code", key="new_course_code_input")
                    st.text_input("New Teacher Name", key="new_teacher_input")
                    st.text_input("New Cabin Number", key="new_cabin_input")
                    st.button("✏️ Update Entry", on_click=edit_teacher_handler)
                elif action == "Remove Entry":
                    st.markdown("**Identify Entry to Remove**")
                    st.text_input("Section Name", key="rem_section_input")
                    st.text_input("Subject Name", key="rem_subject_input")
                    st.text_input("Teacher Name", key="rem_teacher_input")
                    st.button("🗑️ Remove Entry", on_click=remove_teacher_handler)
                st.markdown('</div>', unsafe_allow_html=True)
            with col_info:
                st.markdown('<div class="section-card">', unsafe_allow_html=True)
                st.markdown("#### Current Entries")
                rows = get_all_teachers()
                for r in rows[:10]:
                    sec, subj, tname, code, cabin, lec, tut, prac, cred = unpack_teacher_row(r)
                    st.markdown(f"**{tname}** ({subj} - {sec})")
                st.markdown('</div>', unsafe_allow_html=True)
        with tab_upload:
            st.markdown('<div class="section-card">', unsafe_allow_html=True)
            sub_action = st.radio("Upload Type", ["Teacher Extraction", "Full Timetable Text", "Subject Syllabus"], horizontal=True)
            
            if sub_action == "Teacher Extraction":
                st.markdown("#### 🤖 AI Schedule Parser (Auto-fill DB)")
                up_sec = st.text_input("Target Section (Optional for images)", key="up_sec")
                f = st.file_uploader("Upload PDF or Image", type=["pdf", "png", "jpg", "jpeg"], key="teacher_upload")
                if st.button("🚀 Analyze & Extract"):
                    if f:
                        if f.name.lower().endswith('.pdf'):
                            reader = pypdf.PdfReader(f)
                            txt = "".join([p.extract_text() for p in reader.pages if p.extract_text()])
                            if not txt.strip(): st.error("🚫 PDF is image-based. Please upload as an image instead.")
                            else:
                                try:
                                    from api_client import extract_teachers_ai
                                    res = extract_teachers_ai(txt)
                                    st.session_state.extracted_teachers = res
                                    st.session_state.extraction_section = up_sec
                                    st.success(f"Found {len(res)} mappings!")
                                except Exception as e:
                                    st.error(f"Error extracting from PDF: {str(e)}")
                        else:
                            try:
                                import base64
                                b64_image = base64.b64encode(f.getvalue()).decode("utf-8")
                                mime_type = "image/jpeg"
                                if f.name.lower().endswith('.png'):
                                    mime_type = "image/png"
                                from api_client import extract_teachers_from_image
                                with st.spinner("Extracting from image (this may take up to 30 seconds)..."):
                                    res = extract_teachers_from_image(b64_image, mime_type)
                                st.session_state.extracted_teachers = res
                                st.session_state.extraction_section = up_sec
                                st.success(f"Found {len(res)} mappings from image!")
                            except Exception as e:
                                st.error(f"Error extracting from image: {str(e)}")
                if st.session_state.extracted_teachers:
                    st.table(st.session_state.extracted_teachers)
                    if st.button("💾 Confirm & Save"):
                        from api_client import bulk_add_teachers
                        bulk_add_teachers([{"section": st.session_state.extraction_section, **r} for r in st.session_state.extracted_teachers])
                        st.cache_data.clear()
                        st.success("Saved! ✅")
                        st.session_state.extracted_teachers = []

            elif sub_action == "Full Timetable Text":
                st.markdown("#### 📅 Upload Full Timetable Document")
                st.info("This will save the entire text for RAG-based schedule lookups.")
                target_sec = st.text_input("Section Name (e.g., K24KP)", key="tt_sec")
                tt_file = st.file_uploader("Upload Timetable PDF or Image", type=["pdf", "png", "jpg", "jpeg"], key="tt_upload")
                if st.button("💾 Save Timetable"):
                    if target_sec and tt_file:
                        if tt_file.name.lower().endswith('.pdf'):
                            reader = pypdf.PdfReader(tt_file)
                            txt = "".join([p.extract_text() for p in reader.pages if p.extract_text()])
                            from llm import format_timetable_text
                            with st.spinner("Structuring timetable data..."):
                                txt = format_timetable_text(txt)
                        else:
                            import base64
                            b64_image = base64.b64encode(tt_file.getvalue()).decode("utf-8")
                            mime_type = "image/jpeg"
                            if tt_file.name.lower().endswith('.png'):
                                mime_type = "image/png"
                            from api_client import extract_raw_text_from_image
                            with st.spinner("Extracting text from image via AI..."):
                                txt = extract_raw_text_from_image(b64_image, mime_type)

                        if txt.strip():
                            try:
                                add_timetable(target_sec, txt)
                                st.success(f"Full Timetable saved for {target_sec}! ✅")
                            except Exception as e:
                                st.error(str(e))
                        else:
                            st.error("Could not extract text from document.")
                    else:
                        st.warning("Please provide Section Name and Document.")

            elif sub_action == "Subject Syllabus":
                st.markdown("#### 📘 Upload Subject Syllabus")
                st.info("This will save the syllabus content for topic and exam queries.")
                target_sub = st.text_input("Subject Name (e.g., JAVA)", key="syl_sub")
                syl_file = st.file_uploader("Upload Syllabus PDF or Image", type=["pdf", "png", "jpg", "jpeg"], key="syl_upload")
                if st.button("💾 Save Syllabus"):
                    if target_sub and syl_file:
                        if syl_file.name.lower().endswith('.pdf'):
                            reader = pypdf.PdfReader(syl_file)
                            txt = "".join([p.extract_text() for p in reader.pages if p.extract_text()])
                        else:
                            import base64
                            b64_image = base64.b64encode(syl_file.getvalue()).decode("utf-8")
                            mime_type = "image/jpeg"
                            if syl_file.name.lower().endswith('.png'):
                                mime_type = "image/png"
                            from api_client import extract_raw_text_from_image
                            with st.spinner("Extracting text from image via AI..."):
                                txt = extract_raw_text_from_image(b64_image, mime_type)

                        if txt.strip():
                            try:
                                add_syllabus(target_sub, txt)
                                st.success(f"Syllabus saved for {target_sub}! ✅")
                            except Exception as e:
                                st.error(str(e))
                        else:
                            st.error("Could not extract text from document.")
                    else:
                        st.warning("Please provide Subject Name and Document.")
            
            st.markdown('</div>', unsafe_allow_html=True)

        if st.sidebar.button("Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()

# Chat UI
if menu == "💬 Chat Assistant":
    st.markdown('<div class="top-nav-bar"><div class="top-nav-page-title">💬 Chat Assistant</div></div>', unsafe_allow_html=True)
    for s, m in st.session_state.chat_history:
        if s == "You": st.markdown(f'<div class="user-row"><div class="user-bubble">{m}</div></div>', unsafe_allow_html=True)
        else: st.markdown(f'<div class="bot-row"><div class="bot-bubble">{m}</div></div>', unsafe_allow_html=True)
    
    inp = st.chat_input("Ask anything...")
    if inp:
        st.session_state.chat_input = inp
        submit_chat()
        st.rerun()
