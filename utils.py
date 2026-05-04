import re

def normalize(text: str) -> str:
    # Normalize for more reliable fuzzy matching.
    cleaned = re.sub(r"[^A-Z0-9\s]", " ", text.upper())
    return re.sub(r"\s+", " ", cleaned).strip()

def rewrite_query(query: str, memory: dict) -> str:
    q_lower = query.lower()
    if "this section" in q_lower and memory.get("last_section"):
        return f"Give full details about section {memory['last_section']}"
    if "this subject" in q_lower and memory.get("last_subject"):
        return f"Give full details about subject {memory['last_subject']}"
    if ("he" in q_lower.split() or "she" in q_lower.split() or "this teacher" in q_lower) and memory.get("last_teacher"):
        return f"Give full details about teacher {memory['last_teacher']}"
    return query

def contains_pronoun(query: str) -> bool:
    pronouns = {"HE", "SHE", "HIM", "HER", "HIS", "THEY", "THEM", "THEIR", "WHO"}
    return bool(pronouns & set(query.split()))

def unpack_teacher_row(row):
    """Return (section, subject, teacher, course_code, cabin, lectures, tutorials, practicals, credits)."""
    if len(row) == 9: return row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8]
    if len(row) >= 5: return row[0], row[1], row[2], row[3], row[4], 0, 0, 0, 0
    if len(row) >= 4: return row[0], row[1], row[2], row[3], "", 0, 0, 0, 0
    if len(row) >= 3: return row[0], row[1], row[2], "", "", 0, 0, 0, 0
    return "", "", "", "", "", 0, 0, 0, 0

def resolve_teacher_name(user_query_norm, candidates):
    from rapidfuzz import fuzz
    teacher_names = sorted({row[2] for row in candidates if len(row) >= 3})
    if not teacher_names: return None
    best_teacher, best_score = None, 0
    for t_name in teacher_names:
        score = fuzz.partial_ratio(normalize(t_name), user_query_norm)
        if score > best_score: best_score, best_teacher = score, t_name
    return best_teacher if best_score >= 85 else None

def resolve_subject_name(user_query_norm, candidates):
    from rapidfuzz import fuzz
    subject_names = {row[1] for row in candidates if len(row) >= 2 and row[1]}
    if not subject_names: return None
    
    sorted_subjects = sorted(list(subject_names), key=len, reverse=True)
    for s_name in sorted_subjects:
        norm_s = normalize(s_name)
        if norm_s and norm_s in user_query_norm:
            return s_name
            
    exclude = {'IN', 'AND', 'OF', 'THE', 'FOR', 'TO', 'A', 'AN', 'ESSENTIALS', 'INTRODUCTION', 'BASIC', 'BASICS', 'ADVANCED', 'LABORATORY', 'LAB', 'I', 'II', 'III'}
    best_subject, best_ratio = None, 0
    
    for s_name in sorted_subjects:
        s_tokens = set(normalize(s_name).split()) - exclude
        if not s_tokens: continue
        q_tokens = set(user_query_norm.split())
        
        overlap_count = 0
        for s_tok in s_tokens:
            if s_tok in q_tokens:
                overlap_count += 1
            else:
                for q_tok in q_tokens:
                    if fuzz.ratio(s_tok, q_tok) >= 85:
                        overlap_count += 1
                        break
                        
        ratio = overlap_count / len(s_tokens)
        if ratio > best_ratio:
            best_ratio = ratio
            best_subject = s_name
            
    return best_subject if best_ratio >= 0.5 else None

def extract_section_code(user_query_norm: str) -> str | None:
    """Extract section codes like K24KP, K24CP, 324KP, etc. from query"""
    tokens = user_query_norm.split()
    for token in tokens:
        if re.match(r'^[A-Z0-9]\d{2}[A-Z]{2}$', token):
            return token
    return None

def extract_subject_or_course(user_query_norm: str) -> str | None:
    """Extract subject codes like INT428, CSE211, AI, etc. from query"""
    exclude_words = {
        "WHICH", "WHO", "WHAT", "WHERE", "WHEN", "WHY", "HOW",
        "TEACHER", "TEACHERS", "TEACHES", "TEACH", "TEACHING",
        "IS", "ARE", "AM", "BE", "BEEN", "BEING", "OF", "MY", "ITS",
        "THE", "AND", "OR", "IN", "ON", "AT", "BY", "FOR", "TO",
        "THIS", "THAT", "THESE", "THOSE", "WITH", "FROM", "GET",
        "YEPP", "YEAH", "YEP", "YES", "NO", "NOT", "DONT", "DOESNT",
        "HE", "SHE", "HIM", "HER", "THEY", "THEM", "IT",
        "CAN", "UH", "TELL", "ME", "DO", "DOES", "DID", "WOULD", "COULD",
        "A", "ABOUT", "ASK", "PLEASE", "THANKS", "THANK",
        # Common academic words that are NOT subject codes
        "SYLLABUS", "TIMETABLE", "SCHEDULE", "SECTION", "SUBJECT",
        "TEACHER", "FACULTY", "PROFESSOR", "CLASS", "LECTURE",
        "UNIT", "CHAPTER", "TOPIC", "MODULE", "EXAM", "MIDTERM",
    }
    
    tokens = user_query_norm.split()
    
    # PASS 1: Look for proper course codes (letters + digits, e.g. CSE211, INT428)
    # This has highest priority — scan all tokens first
    for token in tokens:
        if token in exclude_words:
            continue
        if re.match(r'^[A-Z]{2,}\d+$', token):
            return token
    
    # PASS 2: Look for short uppercase abbreviations (e.g. AI, CS, IT)
    # Only if no course code was found above
    for token in tokens:
        if token in exclude_words:
            continue
        if re.match(r'^[A-Z]{2,3}$', token):
            return token
    
    return None

