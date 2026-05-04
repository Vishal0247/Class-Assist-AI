import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8002/api';

// ── Chat ─────────────────────────────────────────────────────
export const chatWithBot = async (query, history, memory) => {
  const formattedHistory = history.map(msg => [msg.type === 'user' ? 'You' : 'Bot', msg.text]);
  const res = await axios.post(`${API_BASE}/chat`, {
    query,
    history: formattedHistory,
    memory: memory || { last_section: null, last_subject: null, last_teacher: null },
  });
  return { text: res.data.response || "I didn't get a response.", memory: res.data.memory };
};

// ── Teachers ─────────────────────────────────────────────────
export const fetchTeachers = async () => {
  const res = await axios.get(`${API_BASE}/teachers/all`);
  return res.data.data;
};

export const addTeacher = async (data) => {
  const res = await axios.post(`${API_BASE}/teachers`, data);
  return res.data;
};

export const removeTeacher = async (section, subject, teacher) => {
  const res = await axios.delete(`${API_BASE}/teachers`, {
    data: { section, subject, teacher }
  });
  return res.data;
};

export const updateTeacher = async (payload) => {
  const res = await axios.put(`${API_BASE}/teachers`, payload);
  return res.data;
};

export const bulkAddTeachers = async (teachers) => {
  const res = await axios.post(`${API_BASE}/teachers/bulk`, teachers);
  return res.data;
};

// ── Reviews ─────────────────────────────────────────────────
export const fetchTeacherReviews = async (teacherName, limit = 5) => {
  const res = await axios.get(`${API_BASE}/teachers/${encodeURIComponent(teacherName)}/reviews?limit=${limit}`);
  return res.data.data;
};

export const fetchTeacherRating = async (teacherName) => {
  const res = await axios.get(`${API_BASE}/teachers/${encodeURIComponent(teacherName)}/rating`);
  return res.data.data;
};

export const addReview = async (section, subject, teacher, rating, review_text) => {
  const res = await axios.post(`${API_BASE}/reviews`, { section, subject, teacher, rating, review_text });
  return res.data;
};

export const fetchAllReviews = async () => {
  const res = await axios.get(`${API_BASE}/reviews/all`);
  return res.data.data;
};

// ── Timetable ────────────────────────────────────────────────
export const fetchTimetable = async (section) => {
  const res = await axios.get(`${API_BASE}/timetables/${encodeURIComponent(section)}`);
  return res.data.data;
};

export const saveTimetable = async (section, content) => {
  const res = await axios.post(`${API_BASE}/timetables`, { section, content });
  return res.data;
};

// ── Syllabus ─────────────────────────────────────────────────
export const fetchSyllabus = async (subject) => {
  const res = await axios.get(`${API_BASE}/syllabi/${encodeURIComponent(subject)}`);
  return res.data.data;
};

export const saveSyllabus = async (subject, content) => {
  const res = await axios.post(`${API_BASE}/syllabi`, { subject, content });
  return res.data;
};

// ── AI Extraction ────────────────────────────────────────────
export const extractRawTextFromImage = async (imageB64, mimeType) => {
  const res = await axios.post(`${API_BASE}/extract_raw_text_from_image`, {
    image_b64: imageB64,
    mime_type: mimeType
  });
  return res.data.data;
};

export const searchTeachers = async (query) => {
  const res = await axios.get(`${API_BASE}/search?q=${encodeURIComponent(query)}`);
  return res.data.data;
};
