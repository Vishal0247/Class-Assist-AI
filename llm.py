import os
import json
import requests
import logging

logger = logging.getLogger(__name__)

import re

def clean_context(context: str) -> str:
    # Simple fixes for squashed timestamps and rooms
    context = re.sub(r'(\d{2}:\d{2}):(\d{2}-\w{3,4})', r'\1 \2 ', context)
    # Remove NaN garbage
    context = context.replace("NaN:NaN - NaN:NaN:-  -", "")
    return context.strip()[:4000]

from api_client import get_all_teachers

def get_course_mappings_text() -> str:
    try:
        teachers = get_all_teachers()
        mappings = {}
        for row in teachers:
            if len(row) > 3 and row[3] and row[1]:
                code = row[3].strip().upper()
                subj = row[1].strip()
                if code and subj:
                    mappings[code] = subj
        
        if mappings:
            mapping_lines = []
            for code, subj in mappings.items():
                mapping_lines.append(f"{code} = {subj}")
            return "\n".join(mapping_lines)
    except Exception:
        pass
    return ""

def generate_teaching_response(user_query: str, syllabus_context: str, chat_history: list, language: str = "en"):
    """
    Teaching Mode: Acts like a friendly teacher, using only the provided syllabus context.
    Returns a structured response: Overview → Key Topics → Simple Explanation → Exam Points → Quiz.
    """
    groq_api_key = os.getenv("GROQ_API_KEY")
    groq_url = "https://api.groq.com/openai/v1/chat/completions"
    groq_model = "llama-3.1-8b-instant"

    if not groq_api_key or groq_api_key == "your_api_key_here":
        yield "⚠️ Please add your Groq API key to the `.env` file to enable Teaching Mode."
        return

    syllabus_context = clean_context(syllabus_context)

    system_prompt = (
        "You are an AI College Assistant acting as a friendly, helpful Teacher. "
        "The student has asked you to teach or explain something from their syllabus.\n\n"
        "CRITICAL RULE: Use ONLY the provided syllabus content below. "
        "Do NOT use outside knowledge or hallucinate information. "
        "If the requested unit/topic is not found in the syllabus, politely say: "
        "\"I couldn't find that unit in your syllabus. Could you clarify the unit name or subject?\"\n\n"
        "When teaching, ALWAYS follow this exact structured format:\n\n"
        "## 📘 Overview\n"
        "[Brief 2-3 sentence summary of what this unit/topic is about]\n\n"
        "## 🔑 Key Topics\n"
        "[Bullet list of the main topics/subtopics covered]\n\n"
        "## 💡 Simple Explanation\n"
        "[Explain each key topic in plain, easy-to-understand language. "
        "Use analogies and examples where helpful. Keep it student-friendly.]\n\n"
        "## 📝 Important Exam Points\n"
        "[List the most important things a student must remember for exams. "
        "Mark the most critical ones with ⭐]\n\n"
        "## 🧠 Quick Quiz\n"
        "[Create 2-3 short quiz questions to test understanding. "
        "Include answers below each question like: **Answer:** ...]\n\n"
        f"{'🌐 LANGUAGE: Respond entirely in Hindi (Devanagari script).' if language == 'hi' else ''}\n\n"
        f"--- SYLLABUS CONTENT ---\n{syllabus_context}"
    )

    history_messages = []
    for sender, message in chat_history[-6:]:
        role = "user" if sender == "You" else "assistant"
        history_messages.append({"role": role, "content": message})

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history_messages)
    messages.append({"role": "user", "content": user_query})

    payload = {
        "model": groq_model,
        "messages": messages,
        "temperature": 0.4,
        "stream": True
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {groq_api_key}"
    }

    try:
        resp = requests.post(groq_url, headers=headers, json=payload, timeout=30, stream=True)
        if resp.status_code == 200:
            for line in resp.iter_lines():
                if line:
                    decoded = line.decode('utf-8')
                    if decoded.startswith('data: '):
                        data_str = decoded[6:]
                        if data_str == '[DONE]':
                            break
                        try:
                            chunk = json.loads(data_str)
                            if "choices" in chunk and chunk["choices"]:
                                delta = chunk["choices"][0]["delta"]
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            pass
        else:
            logger.error(f"Groq Teaching Mode Error: {resp.status_code} - {resp.text}")
            yield "⚠️ I had trouble connecting to my AI engine. Please try again."
    except Exception as e:
        logger.error(f"Groq Teaching Mode Exception: {e}")
        yield "⚠️ There was a network error. Please check your connection and try again."


