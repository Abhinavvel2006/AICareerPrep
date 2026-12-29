import { BriefcaseBusiness, GraduationCap, Languages, UserRound } from 'lucide-react'

function SkillGroup({ title, items }) {
  return (
    <article className="result-card">
      <h3>{title}</h3>
      {items?.length ? (
        <div className="tag-list">{items.map((item, index) => <span key={`${item}-${index}`}>{item}</span>)}</div>
      ) : <p className="empty-list">No data returned.</p>}
    </article>
  )
}

export default function ResumeAnalysis({ analysis }) {
  if (!analysis) return null
  const skills = analysis.skills || {}
  const personal = analysis.personal_info || {}

  return (
    <section className="results-section" aria-live="polite">
      <div className="section-heading">
        <div><span className="eyebrow">Analysis complete</span><h2>Resume Analysis</h2></div>
      </div>

      {analysis.professional_summary && (
        <article className="summary-card">
          <h3><UserRound size={18} /> Professional summary</h3>
          <p>{analysis.professional_summary}</p>
        </article>
      )}

      <div className="result-grid">
        <article className="result-card">
          <h3><UserRound size={18} /> Personal information</h3>
          <dl className="detail-list">
            {Object.entries(personal).filter(([, value]) => value).map(([key, value]) => (
              <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{value}</dd></div>
            ))}
          </dl>
        </article>
        <article className="result-card">
          <h3><GraduationCap size={18} /> Education</h3>
          {analysis.education?.length ? analysis.education.map((item, index) => (
            <div className="detail-entry" key={index}>
              <strong>{item.degree || 'Degree unavailable'}</strong>
              <span>{item.institution}</span>
              {item.duration && <small>{item.duration}</small>}
            </div>
          )) : <p className="empty-list">No education returned.</p>}
        </article>
        <article className="result-card">
          <h3><BriefcaseBusiness size={18} /> Experience</h3>
          {analysis.experience?.length ? analysis.experience.map((item, index) => (
            <div className="detail-entry" key={index}>
              <strong>{item.role || 'Role unavailable'}</strong>
              <span>{item.company}</span>
              {item.duration && <small>{item.duration}</small>}
            </div>
          )) : <p className="empty-list">No experience returned.</p>}
        </article>
        <article className="result-card">
          <h3><Languages size={18} /> Languages & certifications</h3>
          <p className="empty-list">{analysis.languages?.join(', ') || 'No languages returned.'}</p>
          <p className="empty-list">{analysis.certifications?.join(', ') || 'No certifications returned.'}</p>
        </article>
      </div>

      <div className="skill-grid">
        <SkillGroup title="Programming languages" items={skills.programming_languages} />
        <SkillGroup title="Frontend" items={skills.frontend} />
        <SkillGroup title="Backend" items={skills.backend} />
        <SkillGroup title="Databases" items={skills.databases} />
        <SkillGroup title="Tools" items={skills.tools} />
        <SkillGroup title="Soft skills" items={skills.soft_skills} />
      </div>
    </section>
  )
}
