import { FileText, Replace, Upload } from 'lucide-react'

export default function UploadCard({ title, file, onChange, inputId, error }) {
  return (
    <div className={`upload-card ${error ? 'invalid' : ''}`}>
      <div className="upload-card-head">
        <span className="upload-icon"><FileText size={20} /></span>
        <div>
          <h3>{title}</h3>
          <p>PDF document</p>
        </div>
      </div>
      <label className="file-drop" htmlFor={inputId}>
        <input
          id={inputId}
          type="file"
          accept=".pdf,application/pdf"
          onChange={(event) => onChange(event.target.files?.[0] || null)}
        />
        {file ? (
          <>
            <span className="selected-file"><FileText size={18} />{file.name}</span>
            <span className="replace-link"><Replace size={14} /> Replace file</span>
          </>
        ) : (
          <>
            <Upload size={22} />
            <span>Choose PDF</span>
          </>
        )}
      </label>
      {error && <p className="field-error">{error}</p>}
    </div>
  )
}