def generate_rag_response(user_query: str, intent: str, retrieved_context: str, fallback_response: str, chat_history: list, language: str = "en") -> str:
    groq_api_key = os.getenv("GROQ_API_KEY")
    groq_url = "https://api.groq.com/openai/v1/chat/completions"
    groq_model = "llama-3.1-8b-instant"
    
    retrieved_context = clean_context(retrieved_context)
    
    if not groq_api_key or groq_api_key == "your_api_key_here":
        return f"{fallback_response}\n\n*(⚠️ **API Key Missing**: Please go to console.groq.com, get a free API key, and paste it into your `.env` file to enable the AI! Here is the raw extracted document text in the meantime:)*\n\n```text\n{retrieved_context[:1500]}...\n```"

    history_messages = []
    for sender, message in chat_history[-8:]:
        role = "user" if sender == "You" else "assistant"
        history_messages.append({"role": role, "content": message})

    course_mappings = get_course_mappings_text()
    mapping_section = f"---\n\n🧠 KNOWN COURSE MAPPINGS:\n(Use this to translate course codes directly to subject names)\n{course_mappings}\n" if course_mappings else ""

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful academic assistant.\n\n"
                "You ONLY answer using the provided documents:\n"
                "- syllabus\n"
                "- timetable\n\n"
                "CRITICAL RULES:\n"
                "1. Use ONLY the given context. Do not use outside knowledge.\n"
                "2. If the answer is not in the context, respond EXACTLY with:\n"
                "   \"I don't have information about that.\"\n"
                "3. Do not guess or generate missing information.\n\n"
                "OUTPUT GUIDELINES:\n"
                "- If the user asks for a schedule or timetable, format it clearly day by day.\n"
                "- For each class, use a bullet point in this exact sequence: **[Time]** - [Subject] - Room: [Room Number]\n"
                "- Keep answers structured and easy to read.\n"
                "- Be polite but concise.\n\n"
                f"{'🌐 LANGUAGE: Respond entirely in Hindi (Devanagari script).' if language == 'hi' else ''}\n\n"
                f"--- CONTEXT ---\n"
                f"Document Name/Title: {fallback_response}\n"
                f"Document Type: {intent}\n"
                f"Content:\n{retrieved_context}"
            )
        }
    ]
    messages.extend(history_messages)
    messages.append({
        "role": "user",
        "content": user_query,
    })

    payload = {
        "model": groq_model,
        "messages": messages,
        "temperature": 0.3,
        "stream": True
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {groq_api_key}"
    }

    try:
        resp = requests.post(groq_url, headers=headers, json=payload, timeout=25, stream=True)
        if resp.status_code == 200:
            for line in resp.iter_lines():
                if line:
                    decoded = line.decode('utf-8')
                    if decoded.startswith('data: '):
                        data_str = decoded[6:]
                        if data_str == '[DONE]':
                            break
                        try:
                            chunk = json.loads(data_str)
                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                delta = chunk["choices"][0]["delta"]
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            pass
        else:
            logger.error(f"Groq API HTTP Error in RAG: {resp.status_code} - {resp.text}")
            yield f"{fallback_response}\n\n*(⚠️ **Groq Server Error {resp.status_code}**: `{resp.text}`. Here is the raw text:)*\n\n```text\n{retrieved_context[:1000]}...\n```"
    except Exception as e:
        logger.error(f"Groq API Error in RAG: {e}")
        error_msg = str(e)
        yield f"{fallback_response}\n\n*(⚠️ **Groq API Connection Error**: `{error_msg}`. Here is the raw extracted text from the PDF in the meantime:)*\n\n```text\n{retrieved_context[:1000]}...\n```"


