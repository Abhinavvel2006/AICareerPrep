import { useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AlertCircle, Moon, Send, Sun } from "lucide-react";
import "./App.css";
import ATSResults from "./components/ATSResults";
import MockInterview from "./components/MockInterview";
import ResumeBuilder from "./components/ResumeBuilder";
import Sidebar from "./components/Sidebar";
import UploadCard from "./components/UploadCard";
import { careerPrepApi } from "./services/api";

const ATS_RESULT_KEY = "careerprep-ats-result";

const getSavedATSResult = () => {
  try {
    const saved = localStorage.getItem(ATS_RESULT_KEY);
    return saved ? JSON.parse(saved) : null;
  } catch {
    localStorage.removeItem(ATS_RESULT_KEY);
    return null;
  }
};

function App() {
  const [resumeFile, setResumeFile] = useState(null);
  const [jobFile, setJobFile] = useState(null);
  const [jobText, setJobText] = useState("");
  const [resumeError, setResumeError] = useState("");
  const [jobError, setJobError] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState("");
  const [requestError, setRequestError] = useState("");
  const [atsResult, setAtsResult] = useState(getSavedATSResult);
  const [theme, setTheme] = useState(
    () => localStorage.getItem("careerprep-theme") || "light",
  );

  const toggleTheme = () => {
    const nextTheme = theme === "light" ? "dark" : "light";
    setTheme(nextTheme);
    localStorage.setItem("careerprep-theme", nextTheme);
  };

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

  const handleResumeFile = (file) => {
    setResumeFile(file);
    setResumeError(validatePdf(file));
  };

  const handleJobFile = (file) => {
    setJobFile(file);
    setJobError(validatePdf(file));
    if (file) setJobText("");
  };

  const getErrorMessage = (error) => {
    const detail = error?.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");
    return error?.message || "Could not complete the analysis.";
  };

  const analyze = async () => {
    setRequestError("");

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

    setAtsResult(null);
    localStorage.removeItem(ATS_RESULT_KEY);
    setLoading(true);
    try {
      setLoadingStep("Analyzing resume");
      const resumeResponse = await careerPrepApi.analyzeResume(resumeFile);

      setLoadingStep("Analyzing job requirements");
      const jobResponse = hasJobPdf
        ? await careerPrepApi.analyzeJob(jobFile)
        : await careerPrepApi.analyzeJobText(jobText.trim());

      setLoadingStep("Matching candidate and role");

      console.log("Resume ID:", resumeResponse.data.resume_id);
      console.log("Job Requirement ID:", jobResponse.data.job_requirement_id);

      const matchingResponse = await careerPrepApi.analyzeMatching(
        resumeResponse.data.resume_id,
        jobResponse.data.job_requirement_id,
        resumeResponse.data.analysis,
        jobResponse.data.analysis,
      );
      const result = matchingResponse.data;
      setAtsResult(result);
      try {
        localStorage.setItem(ATS_RESULT_KEY, JSON.stringify(result));
      } catch (storageError) {
        console.warn("ATS result could not be cached in this browser:", storageError);
      }
    } catch (error) {
      setRequestError(getErrorMessage(error));
    } finally {
      setLoading(false);
      setLoadingStep("");
    }
  };

  return (
    <div className={`app-shell ${theme}`}>
      <Sidebar />
      <main className="main-area">
        <header className="topbar">
          <div>
            <span className="topbar-title">AI CareerPrep</span>
            <span className="topbar-status">
              <i /> Backend workspace
            </span>
          </div>
          <button
            type="button"
            className="theme-button"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
          >
            {theme === "light" ? <Moon size={18} /> : <Sun size={18} />}
          </button>
        </header>

        <div className="workspace">
          <Routes>
            <Route path="/" element={<Navigate to="/ats" replace />} />
            <Route
              path="/ats"
              element={
                <>
                  <div className="section-heading ats-heading">
                    <div>
                      <span className="eyebrow">
                        Resume and job analysis
                      </span>
                      <h1>ATS Score</h1>
                    </div>
                  </div>
                  <section className="upload-section">
                    <div className="upload-grid">
                      <UploadCard
                        title="Upload Resume"
                        file={resumeFile}
                        onChange={handleResumeFile}
                        inputId="resume-pdf"
                        error={resumeError}
                      />
                      <UploadCard
                        title="Upload Job Requirements"
                        file={jobFile}
                        onChange={handleJobFile}
                        inputId="job-pdf"
                        error={jobError}
                      />
                    </div>
                    <div className="job-text-divider">
                      <span>or paste job description</span>
                    </div>
                    <label className="job-text-field">
                      <textarea
                        value={jobText}
                        onChange={(event) => {
                          setJobText(event.target.value);
                          setJobError("");
                          if (event.target.value) setJobFile(null);
                        }}
                        placeholder="Paste the job title, responsibilities, required skills and qualifications..."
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
                      onClick={analyze}
                      disabled={loading}
                    >
                      {loading ? (
                        <>
                          <span className="spinner" /> {loadingStep}
                        </>
                      ) : (
                        <>
                          <Send size={16} /> Send for Analysis
                        </>
                      )}
                    </button>
                  </section>
                  <ATSResults result={atsResult} />
                </>
              }
            />
            <Route path="/resume-builder" element={<ResumeBuilder />} />
            <Route path="/interview" element={<MockInterview />} />
            <Route path="*" element={<Navigate to="/ats" replace />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}

export default App;
