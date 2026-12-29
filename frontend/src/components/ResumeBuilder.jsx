import { useMemo, useState } from 'react'
import { Plus, Printer } from 'lucide-react'

const emptyEntry = (fields) => Object.fromEntries(fields.map((field) => [field, '']))

export default function ResumeBuilder() {
  const [personal, setPersonal] = useState({ name: '', email: '', phone: '', location: '', linkedin: '' })
  const [summary, setSummary] = useState('')
  const [skills, setSkills] = useState('')
  const [education, setEducation] = useState([emptyEntry(['degree', 'institution', 'duration'])])
  const [experience, setExperience] = useState([emptyEntry(['role', 'company', 'duration', 'description'])])
  const [projects, setProjects] = useState([emptyEntry(['name', 'technologies', 'description'])])
  const [certifications, setCertifications] = useState('')

  const skillList = useMemo(() => skills.split(',').map((item) => item.trim()).filter(Boolean), [skills])

  const updateList = (setter, index, field, value) => {
    setter((items) => items.map((item, itemIndex) => itemIndex === index ? { ...item, [field]: value } : item))
  }

  return (
    <div className="resume-builder">
      <div className="builder-form">
        <div className="section-heading">
          <div><span className="eyebrow">Resume builder</span><h1>Create New Resume</h1></div>
          <button className="secondary-button" type="button" onClick={() => window.print()}><Printer size={16} /> Print / PDF</button>
        </div>

        <section className="form-section">
          <h2>Personal information</h2>
          <div className="form-grid">
            {Object.keys(personal).map((field) => (
              <label key={field}>
                <span>{field === 'linkedin' ? 'LinkedIn' : field[0].toUpperCase() + field.slice(1)}</span>
                <input value={personal[field]} onChange={(event) => setPersonal({ ...personal, [field]: event.target.value })} />
              </label>
            ))}
          </div>
        </section>

        <section className="form-section">
          <h2>Professional summary</h2>
          <textarea value={summary} onChange={(event) => setSummary(event.target.value)} placeholder="Briefly describe your experience and strengths" />
        </section>

        <section className="form-section">
          <h2>Skills</h2>
          <input value={skills} onChange={(event) => setSkills(event.target.value)} placeholder="React, JavaScript, Python" />
        </section>

        {[
          ['Education', education, setEducation, ['degree', 'institution', 'duration']],
          ['Experience', experience, setExperience, ['role', 'company', 'duration', 'description']],
          ['Projects', projects, setProjects, ['name', 'technologies', 'description']],
        ].map(([title, items, setter, fields]) => (
          <section className="form-section" key={title}>
            <div className="form-section-heading">
              <h2>{title}</h2>
              <button type="button" className="icon-button" onClick={() => setter((current) => [...current, emptyEntry(fields)])} aria-label={`Add ${title}`}><Plus size={16} /></button>
            </div>
            {items.map((item, index) => (
              <div className="entry-grid" key={index}>
                {fields.map((field) => (
                  <label key={field}>
                    <span>{field[0].toUpperCase() + field.slice(1)}</span>
                    {field === 'description' ? (
                      <textarea value={item[field]} onChange={(event) => updateList(setter, index, field, event.target.value)} />
                    ) : (
                      <input value={item[field]} onChange={(event) => updateList(setter, index, field, event.target.value)} />
                    )}
                  </label>
                ))}
              </div>
            ))}
          </section>
        ))}

        <section className="form-section">
          <h2>Certifications</h2>
          <textarea value={certifications} onChange={(event) => setCertifications(event.target.value)} placeholder="One certification per line" />
        </section>
      </div>

      <aside className="resume-preview" aria-label="Resume preview">
        <div className="preview-header">
          <h2>{personal.name || 'Your Name'}</h2>
          <p>{[personal.email, personal.phone, personal.location].filter(Boolean).join(' • ')}</p>
          {personal.linkedin && <p>{personal.linkedin}</p>}
        </div>
        {summary && <section><h3>Professional Summary</h3><p>{summary}</p></section>}
        {skillList.length > 0 && <section><h3>Skills</h3><p>{skillList.join(' • ')}</p></section>}
        {experience.some((item) => item.role) && <section><h3>Experience</h3>{experience.filter((item) => item.role).map((item, index) => <div className="preview-entry" key={index}><strong>{item.role}</strong>{item.company && <span>{item.company}</span>}<small>{item.duration}</small><p>{item.description}</p></div>)}</section>}
        {education.some((item) => item.degree) && <section><h3>Education</h3>{education.filter((item) => item.degree).map((item, index) => <div className="preview-entry" key={index}><strong>{item.degree}</strong>{item.institution && <span>{item.institution}</span>}<small>{item.duration}</small></div>)}</section>}
        {projects.some((item) => item.name) && <section><h3>Projects</h3>{projects.filter((item) => item.name).map((item, index) => <div className="preview-entry" key={index}><strong>{item.name}</strong>{item.technologies && <span>{item.technologies}</span>}<p>{item.description}</p></div>)}</section>}
        {certifications && <section><h3>Certifications</h3>{certifications.split('\n').filter(Boolean).map((item, index) => <p key={index}>{item}</p>)}</section>}
      </aside>
    </div>
  )
}