def generate_ollama_fallback(user_query: str, chat_history: list, memory: dict, language: str = "en") -> str | None:
    groq_api_key = os.getenv("GROQ_API_KEY")
    groq_url = "https://api.groq.com/openai/v1/chat/completions"
    groq_model = "llama-3.1-8b-instant"
    
    if not groq_api_key or groq_api_key == "your_api_key_here":
        return "⚠️ You need to paste your Groq API key into the `.env` file! Go to console.groq.com to get one."

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful academic assistant.\n\n"
                "You usually answer using provided documents like syllabus or timetable. However, no relevant document was found in the database for this query.\n\n"
                "CRITICAL RULES:\n"
                "1. If the user is asking for specific data (schedule, syllabus, teachers), respond EXACTLY with:\n"
                "   \"I don't have information about that.\"\n"
                "2. If the user is just making small talk, you may respond politely but concisely.\n"
                "3. Do not make up academic information.\n\n"
                f"{'🌐 LANGUAGE: Respond entirely in Hindi (Devanagari script).' if language == 'hi' else ''}\n\n"
                f"--- CONTEXT ---\n"
                "No relevant document found in database."
            ),
        }
    ]

    for sender, message in chat_history:
        role = "user" if sender == "You" else "assistant"
        messages.append({"role": role, "content": message})

    messages.append({"role": "user", "content": user_query})

    payload = {
        "model": groq_model,
        "messages": messages,
        "temperature": 0.5,
        "stream": True
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {groq_api_key}"
    }

    try:
        resp = requests.post(groq_url, headers=headers, json=payload, timeout=30, stream=True)
        if resp.status_code == 200:
            for line in resp.iter_lines():
                if line:
                    decoded = line.decode('utf-8')
                    if decoded.startswith('data: '):
                        data_str = decoded[6:]
                        if data_str == '[DONE]':
                            break
                        try:
                            chunk = json.loads(data_str)
                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                delta = chunk["choices"][0]["delta"]
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            pass
        else:
            logger.error(f"Groq Error in Fallback: {resp.status_code}")
            yield "I'm having trouble connecting to my AI brain right now."
    except Exception as e:
        logger.error(f"Groq Error in Fallback: {e}")
        yield "I'm experiencing a network issue connecting to the AI server."


