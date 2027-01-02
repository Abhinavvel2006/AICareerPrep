import { useEffect, useMemo, useRef, useState } from "react";
import { AlertCircle, Clock3 } from "lucide-react";
import UploadCard from "./UploadCard";
import { careerPrepApi } from "../services/api";

const SESSION_KEY = "careerprep-interview-end";
const SESSION_ID_KEY = "careerprep-interview-session-id";
const PREPARATION_KEY = "careerprep-interview-preparation";
const DURATION_SECONDS = 30 * 60;

const getSavedPreparation = () => {
  try {
    const saved = localStorage.getItem(PREPARATION_KEY);
    return saved ? JSON.parse(saved) : null;
  } catch {
    localStorage.removeItem(PREPARATION_KEY);
    return null;
  }
};

export default function MockInterview() {
  const [sessionState] = useState(() => {
    const savedEnd = Number(localStorage.getItem(SESSION_KEY));
    if (!savedEnd) {
      return {
        started: false,
        completed: false,
        secondsLeft: DURATION_SECONDS,
      };
    }
    const remaining = Math.max(0, Math.ceil((savedEnd - Date.now()) / 1000));
    return {
      started: remaining > 0,
      completed: remaining === 0,
      secondsLeft: remaining,
    };
  });

  const [started, setStarted] = useState(sessionState.started);
  const [completed, setCompleted] = useState(sessionState.completed);
  const [secondsLeft, setSecondsLeft] = useState(sessionState.secondsLeft);
  const [answer, setAnswer] = useState("");
  const [progress, setProgress] = useState(0);
  const [messages, setMessages] = useState([]);
  const [resumeFile, setResumeFile] = useState(null);
  const [jobFile, setJobFile] = useState(null);
  const [jobText, setJobText] = useState("");
  const [resumeError, setResumeError] = useState("");
  const [jobError, setJobError] = useState("");
  const [requestError, setRequestError] = useState("");
  const [loading, setLoading] = useState(false);
  const [savedPreparation] = useState(getSavedPreparation);
  const [preparation, setPreparation] = useState(
    () => savedPreparation?.preparation || null,
  );
  const [atsResultId, setAtsResultId] = useState(
    () => savedPreparation?.atsResultId || null,
  );
  const [resumeAnalysis, setResumeAnalysis] = useState(
    () => savedPreparation?.resumeAnalysis || null,
  );
  const [jobAnalysis, setJobAnalysis] = useState(
    () => savedPreparation?.jobAnalysis || null,
  );
  const [sessionId, setSessionId] = useState(
    () => Number(localStorage.getItem(SESSION_ID_KEY)) || null,
  );

  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [report, setReport] = useState(null);
  const chatRef = useRef(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!started || completed) return undefined;
    const interval = window.setInterval(() => {
      const savedEnd = Number(localStorage.getItem(SESSION_KEY));
      const remaining = savedEnd
        ? Math.max(0, Math.ceil((savedEnd - Date.now()) / 1000))
        : 0;
      setSecondsLeft(remaining);
      if (remaining === 0) {
        setCompleted(true);
        setStarted(false);
        if (sessionId) {
          careerPrepApi
            .completeInterview(sessionId)
            .then((response) => setReport(response.data.report))
            .catch(() => undefined);
        }
      }
    }, 1000);
    return () => window.clearInterval(interval);
  }, [started, completed, sessionId]);

  useEffect(() => {
    if (!sessionId) return;
    careerPrepApi
      .getInterviewSession(sessionId)
      .then(async (response) => {
        const session = response.data.session;

        setSecondsLeft(session.seconds_left);
        setProgress(session.answers.length);

        const savedEnd = session.expires_at
          ? new Date(session.expires_at).getTime()
          : 0;
        if (savedEnd) localStorage.setItem(SESSION_KEY, String(savedEnd));

        const answeredByQuestion = new Map(
          session.answers.map((item) => [item.question_id, item]),
        );
        const restoredMessages = [];
        let nextQuestion = null;

        // Restore only the conversation reached by the candidate.
        for (const question of session.questions) {
          restoredMessages.push({
            role: "ai",
            text: `Question ${question.question_number}: ${question.question_text}`,
            questionId: question.question_id,
          });

          const savedAnswer = answeredByQuestion.get(question.question_id);
          if (!savedAnswer) {
            nextQuestion = question;
            break;
          }

          restoredMessages.push({ role: "user", text: savedAnswer.answer_text });
          const evaluation = savedAnswer.evaluation || {};
          restoredMessages.push({
            role: "ai",
            text: `${evaluation.feedback || "Answer evaluated."} Score: ${evaluation.score ?? 0}/100`,
          });
        }
        setMessages(restoredMessages);
        setCurrentQuestion(nextQuestion);

        const isFinished =
          session.status === "completed" ||
          session.status === "expired" ||
          session.seconds_left === 0 ||
          (!nextQuestion && session.answers.length >= session.questions.length);

        if (isFinished) {
          setCompleted(true);
          setStarted(false);
          if (session.report) {
            setReport(session.report);
          } else {
            try {
              if (session.answers.length >= session.questions.length) {
                const completedResponse = await careerPrepApi.completeInterview(sessionId);
                setReport(completedResponse.data.report);
              } else {
                const reportResponse = await careerPrepApi.getInterviewReport(sessionId);
                setReport(reportResponse.data.report);
              }
            } catch {
              setReport(null);
            }
          }
        } else if (session.status === "in_progress") {
          setStarted(true);
          setCompleted(false);
        }
      })
      .catch((error) => {
        setRequestError(getErrorMessage(error));
      });
  }, [sessionId]);

  useEffect(() => {
    chatRef.current?.scrollTo({
      top: chatRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages]);

  const time = useMemo(() => {
    const minutes = Math.floor(secondsLeft / 60);
    const seconds = secondsLeft % 60;
    return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  }, [secondsLeft]);
  
  const validatePdf = (file) => {
    if (!file) return "";
    if (
      file.type !== "application/pdf" &&
      !file.name.toLowerCase().endsWith(".pdf")
    ) {
      return "Only PDF files are supported.";
    }
    return "";
  };

  const getErrorMessage = (error) => {
    const detail = error?.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");
    return error?.message || "Could not prepare the interview.";
  };

  const prepareInterview = async () => {
    setRequestError("");
    setPreparation(null);
    setAtsResultId(null);
    setResumeAnalysis(null);
    setJobAnalysis(null);
    localStorage.removeItem(PREPARATION_KEY);

    const resumeValidation = validatePdf(resumeFile);
    const jobValidation = validatePdf(jobFile);
    setResumeError(resumeValidation);
    setJobError(jobValidation);

    const hasJobText = Boolean(jobText.trim());
    const hasJobPdf = Boolean(jobFile);
    if (!resumeFile) {
      setRequestError("Select a resume PDF.");
      return;
    }
    if (resumeValidation || jobValidation) return;
    if (hasJobText === hasJobPdf) {
      setRequestError(
        "Provide the job requirements as text or upload one PDF, not both.",
      );
      return;
    }

    setLoading(true);
    try {
      await careerPrepApi.uploadResume(resumeFile);
      const resumeResponse = await careerPrepApi.analyzeResume(resumeFile);
      const jobResponse = hasJobPdf
        ? await careerPrepApi.analyzeJob(jobFile)
        : await careerPrepApi.analyzeJobText(jobText.trim());
      const matchingResponse = await careerPrepApi.analyzeMatching(
        resumeResponse.data.resume_id,
        jobResponse.data.job_requirement_id,
        resumeResponse.data.analysis,
        jobResponse.data.analysis,
      );
      const preparationData = {
        preparation: matchingResponse.data.matching,
        atsResultId: matchingResponse.data.ats_result_id,
        resumeAnalysis: resumeResponse.data.analysis,
        jobAnalysis: jobResponse.data.analysis,
      };

      localStorage.setItem(
        PREPARATION_KEY,
        JSON.stringify(preparationData),
      );

      setPreparation(preparationData.preparation);
      setAtsResultId(preparationData.atsResultId);
      setResumeAnalysis(preparationData.resumeAnalysis);
      setJobAnalysis(preparationData.jobAnalysis);
    } catch (error) {
      setRequestError(getErrorMessage(error));
    } finally {
      setLoading(false);
    }
  };

  const startInterview = async () => {
    if (!preparation || !atsResultId) return;
    setLoading(true);
    setRequestError("");
    try {
      const response = await careerPrepApi.startInterview(
        atsResultId,
        resumeAnalysis,
        jobAnalysis,
        preparation,
      );
      const session = response.data.session;
      const end = new Date(session.expires_at).getTime();
      localStorage.setItem(SESSION_KEY, String(end));
      localStorage.setItem(SESSION_ID_KEY, String(session.session_id));
      setSessionId(session.session_id);
      setStarted(true);
      setCompleted(false);
      setSecondsLeft(DURATION_SECONDS);
      setProgress(0);
      setCurrentQuestion(response.data.question);
      setMessages([
        {
          role: "ai",
          text: `Question 1: ${response.data.question.question_text}`,
        },
      ]);
    } catch (error) {
      setRequestError(getErrorMessage(error));
    } finally {
      setLoading(false);
    }
  };

  const sendAnswer = async (event) => {
    event.preventDefault();
    if (isSubmitting) return;

    const text = answer.trim();
    if (!text || !started || completed || !currentQuestion || !sessionId)
      return;

    setIsSubmitting(true);
    setLoading(true);
    setRequestError("");
    try {
      const response = await careerPrepApi.submitInterviewAnswer(
        sessionId,
        currentQuestion.question_id,
        text,
      );
      const evaluation = response.data.evaluation;
      setMessages((current) => [
        ...current,
        { role: "user", text },
        {
          role: "ai",
          text: `${evaluation.feedback || "Answer evaluated."} Score: ${evaluation.score}/100`,
        },
      ]);
      setProgress(response.data.progress);
      setCurrentQuestion(response.data.next_question);
      if (response.data.next_question) {
        setMessages((current) => [
          ...current,
          {
            role: "ai",
            text: `Question ${response.data.next_question.question_number}: ${response.data.next_question.question_text}`,
          },
        ]);
      }
      if (response.data.completed) {
        const reportResponse = await careerPrepApi.completeInterview(sessionId);
        setReport(reportResponse.data.report);
        setCompleted(true);
        setStarted(false);
      }
      setAnswer("");
    } catch (error) {
      setRequestError(getErrorMessage(error));
      console.error("Answer submission failed:", error);
    } finally {
      setLoading(false);
      setIsSubmitting(false);
    }
  };

  const resetInterview = () => {
    localStorage.removeItem(SESSION_KEY);
    localStorage.removeItem(SESSION_ID_KEY);
    localStorage.removeItem(PREPARATION_KEY);
    setStarted(false);
    setCompleted(false);
    setSecondsLeft(DURATION_SECONDS);
    setProgress(0);
    setMessages([]);
    setSessionId(null);
    setCurrentQuestion(null);
    setReport(null);
    setPreparation(null);
    setAtsResultId(null);
    setResumeAnalysis(null);
    setJobAnalysis(null);
  };

  // Combine and deduplicate skill categories.
  const getUniqueSkills = (...categories) => {
    const skills = categories.flat();

    return [...new Map(
      skills
        .filter((skill) => typeof skill === "string" && skill.trim())
        .map((skill) => [skill.trim().toLowerCase(), skill.trim()])
    ).values()];
  };

  const matchedSkills = getUniqueSkills(
    preparation?.required_skills?.matched || [],
    preparation?.preferred_skills?.matched || [],
    preparation?.tools_and_technologies?.matched || []
  );

  const missingSkills = getUniqueSkills(
    preparation?.required_skills?.missing || [],
    preparation?.preferred_skills?.missing || [],
    preparation?.tools_and_technologies?.missing || []
  );

  return (
    <div className="interview-page">
      <div className="section-heading interview-heading">
        <div>
          <span className="eyebrow">Practice session</span>
          <h1>Mock Interview</h1>
        </div>
        <div className="timer" aria-label={`${time} remaining`}>
          <Clock3 size={17} />
          <strong>{time}</strong>
        </div>
      </div>

      <div className="progress-row">
        <div>
          <span>Progress</span>
          <strong>{progress} / 15</strong>
        </div>
        <div className="progress-track">
          <span style={{ width: `${(progress / 15) * 100}%` }} />
        </div>
      </div>

      {!started && !completed && (
        <section className="interview-setup">
          <div className="upload-grid interview-input-grid">
            <UploadCard
              title="Upload Resume"
              file={resumeFile}
              onChange={(file) => {
                setResumeFile(file);
                setResumeError(validatePdf(file));
              }}
              inputId="interview-resume-pdf"
              error={resumeError}
            />
            <UploadCard
              title="Upload Job Requirements"
              file={jobFile}
              onChange={(file) => {
                setJobFile(file);
                setJobError(validatePdf(file));
                if (file) setJobText("");
              }}
              inputId="interview-job-pdf"
              error={jobError}
            />
          </div>
          <div className="job-text-divider">
            <span>or paste job requirements</span>
          </div>
          <label className="job-text-field">
            <textarea
              value={jobText}
              onChange={(event) => {
                setJobText(event.target.value);
                if (event.target.value) setJobFile(null);
              }}
              placeholder="Paste the job title, responsibilities, required skills, and qualifications..."
            />
          </label>
          {requestError && (
            <div className="error-banner">
              <AlertCircle size={17} />
              <span>{requestError}</span>
            </div>
          )}
          <button
            type="button"
            className="primary-button analyze-button"
            onClick={prepareInterview}
            disabled={loading}
          >
            {loading
              ? "Analyzing resume and job requirements…"
              : "Prepare Interview"}
          </button>

          {preparation && (
            <div className="interview-preparation">
              <div className="preparation-scores">
                <div>
                  <span>ATS Compatibility Score</span>
                  <strong>{preparation.ats_score}%</strong>
                </div>
                <div>
                  <span>Job Requirement Match</span>
                  <strong>{preparation.matching_breakdown?.required_skills ?? "—"}%</strong>
                </div>
                <div>
                  <span>Eligibility</span>
                  <strong>{preparation.eligibility}</strong>
                </div>
              </div>
              <div className="preparation-grid">
                <article>
                  <h3>Matched skills</h3>
                  <p>
                    {matchedSkills.join(", ") || "No matched skills returned."}
                  </p>
                </article>
                <article>
                  <h3>Missing skills</h3>
                  <p>
                    {missingSkills.join(", ") || "No missing skills returned."}
                  </p>
                </article>
              </div>
              <button
                type="button"
                className="primary-button"
                onClick={startInterview}
                disabled={loading}
              >
                {loading
                  ? "Generating interview questions…"
                  : "Start 30-minute interview"}
              </button>
            </div>
          )}
        </section>
      )}

      {completed ? (
        <div className="completion-card">
          <span className="completion-icon">✓</span>
          <h2>Interview completed</h2>
          {report ? (
            <div className="interview-report">
              <div className="preparation-scores">
                <div>
                  <span>Overall score</span>
                  <strong>{report.overall_score}%</strong>
                </div>
                <div>
                  <span>Readiness</span>
                  <strong>{report.readiness}</strong>
                </div>
                <div>
                  <span>Questions answered</span>
                  <strong>
                    {report.questions_answered} / {report.total_questions}
                  </strong>
                </div>
              </div>
              <div className="preparation-grid">
                <article>
                  <h3>Strengths</h3>
                  <p>
                    {report.strengths?.join(", ") || "No strengths reported."}
                  </p>
                </article>
                <article>
                  <h3>Areas to improve</h3>
                  <p>
                    {report.improvements?.join(", ") ||
                      "No improvement areas reported."}
                  </p>
                </article>
              </div>
            </div>
          ) : (
            <p>
              {progress >= 15
                ? "All planned responses were submitted."
                : "The 30-minute session ended."}
            </p>
          )}
          <button
            type="button"
            className="secondary-button"
            onClick={resetInterview}
          >
            Reset interview UI
          </button>
        </div>
      ) : started ? (
        <div className="chat-card">
          <div className="chat-question-heading">
            <span>Question {Math.min(progress + 1, 15)} of 15</span>
            <span>{progress} answered</span>
          </div>
          <div className="chat-messages" ref={chatRef}>
            {messages.map((message, index) => (
              <div className={`chat-message ${message.role}`} key={index}>
                <span>{message.role === "ai" ? "AI" : "You"}</span>
                <p>{message.text}</p>
              </div>
            ))}
          </div>
          {requestError && (
            <div className="error-banner">
              <AlertCircle size={17} />
              <span>{requestError}</span>
            </div>
          )}
          <form className="answer-form" onSubmit={sendAnswer}>
            <textarea
              value={answer}
              onChange={(event) => setAnswer(event.target.value)}
              placeholder="Type your answer…"
            />
            <button
              type="submit"
              className="send-button"
              aria-label={isSubmitting ? "Evaluating answer" : "Submit answer"}
              disabled={isSubmitting || !answer.trim()}
            >
              {isSubmitting ? "Evaluating..." : "Submit Answer"}
            </button>
          </form>
        </div>
      ) : null}
    </div>
  );
}
