import { useEffect, useMemo, useRef, useState } from 'react'
import { AlertCircle, Clock3, Send } from 'lucide-react'
import UploadCard from './UploadCard'
import { careerPrepApi } from '../services/api'

const SESSION_KEY = 'careerprep-interview-end'
const DURATION_SECONDS = 30 * 60

export default function MockInterview() {
  const [sessionState] = useState(() => {
    const savedEnd = Number(localStorage.getItem(SESSION_KEY))
    if (!savedEnd) {
      return { started: false, completed: false, secondsLeft: DURATION_SECONDS }
    }
    const remaining = Math.max(0, Math.ceil((savedEnd - Date.now()) / 1000))
    return { started: remaining > 0, completed: remaining === 0, secondsLeft: remaining }
  })
  const [started, setStarted] = useState(sessionState.started)
  const [completed, setCompleted] = useState(sessionState.completed)
  const [secondsLeft, setSecondsLeft] = useState(sessionState.secondsLeft)
  const [answer, setAnswer] = useState('')
  const [progress, setProgress] = useState(0)
  const [messages, setMessages] = useState([])
  const [resumeFile, setResumeFile] = useState(null)
  const [jobFile, setJobFile] = useState(null)
  const [jobText, setJobText] = useState('')
  const [resumeError, setResumeError] = useState('')
  const [jobError, setJobError] = useState('')
  const [requestError, setRequestError] = useState('')
  const [loading, setLoading] = useState(false)
  const [preparation, setPreparation] = useState(null)
  const chatRef = useRef(null)

  useEffect(() => {
    if (!started || completed) return undefined
    const interval = window.setInterval(() => {
      const savedEnd = Number(localStorage.getItem(SESSION_KEY))
      const remaining = savedEnd ? Math.max(0, Math.ceil((savedEnd - Date.now()) / 1000)) : 0
      setSecondsLeft(remaining)
      if (remaining === 0) {
        setCompleted(true)
        setStarted(false)
      }
    }, 1000)
    return () => window.clearInterval(interval)
  }, [started, completed])

  useEffect(() => {
    chatRef.current?.scrollTo({ top: chatRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const time = useMemo(() => {
    const minutes = Math.floor(secondsLeft / 60)
    const seconds = secondsLeft % 60
    return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
  }, [secondsLeft])

  const validatePdf = (file) => {
    if (!file) return ''
    if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
      return 'Only PDF files are supported.'
    }
    return ''
  }

  const getErrorMessage = (error) => {
    const detail = error?.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return detail.map((item) => item.msg).join(', ')
    return error?.message || 'Could not prepare the interview.'
  }

  const prepareInterview = async () => {
    setRequestError('')
    setPreparation(null)

    const resumeValidation = validatePdf(resumeFile)
    const jobValidation = validatePdf(jobFile)
    setResumeError(resumeValidation)
    setJobError(jobValidation)

    const hasJobText = Boolean(jobText.trim())
    const hasJobPdf = Boolean(jobFile)
    if (!resumeFile) {
      setRequestError('Select a resume PDF.')
      return
    }
    if (resumeValidation || jobValidation) return
    if (hasJobText === hasJobPdf) {
      setRequestError('Provide the job requirements as text or upload one PDF, not both.')
      return
    }

    setLoading(true)
    try {
      await careerPrepApi.uploadResume(resumeFile)
      const resumeResponse = await careerPrepApi.analyzeResume(resumeFile)
      const jobResponse = hasJobPdf
        ? await careerPrepApi.analyzeJob(jobFile)
        : await careerPrepApi.analyzeJobText(jobText.trim())
      const matchingResponse = await careerPrepApi.analyzeMatching(
        resumeResponse.data.resume_id,
        jobResponse.data.job_requirement_id,
        resumeResponse.data.analysis,
        jobResponse.data.analysis,
      )
      setPreparation(matchingResponse.data.matching)
    } catch (error) {
      setRequestError(getErrorMessage(error))
    } finally {
      setLoading(false)
    }
  }

  const startInterview = () => {
    if (!preparation) return
    const end = Date.now() + DURATION_SECONDS * 1000
    localStorage.setItem(SESSION_KEY, String(end))
    setStarted(true)
    setCompleted(false)
    setSecondsLeft(DURATION_SECONDS)
    setProgress(0)
    setMessages([{
      role: 'ai',
      text: 'Interview preparation is complete. AI interview question generation must be connected through a backend interview API.',
    }])
  }

  const sendAnswer = (event) => {
    event.preventDefault()
    const text = answer.trim()
    if (!text || !started || completed) return
    const nextProgress = Math.min(progress + 1, 15)
    setMessages((current) => [
      ...current,
      { role: 'user', text },
      { role: 'ai', text: 'Answer received locally. Backend interview session integration will evaluate and return the next question.' },
    ])
    setProgress(nextProgress)
    setAnswer('')
    if (nextProgress >= 15) setCompleted(true)
  }

  const resetInterview = () => {
    localStorage.removeItem(SESSION_KEY)
    setStarted(false)
    setCompleted(false)
    setSecondsLeft(DURATION_SECONDS)
    setProgress(0)
    setMessages([])
  }

  return (
    <div className="interview-page">
      <div className="section-heading interview-heading">
        <div><span className="eyebrow">Practice session</span><h1>Mock Interview</h1></div>
        <div className="timer" aria-label={`${time} remaining`}><Clock3 size={17} /><strong>{time}</strong></div>
      </div>

      <div className="progress-row">
        <div><span>Progress</span><strong>{progress} / 15</strong></div>
        <div className="progress-track"><span style={{ width: `${(progress / 15) * 100}%` }} /></div>
      </div>

      {!started && !completed && (
        <section className="interview-setup">
          <div className="upload-grid interview-input-grid">
            <UploadCard
              title="Upload Resume"
              file={resumeFile}
              onChange={(file) => { setResumeFile(file); setResumeError(validatePdf(file)) }}
              inputId="interview-resume-pdf"
              error={resumeError}
            />
            <UploadCard
              title="Upload Job Requirements"
              file={jobFile}
              onChange={(file) => { setJobFile(file); setJobError(validatePdf(file)); if (file) setJobText('') }}
              inputId="interview-job-pdf"
              error={jobError}
            />
          </div>
          <div className="job-text-divider"><span>or paste job requirements</span></div>
          <label className="job-text-field">
            <textarea
              value={jobText}
              onChange={(event) => { setJobText(event.target.value); if (event.target.value) setJobFile(null) }}
              placeholder="Paste the job title, responsibilities, required skills, and qualifications..."
            />
          </label>
          {requestError && <div className="error-banner"><AlertCircle size={17} /><span>{requestError}</span></div>}
          <button type="button" className="primary-button analyze-button" onClick={prepareInterview} disabled={loading}>
            {loading ? 'Analyzing resume and job requirements…' : 'Prepare Interview'}
          </button>

          {preparation && (
            <div className="interview-preparation">
              <div className="preparation-scores">
                <div><span>Job match score</span><strong>{preparation.ats_score}%</strong></div>
                <div><span>Eligibility</span><strong>{preparation.eligibility}</strong></div>
              </div>
              <div className="preparation-grid">
                <article>
                  <h3>Matched skills</h3>
                  <p>{[
                    ...(preparation.required_skills?.matched || []),
                    ...(preparation.preferred_skills?.matched || []),
                    ...(preparation.tools_and_technologies?.matched || []),
                  ].join(', ') || 'No matched skills returned.'}</p>
                </article>
                <article>
                  <h3>Missing skills</h3>
                  <p>{[
                    ...(preparation.required_skills?.missing || []),
                    ...(preparation.preferred_skills?.missing || []),
                    ...(preparation.tools_and_technologies?.missing || []),
                  ].join(', ') || 'No missing skills returned.'}</p>
                </article>
              </div>
              <button type="button" className="primary-button" onClick={startInterview}>Start 30-minute interview</button>
            </div>
          )}
        </section>
      )}

      {completed ? (
        <div className="completion-card">
          <span className="completion-icon">✓</span>
          <h2>Interview completed</h2>
          <p>{progress >= 15 ? 'All planned responses were submitted.' : 'The 30-minute session ended.'}</p>
          <button type="button" className="secondary-button" onClick={resetInterview}>Reset interview UI</button>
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
                <span>{message.role === 'ai' ? 'AI' : 'You'}</span>
                <p>{message.text}</p>
              </div>
            ))}
          </div>
          <form className="answer-form" onSubmit={sendAnswer}>
            <textarea value={answer} onChange={(event) => setAnswer(event.target.value)} placeholder="Type your answer…" />
            <button type="submit" className="send-button" aria-label="Send answer" disabled={!answer.trim()}><Send size={18} /></button>
          </form>
        </div>
      ) : null}
    </div>
  )
}