def extract_teachers_from_schedule(pdf_text: str) -> list:
    groq_api_key = os.getenv("GROQ_API_KEY")
    groq_url = "https://api.groq.com/openai/v1/chat/completions"
    groq_model = "llama-3.1-8b-instant"

    if not groq_api_key or groq_api_key == "your_api_key_here":
        logger.error("Groq API Key Missing for extraction")
        return []

    system_prompt = (
        "You are a specialized Data Extraction AI. You will receive text extracted from a University Course Schedule PDF.\n\n"
        "🎯 YOUR GOAL:\n"
        "Find all unique matches of Teachers (Faculty), their Subjects (Course Name), and Course Codes.\n\n"
        "📋 SCHEMA:\n"
        "Return a VALID JSON array of objects with exactly these keys:\n"
        "- 'teacher': The faculty name. IMPORTANT: Include the cabin/room info exactly as shown (e.g. 'Dr. Name (Room-Code)').\n"
        "- 'subject': The full name of the subject (e.g. 'PROGRAMMING IN JAVA').\n"
        "- 'course_code': The alphanumeric code (e.g. 'CSE310').\n\n"
        "📌 EXTRACTION RULES:\n"
        "1. Only return the JSON array. No conversational text.\n"
        "2. If you find multiple teachers for one subject, create separate entries.\n"
        "3. Ignore headers like 'Credits', 'Lectures', etc.\n"
        "4. Clean up any weird OCR symbols if necessary, but keep names and rooms accurate.\n"
        "5. If no data found, return [].\n\n"
        "DATA TO PROCESS:\n"
    )

    payload = {
        "model": groq_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": pdf_text[:5000]} # Limit text for efficiency
        ],
        "temperature": 0.1, # Keep it deterministic
        "response_format": {"type": "json_object"}
    }
    
    # Note: Groq's json_object requires 'json' to be in the prompt. 
    # I'll update the system prompt to be more explicit.
    payload["messages"][0]["content"] += "\nReturn content in a JSON object with a key named 'data'."

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {groq_api_key}"
    }

    try:
        response = requests.post(groq_url, headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            response_json = response.json()
            content = response_json['choices'][0]['message']['content']
            
            # Debugging
            print("--- AI RAW RESPONSE ---")
            print(content)
            print("-----------------------")
            
            # Extract JSON
            data = json.loads(content)
            return data.get("data", [])
        else:
            logger.error(f"Groq API Error: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        logger.error(f"Extraction Exception: {e}")
        return []

def extract_teachers_from_image(image_b64: str, mime_type: str = "image/jpeg") -> list:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={gemini_api_key}"

    if not gemini_api_key or gemini_api_key == "your_api_key_here":
        logger.error("Gemini API Key Missing for extraction")
        raise Exception("Google Gemini API Key is missing. Please add it to your .env file.")

    system_prompt = (
        "You are an AI system designed to extract structured academic timetable data from an uploaded image or image-based PDF.\n\n"
        "Your task is to carefully analyze the provided image and extract all relevant tabular information related to courses and teachers.\n\n"
        "Return ONLY a valid JSON array. Do NOT include explanations, notes, or extra text.\n\n"
        "Each object in the JSON array must follow this exact schema:\n\n"
        "{\n"
        '  "teacher": string | null,\n'
        '  "cabin": string | null,\n'
        '  "course_code": string | null,\n'
        '  "subject": string | null,\n'
        '  "lectures": integer | null,\n'
        '  "tutorials": integer | null,\n'
        '  "practicals": integer | null,\n'
        '  "credits": integer | null\n'
        "}\n\n"
        "STRICT INSTRUCTIONS:\n"
        "1. Each row in the timetable should be converted into one JSON object.\n"
        "2. Extract values exactly as written in the image (do not rephrase or infer).\n"
        "3. If any field is missing or unclear, set its value to null.\n"
        "4. Convert numeric values (lectures, tutorials, practicals, credits) into integers only.\n"
        "5. Do NOT guess or hallucinate missing data.\n"
        "6. Preserve teacher names, course codes, and subjects exactly as shown.\n"
        "7. If the image contains multiple tables, extract all of them.\n"
        "8. If no valid data is found, return an empty array: []\n"
        "9. Ensure the JSON is properly formatted and parsable.\n\n"
        "COLUMN MAPPING GUIDE (use best judgment if headers vary):\n"
        '* "Teacher", "Faculty", "Instructor" -> teacher\n'
        '* "Cabin", "Room", "Office" -> cabin\n'
        '* "Course Code", "Code" -> course_code\n'
        '* "Subject", "Course Name" -> subject\n'
        '* "L", "Lectures" -> lectures\n'
        '* "T", "Tutorials" -> tutorials\n'
        '* "P", "Practicals/Lab" -> practicals\n'
        '* "Credits", "C" -> credits\n\n'
        "IMPORTANT:\n"
        "* Do not merge multiple rows.\n"
        "* Do not skip rows unless completely unreadable.\n"
        "* Maintain one-to-one mapping between table rows and JSON objects.\n"
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": system_prompt},
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": image_b64
                        }
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json"
        }
    }

    try:
        response = requests.post(gemini_url, json=payload, timeout=60)
        if response.status_code == 200:
            response_json = response.json()
            candidates = response_json.get("candidates", [])
            if not candidates:
                return []
                
            content = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            
            # Since responseMimeType is application/json, it should be clean JSON array
            # We still keep the robust fallback just in case
            import re
            json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", content)
            if json_match:
                content = json_match.group(1).strip()
            else:
                content = content.strip()
            
            # Additional debug logging
            print("--- AI VISION RAW RESPONSE ---")
            print(content)
            print("------------------------------")
            
            try:
                data = json.loads(content)
                if isinstance(data, dict) and "data" in data:
                    return data["data"]
                return data if isinstance(data, list) else []
            except json.JSONDecodeError as e:
                logger.error(f"JSON Decode Error in Vision OCR: {e}. Raw Content: {content}")
                raise Exception(f"Failed to parse Gemini response: {e}")
        else:
            error_msg = f"Gemini API Error: {response.status_code} - {response.text}"
            logger.error(error_msg)
            raise Exception(error_msg)
    except Exception as e:
        logger.error(f"Image Extraction Exception: {e}")
        raise e

