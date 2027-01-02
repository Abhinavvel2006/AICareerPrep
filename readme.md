# AI CareerPrep

**AI CareerPrep** is an AI-powered resume analysis and mock interview platform designed to help job seekers evaluate their job readiness and prepare for technical interviews.

The platform analyzes resumes against job descriptions, calculates estimated ATS compatibility scores, identifies skill gaps, generates personalized interview questions, evaluates candidate responses, and produces structured interview-readiness reports.

**Project Status:** Application implemented and functional  
**Project Type:** AI/ML Web Application  
**Version:** 1.0  
**Authentication:** Not required

---

## Key Features

### 1. Resume and Document Processing
- PDF and DOCX resume processing.
- Job description upload and text input.
- Resume and job description text extraction.
- Document validation and processing.

### 2. AI-Based ATS Resume Analysis
- Keyword and technical skill matching.
- Resume and job requirement comparison.
- Experience and education relevance analysis.
- Semantic similarity analysis.
- ATS compatibility score from 0–100.
- Matched and missing skills identification.
- Strengths, weaknesses and improvement recommendations.
- Interview eligibility assessment.

### 3. AI Mock Interview
- Personalized mock interview sessions.
- 15 planned interview questions.
- 30-minute interview duration.
- Technical, project-based, job-related, problem-solving and behavioral questions.
- Text and browser-based voice interaction.
- Individual answer evaluation.
- AI-generated feedback and scoring.

### 4. Interview Reports
- Overall interview performance score.
- Category-wise evaluation.
- Interview readiness classification.
- Strengths and improvement recommendations.
- Final interview report generation.

### 5. Session Persistence and Recovery
- ATS result persistence across browser refreshes.
- Mock interview session recovery.
- Previously submitted answers and evaluations restored.
- Recovery of unanswered questions.
- Final interview report retrieval.

### 6. User Interface
- Responsive React interface.
- Light and dark themes.
- Interactive dashboard.
- Mock interview interface.
- ATS analysis results and visual feedback.

---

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
| Database | MySQL |
| Database access | Stored-procedure-based integration |
| API communication | REST API |
| Voice interaction | Browser Speech Recognition and Speech Synthesis |
| Testing | Pytest and frontend build/lint tools |
| Version control | Git and GitHub |

---

## How It Works

1. Candidate uploads a resume.
2. Candidate provides a job description.
3. Backend extracts and processes document information.
4. NLP services identify relevant skills, keywords and qualifications.
5. ATS engine calculates the compatibility score.
6. System identifies matched and missing skills.
7. Candidate receives an interview eligibility result.
8. Eligible candidates start a mock interview.
9. AI generates personalized interview questions.
10. Candidate submits answers through text or voice interaction.
11. AI evaluates each response and generates feedback.
12. The system calculates final interview scores.
13. Candidate receives an interview-readiness report.

---

## ATS Scoring

The ATS analysis evaluates multiple dimensions of resume compatibility.

| Category | Weight |
|---|---:|
| Keyword matching | 25% |
| Technical skills | 30% |
| Experience relevance | 20% |
| Education relevance | 10% |
| Semantic similarity | 15% |
| **Total** | **100%** |

The score is an estimated compatibility measure and does not represent the internal scoring system of any specific employer or job portal.

### Eligibility

| Score | Result |
|---|---|
| 60–100 | Eligible |
| 0–59 | Improvement recommended |

The eligibility threshold is configurable.

---

## Mock Interview Configuration

| Configuration | Value |
|---|---|
| Interview duration | 30 minutes |
| Planned questions | 15 |
| Question display | One at a time |
| Response modes | Text and voice |
| Answer evaluation | AI-based |
| Session recovery | Supported |
| Report generation | Supported |

### Question Distribution

| Category | Questions |
|---|---:|
| Technical knowledge | 6 |
| Resume and projects | 3 |
| Job-related skills | 3 |
| Problem-solving | 2 |
| Behavioral | 1 |
| **Total** | **15** |

### Answer Evaluation

| Evaluation category | Weight |
|---|---:|
| Technical knowledge | 35% |
| Job-related skills | 25% |
| Problem-solving | 20% |
| Communication | 10% |
| Answer clarity | 10% |

### Readiness Classification

| Score | Classification |
|---|---|
| 80–100 | Interview Ready |
| 65–79 | Mostly Ready – Minor Improvements |
| 40–64 | Needs Improvement |
| 0–39 | Not Ready |

Incomplete interviews must be identified separately from completed interviews.

---

## Database Design

MySQL is used for persistent application data.

The database layer manages application records through stored-procedure-based operations rather than exposing direct database queries throughout the application.

Core data areas include:

- Resume analysis records.
- Interview sessions.
- Interview questions.
- Candidate answers.
- Answer evaluations.
- Interview reports.

The database layer is separated from the application services to improve maintainability and control access to stored data.

---

## Project Structure

```text
AICareerPrep/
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
│   ├── package.json
│   └── vite.config.js
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── ai/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   ├── uploads/
│   └── requirements.txt
│
├── Documentation/
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.10 or newer.
- Node.js and npm.
- MySQL Server.
- Google Gemini API key.
- Modern web browser.

### Clone Repository

```powershell
git clone <repository-url>
cd AICareerPrep
```

### Backend Setup

```powershell
cd backend

py -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Configure the backend environment variables in `.env`:

```dotenv
GEMINI_API_KEY=your_api_key
DATABASE_URL=your_mysql_connection_string
ATS_ELIGIBILITY_THRESHOLD=60
INTERVIEW_DURATION_MINUTES=30
INTERVIEW_QUESTION_COUNT=15
```

Start the FastAPI application:

```powershell
uvicorn app.main:app --reload
```

### Frontend Setup

Open another terminal:

```powershell
cd frontend

npm install
npm run dev
```

### Production Build

```powershell
cd frontend

npm run lint
npm run build
```

### Backend Testing

```powershell
cd backend

pytest
```

---

## Security and Privacy

- AI provider credentials remain in backend environment variables.
- Environment files are excluded from version control.
- Uploaded document formats and sizes are validated.
- Database operations are managed through the database access layer.
- Sensitive document content and credentials must not be exposed in logs.
- Session identifiers must be unpredictable.
- Session data should be deleted according to the application's retention policy.
- Production deployments should use HTTPS and appropriately configured CORS.

---

## Testing and Validation

The application includes testing and validation of:

- Resume upload and extraction.
- ATS compatibility analysis.
- Skill matching and recommendations.
- Interview question generation.
- Candidate answer evaluation.
- Interview progress recovery.
- ATS result persistence.
- Final interview report recovery.
- Frontend production build and linting.

---

## Limitations

- ATS compatibility scores are estimates, not guarantees of employer shortlisting.
- AI-generated evaluations can occasionally be inconsistent.
- Voice recognition depends on browser and device support.
- Cloud AI functionality requires internet connectivity and may incur API usage costs.
- Interview-readiness scores are preparation indicators rather than guarantees of interview success.

---

## Future Enhancements

- User authentication and candidate profiles.
- Historical analysis dashboard.
- Additional AI model provider support.
- Advanced resume recommendations.
- Improved interview analytics.
- Deployment and production monitoring.

---

## Documentation

Refer to the `Documentation/` directory for the detailed project specification and technical documentation.

## License

Add an appropriate license before distributing or accepting external contributions.