# 🤖 Class Assist AI

> An intelligent college assistant powered by RAG — giving students accurate, syllabus-grounded answers, not hallucinations.

---

## 📌 Overview

**Class Assist AI** is a smart study companion for college students. Upload your syllabus and timetable, ask questions, and get precise answers — all grounded in *your* course material. Powered by Retrieval-Augmented Generation (RAG) and the blazing-fast Groq API.

---

## ✨ Features

| Feature | Description |
|---|---|
| 📄 Syllabus Upload | Feed your own syllabus and timetable to the AI |
| 🧠 RAG Architecture | Retrieves relevant context before generating answers |
| ❌ Hallucination Control | Answers are strictly based on uploaded material |
| ⚡ Fast Responses | Powered by Groq's LLaMA 3 inference engine |
| 💬 Conversational UI | Clean React-based chat interface |

---

## 🧠 How It Works

```
User Question
      │
      ▼
Retrieval Engine ──► Relevant Syllabus Chunks
      │
      ▼
  Groq (LLaMA 3) ──► Answer grounded in context
      │
      ▼
   Response to User
```

1. Student asks a question via the chat UI
2. The system retrieves the most relevant chunks from the uploaded syllabus
3. Retrieved context is passed to the LLM along with the question
4. The AI generates an answer **only** from the provided context

---

## 🛠️ Tech Stack

- **Frontend** — React
- **Backend** — Python (Flask / FastAPI)
- **LLM** — LLaMA 3 via [Groq API](https://console.groq.com/)
- **Architecture** — RAG (Retrieval-Augmented Generation)
- **Deployment** — Docker + Google Cloud Run *(planned)*

---

## 📁 Project Structure

```
Class-Assist-AI/
├── frontend/           # React UI
├── Database/           # Stored vector/document data
├── app.py              # Main backend entry point
├── api.py              # API route definitions
├── llm.py              # AI & RAG logic
├── utils.py            # Helper functions
├── requirements.txt    # Python dependencies
└── Dockerfile          # Container config for deployment
```

---

## ⚙️ Getting Started

### Prerequisites

- Python 3.9+
- Node.js (for frontend)
- A [Groq API key](https://console.groq.com/)

### 1. Clone the Repository

```bash
git clone https://github.com/Vishal0247/Class-Assist-AI.git
cd Class-Assist-AI
```

### 2. Set Up Environment Variables

Create a `.env` file in the root directory:

```env
GROQ_API_KEY=your_groq_api_key_here
```

### 3. Install Backend Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Backend

```bash
python app.py
```

### 5. Run the Frontend

```bash
cd frontend
npm install
npm start
```

The app will be available at `http://localhost:3000`.

---

## 🔮 Roadmap

- [x] RAG-based syllabus Q&A
- [x] Groq + LLaMA 3 integration
- [x] React frontend
- [ ] Live deployment on Google Cloud Run
- [ ] Improved UI/UX
- [ ] Multi-subject support
- [ ] Student learning analytics dashboard
- [ ] Support for multiple file formats (PDF, DOCX, etc.)

---

---

## 👨‍💻 Author

**Vishal Tiwari**
[GitHub](https://github.com/Vishal0247)

---

## ⭐ Support

If you find this project useful, please give it a ⭐ on [GitHub](https://github.com/Vishal0247/Class-Assist-AI) — it helps a lot!

---