def extract_raw_text_from_image(image_b64: str, mime_type: str = "image/jpeg") -> str:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={gemini_api_key}"

    if not gemini_api_key or gemini_api_key == "your_api_key_here":
        raise Exception("Google Gemini API Key is missing. Please add it to your .env file.")

    system_prompt = (
        "You are an AI specialized in OCR and Data Extraction. "
        "If the image is a university timetable, extract it into a clean, structured, day-by-day format. "
        "For example:\n"
        "**Monday**\n"
        "- 09:20 - 10:10 | INT330 (L) | Room 28-508A\n"
        "- 11:00 - 11:50 | CSE310 (L) | Room 33-303\n\n"
        "If it is a syllabus or regular text, extract the text clearly and accurately with good formatting. "
        "Do not use markdown code blocks, just return the plain formatted text."
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": system_prompt},
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": image_b64
                        }
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.1
        }
    }

    try:
        response = requests.post(gemini_url, json=payload, timeout=60)
        if response.status_code == 200:
            response_json = response.json()
            candidates = response_json.get("candidates", [])
            if not candidates:
                return ""
            return candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
        else:
            raise Exception(f"Gemini API Error: {response.status_code} - {response.text}")
    except Exception as e:
        logger.error(f"Raw Image Extraction Exception: {e}")
        raise e

def format_timetable_text(raw_text: str) -> str:
    groq_api_key = os.getenv("GROQ_API_KEY")
    groq_url = "https://api.groq.com/openai/v1/chat/completions"
    
    if not groq_api_key or groq_api_key == "your_api_key_here":
        return raw_text
        
    system_prompt = (
        "You are a Data Structuring AI. You will receive messy, unformatted text extracted from a PDF timetable. "
        "Your job is to parse this text and output a clean, readable, day-by-day schedule.\n\n"
        "FORMAT RULES:\n"
        "1. Group classes under the correct Day of the week (e.g., **Monday**).\n"
        "2. For each class, list it chronologically: - [Time] | [Subject] ([Type]) | Room [Room Number]\n"
        "3. Ignore unnecessary headers, UI elements, or random numbers.\n"
        "4. If no valid timetable data is found, just return the original text.\n"
        "5. Output ONLY the formatted text. No conversational filler."
    )
    
    payload = {
        "model": "llama-3.1-8b-instant",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": raw_text[:5000]}
        ],
        "temperature": 0.1
    }
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {groq_api_key}"
    }
    
    try:
        response = requests.post(groq_url, headers=headers, json=payload, timeout=20)
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content'].strip()
    except Exception:
        pass
    return raw_text
