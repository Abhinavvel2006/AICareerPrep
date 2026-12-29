# AI CareerPrep

AI CareerPrep is an AI-powered resume analysis and mock interview platform for job seekers. It compares resumes with job descriptions, estimates ATS compatibility, generates personalized interview questions, conducts text or voice-based mock interviews, and produces a structured interview-readiness report.

> **Project status:** Planning and initial setup. The React frontend has been initialized, while the FastAPI backend modules described in the project documentation are planned for implementation.

**Project type:** AI/ML web application  
**Version:** 1.0  
**Authentication:** Not required

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Configuration](#environment-configuration)
- [Planned API Routes](#planned-api-routes)
- [ATS Scoring](#ats-scoring)
- [Mock Interview](#mock-interview)
- [Database Design](#database-design)
- [Testing](#testing)
- [Development Roadmap](#development-roadmap)
- [Limitations](#limitations)
- [Documentation](#documentation)

---

## Overview

Candidates can upload a resume and provide a job description from LinkedIn, Naukri, Indeed, or another job portal. AI CareerPrep is designed to:

- Extract resume and job-description information.
- Identify technical skills, soft skills, experience, education, projects, and certifications.
- Calculate an estimated ATS compatibility score.
- Explain matched and missing keywords and skills.
- Determine whether the candidate meets a configurable interview eligibility threshold.
- Generate and conduct a personalized 30-minute mock interview.
- Evaluate responses and generate an interview-readiness report.

The ATS score is an estimated compatibility score. It does not represent or guarantee the internal scoring process of a specific employer or job portal.

## Key Features

### Document Processing

- PDF and DOCX resume uploads
- PDF and DOCX job-description uploads
- Direct paste support for job descriptions
- Resume text extraction and structured information parsing
- Upload type, size, and extraction validation

### ATS and Resume Analysis

- Keyword and technical-skill matching
- Experience and education relevance
- Semantic similarity using NLP
- A compatibility score from 0 to 100
- Matched and missing skill reports
- Resume strengths, weaknesses, and improvement suggestions

### AI Mock Interview

- 30-minute interview sessions
- Exactly 15 planned questions
- Personalized questions based on the resume and job description
- Technical, project, job-related, problem-solving, and behavioral questions
- Individual answer evaluation
- Separate follow-up question tracking
- Text and browser voice interaction

### Reports and Usability

- Overall and category-wise interview scores
- Readiness classification
- Strengths and improvement recommendations
- Responsive desktop and mobile interface
- Persistent light and dark themes
- Session recovery and backend-controlled deadlines

## How It Works

1. The candidate uploads a resume.
2. The candidate uploads or pastes a job description.
3. The backend extracts and validates text from both documents.
4. NLP services identify skills, keywords, experience, and qualifications.
5. The ATS engine calculates a compatibility score.
6. Eligibility is determined against a configurable threshold.
7. Eligible candidates begin a mock interview.
8. The AI generates 15 planned questions.
9. The candidate answers in text or voice mode.
10. Each answer is evaluated and saved.
11. The interview ends after 15 planned questions or when the 30-minute deadline expires.
12. The report engine calculates final scores and readiness status.

## Technology Stack

| Area | Technology |
|---|---|
| Frontend | React.js |
| Frontend tooling | Vite |
| Styling | Tailwind CSS |
| Icons | Lucide React |
| Backend | Python FastAPI |
| AI provider | Google Gemini API |
| AI SDK | Google Gen AI SDK |
| PDF extraction | PyMuPDF |
| DOCX extraction | python-docx |
| NLP | Python NLP libraries |
| Semantic matching | Sentence Transformers |
| Database | SQLite |
| ORM | SQLAlchemy |
| API communication | REST |
| Real-time communication | WebSocket when needed |
| Speech input/output | Browser Speech Recognition and Speech Synthesis |
| Testing | Pytest and frontend testing tools |
| Version control | Git and GitHub |

The AI provider will be accessed through an independent backend interface so it can be replaced or supplemented by another provider later.

## Project Structure

```text
AI-CareerPrep/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── context/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   ├── ai/providers/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   ├── uploads/
│   ├── requirements.txt
│   └── .env.example
├── Documentation/
│   └── ProjectDocumentation.pdf
├── requirements.txt
├── .gitignore
└── readme.md
```

## Getting Started

### Prerequisites

- Node.js and npm
- Python 3.10 or newer
- A Google Gemini API key for AI features
- A modern browser for voice features

### Clone the Repository

```powershell
git clone <repository-url>
cd AI-CareerPrep
```

### Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

The Vite development server will print the local URL in the terminal.

### Frontend Production Build

```powershell
cd frontend
npm run build
npm run preview
```

### Backend Setup

The backend implementation is currently planned under `backend/`. The repository-level Python dependencies can be installed with:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

After the FastAPI application is implemented, the service will be available through:

```powershell
uvicorn app.main:app --reload
```

Run the command from the `backend` directory.

### Running Tests

Frontend commands:

```powershell
cd frontend
npm run lint
npm run build
```

Backend unit and integration tests will use Pytest:

```powershell
pytest
```

## Environment Configuration

Create a local backend environment file and never commit API credentials.

```dotenv
GEMINI_API_KEY=your_api_key_here
DATABASE_URL=sqlite:///./careerprep.db
ATS_ELIGIBILITY_THRESHOLD=60
INTERVIEW_DURATION_MINUTES=30
INTERVIEW_QUESTION_COUNT=15
```

The frontend must not contain private AI provider credentials. Gemini and other provider requests must remain inside the backend.

## Planned API Routes

All API routes use the `/api/v1` prefix.

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/resume/upload` | Upload and parse a resume |
| `GET` | `/resume/{session_id}` | Retrieve extracted resume data |
| `POST` | `/job-description/upload` | Upload a JD document |
| `POST` | `/job-description/text` | Submit JD text |
| `GET` | `/job-description/{session_id}` | Retrieve JD data |
| `POST` | `/analysis/run` | Run ATS analysis |
| `GET` | `/analysis/{session_id}` | Retrieve ATS results |
| `GET` | `/analysis/{session_id}/eligibility` | Check interview eligibility |
| `POST` | `/interview/start` | Start a mock interview |
| `GET` | `/interview/{session_id}` | Retrieve interview state |
| `POST` | `/interview/{session_id}/answer` | Submit a text answer |
| `POST` | `/interview/{session_id}/voice` | Submit a voice transcript |
| `POST` | `/interview/{session_id}/end` | End an interview |
| `GET` | `/report/{session_id}` | Retrieve the final report |
| `DELETE` | `/session/{session_id}` | Delete a session and associated data |

API responses should use structured JSON. Errors should use appropriate HTTP status codes and clear, actionable messages.

## ATS Scoring

The proposed initial category weights are:

| Category | Weight |
|---|---:|
| Keyword matching | 25% |
| Technical skills | 30% |
| Experience relevance | 20% |
| Education relevance | 10% |
| Semantic similarity | 15% |
| **Total** | **100%** |

```text
ATS Score =
  Keyword Score * 0.25 +
  Skills Score * 0.30 +
  Experience Score * 0.20 +
  Education Score * 0.10 +
  Semantic Score * 0.15
```

The initial interview eligibility threshold is 60:

- **60–100:** Eligible
- **0–59:** Improvement recommended

All thresholds should remain configurable and validated through testing.

## Mock Interview

The interview system is configured for:

- A 30-minute duration
- 15 planned questions
- One question displayed at a time
- Text or voice responses
- Backend-controlled session deadlines
- Automatic completion at timeout
- Persistent progress after page refresh

Planned question distribution:

| Category | Questions |
|---|---:|
| Technical knowledge | 6 |
| Resume and projects | 3 |
| Job-related skills | 3 |
| Problem-solving | 2 |
| Behavioral | 1 |
| **Total** | **15** |

Each answer is evaluated across:

- Technical knowledge: 35%
- Job-related skills: 25%
- Problem-solving: 20%
- Communication: 10%
- Answer clarity: 10%

Readiness classifications:

| Score | Classification |
|---|---|
| 80–100 | Interview Ready |
| 65–79 | Mostly Ready – Minor Improvements |
| 40–64 | Needs Improvement |
| 0–39 | Not Ready |

An incomplete interview must be clearly marked as incomplete; unanswered questions must not be treated as fully evaluated answers.

## Database Design

SQLite and SQLAlchemy will store interview sessions and results. Authentication tables are not required.

Planned entities:

- `interview_sessions`
- `resume_analysis`
- `interview_questions`
- `candidate_answers`
- `answer_evaluations`
- `interview_reports`

Each session stores its start time and deadline. Uploaded files are temporary and should be deleted when the session is deleted or its retention period expires.

## Security and Privacy

- API keys must remain in backend environment variables.
- `.env` files must not be committed.
- Upload formats and maximum file sizes must be validated.
- Uploaded filenames must be generated safely on the server.
- Resume and session data must not be exposed unnecessarily.
- API keys and full sensitive documents must not be logged.
- Session IDs must be unpredictable and endpoints must validate session access.
- CORS rules and AI endpoint rate limits must be configured appropriately.
- HTTPS must be used in production.
- Users must be able to delete sessions and associated uploaded documents.

## Testing

The testing plan includes:

- Parser and NLP unit tests
- ATS engine and eligibility tests
- Question generation and answer evaluation tests
- Interview timer and session recovery tests
- Resume upload and analysis integration tests
- Interview answer and report integration tests
- Voice transcript tests
- Frontend upload, chat, timer, theme, and responsive-layout tests
- End-to-end system testing
- Performance and concurrent-request testing

Evaluation areas include skill extraction accuracy, ATS matching quality, question relevance, answer evaluation consistency, feedback usefulness, and interview completion reliability.

## Development Roadmap

1. Project foundation and application layout
2. Resume and job-description document processing
3. Skill extraction, ATS matching, and eligibility
4. Gemini provider abstraction and AI integration
5. Interview sessions, timer, questions, and answer storage
6. Browser voice recognition and text-to-speech
7. Final scoring, readiness reports, and recommendations
8. Testing, security review, performance testing, and deployment

## Limitations

- ATS compatibility is estimated and cannot guarantee employer shortlisting.
- Browser and device support affect voice recognition.
- AI evaluations may be inconsistent.
- Cloud AI features require internet access and may incur API usage costs.
- Interview readiness is a preparation aid, not a guarantee of success.
- Extraction quality depends on the structure and completeness of uploaded documents.
- Speech services may have language and availability limitations.
- Speech-to-text transcripts provide limited evidence of a candidate's full communication ability.

## Documentation

The complete project specification is available at [Documentation/ProjectDocumentation.pdf](Documentation/ProjectDocumentation.pdf).