def detect_teaching_intent(user_query_norm: str) -> bool:
    """Returns True if the user wants to study/learn/understand a unit or chapter."""
    TEACH_TRIGGERS = {
        "STUDY", "LEARN", "EXPLAIN", "TEACH", "UNDERSTAND", "SUMMARIZE",
        "SUMMARY", "DESCRIBE", "TELL", "WHAT", "NOTES", "CONCEPT",
        "CHAPTER", "UNIT", "TOPIC", "MODULE", "SYLLABUS"
    }
    TEACH_PHRASES = [
        "TEACH ME", "EXPLAIN UNIT", "EXPLAIN CHAPTER", "EXPLAIN TOPIC",
        "HELP ME STUDY", "HELP ME UNDERSTAND", "WHAT IS UNIT", "WHAT IS CHAPTER",
        "STUDY UNIT", "LEARN UNIT", "LEARN CHAPTER", "STUDY CHAPTER",
        "TELL ME ABOUT UNIT", "TELL ME ABOUT CHAPTER", "NOTES FOR",
        "GIVE NOTES", "TOPIC NOTES", "UNIT NOTES", "CHAPTER NOTES"
    ]
    tokens = set(user_query_norm.split())
    # Check for exact phrase triggers first
    for phrase in TEACH_PHRASES:
        if phrase in user_query_norm:
            return True
    # Check: must have a study-like trigger AND a unit/chapter/topic keyword
    has_action = bool(tokens & {"STUDY", "LEARN", "EXPLAIN", "TEACH", "UNDERSTAND", "SUMMARIZE", "DESCRIBE"})
    has_subject = bool(tokens & {"UNIT", "CHAPTER", "TOPIC", "MODULE"})
    return has_action and has_subject


def detect_intent(user_query_norm: str) -> str:
    tokens = set(user_query_norm.split())

    if (
        tokens & {"BEST", "TOP", "HIGHEST"}
        and tokens & {"TEACHER", "FACULTY", "PROFESSOR", "RATING", "RATED", "RATE", "SCORE"}
    ):
        return "highest_rating"

    if re.search(r"HIGHEST\s+RAT(ED|ING)|BEST\s+TEACHER|TOP\s+TEACHER", user_query_norm):
        return "highest_rating"

    if tokens & {"RATING", "RATE", "SCORE", "STARS"}:
        return "rating"
    if tokens & {"REVIEW", "REVIEWS", "FEEDBACK", "STRICT", "GOOD", "BAD", "BEHAVIOR", "TEACHING"}:
        return "review"
        
    if tokens & {"TIMETABLE", "TIME", "TIMING", "TIMINGS", "SCHEDULE", "SECHDULE", "SHEDULE", "SCHEDUL", "ROOM", "ROOMS", "WHEN",
                   "CLASSES", "LECTURES", "PERIOD", "PERIODS", "SLOT", "SLOTS"}:
        return "timetable"
    # "class/classes" with a section code pattern → timetable (e.g. "what classes does K24KP have")
    if tokens & {"CLASS"} and re.search(r'\b[A-Z0-9]\d{2}[A-Z]{2}\b', user_query_norm):
        return "timetable"
    if tokens & {"SYLLABUS", "TOPIC", "TOPICS", "MODULE", "MODULES", "UNIT", "UNITS", "COVER", "LEARN", "MIDTERM", "EXAM"}:
        return "syllabus"

    if tokens & {"SECTION", "BATCH"}:
        return "section"
    # Only map "CLASS" to section intent when there's no section code (avoids stealing timetable queries)
    if tokens & {"CLASS"} and not re.search(r'\b[A-Z0-9]\d{2}[A-Z]{2}\b', user_query_norm):
        return "section"
    if tokens & {"SUBJECT", "HANDLE", "HANDLES", "TEACH", "TEACHES"}:
        return "subject"
    return "general"

from datetime import datetime

def generate_smalltalk_response(user_query_norm: str) -> str | None:
    tokens = set(user_query_norm.split())

    if any(token.startswith(("HI", "HEL", "HEY", "HWY", "HLO", "HALO")) for token in tokens):
        return "Hey! Ask me about any teacher, section, subject, rating, or feedback."

    if {"THANK", "THANKS", "THX"} & tokens:
        return "You're welcome!"

    if {"HELP", "SUPPORT", "ASSIST"} & tokens:
        return (
            "You can ask things like: 'Which section does Surbhi teach?', "
            "'What subject does she handle?', or 'Any reviews for her?'"
        )

    if {"TODAY", "DATE", "DAY"} & tokens or "CURRENT TIME" in user_query_norm:
        now = datetime.now()
        return now.strftime("Today is %B %d, %Y. The time is %I:%M %p.")

    if {"BYE", "GOODBYE", "LATER"} & tokens:
        return "Bye! Come back anytime."

    return None
