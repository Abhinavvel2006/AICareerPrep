import { CheckCircle2, CircleAlert, ListChecks } from 'lucide-react'

function ResultList({ items, emptyText }) {
  if (!items?.length) return <p className="empty-list">{emptyText}</p>
  return (
    <ul className="result-list">
      {items.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}
    </ul>
  )
}

export default function ATSResults({ result }) {
  if (!result) return null
  const matching = result.matching || {}
  const breakdown = matching.matching_breakdown || {}
  const required = matching.required_skills || {}
  const preferred = matching.preferred_skills || {}
  const tools = matching.tools_and_technologies || {}
  const jobRequirementScore = breakdown.required_skills ?? 0

  // Normalize and deduplicate skills safely.
  const uniqueSkills = (skills = []) => {
    const seen = new Set()

    return skills.filter((skill) => {
      if (typeof skill !== "string") return false

      const normalized = skill.trim().toLowerCase()

      if (!normalized || seen.has(normalized)) return false

      seen.add(normalized)
      return true
    })
  }

  const allMatched = [
    ...(required.matched || []),
    ...(preferred.matched || []),
    ...(tools.matched || []),
  ]

  const allMissing = [
    ...(required.missing || []),
    ...(preferred.missing || []),
    ...(tools.missing || []),
  ]

  // A skill should not appear as both matched and missing.
  const matchedSkills = uniqueSkills(allMatched)

  const matchedSet = new Set(
    matchedSkills.map((skill) => skill.trim().toLowerCase())
  )

  const missingSkills = uniqueSkills(allMissing).filter(
    (skill) => !matchedSet.has(skill.trim().toLowerCase())
  )

  return (
    <section className="results-section" aria-live="polite">
      <div className="section-heading">
        <div>
          <span className="eyebrow">Analysis complete</span>
          <h2>ATS Results</h2>
        </div>
        {matching.eligibility && (
          <span className={`eligibility ${matching.eligibility === 'Eligible' ? 'eligible' : 'not-eligible'}`}>
            {matching.eligibility}
          </span>
        )}
      </div>

      <div className="score-grid">
        <div className="score-card">
          <span>ATS Compatibility Score</span>
          <strong>{matching.ats_score ?? '—'}<small>%</small></strong>
        </div>
        <div className="score-card">
          <span>Job Requirement Match Score</span>
          <strong>{jobRequirementScore}<small>%</small></strong>
        </div>
      </div>

      <div className="breakdown-grid">
        {Object.entries(breakdown)
          .filter(
            ([key]) =>
              key !== "experience_and_qualifications_applicable"
          )
          .map(([key, value]) => {
            const isExperienceCategory =
              key === "experience_and_qualifications";

            const isApplicable =
              breakdown.experience_and_qualifications_applicable;

            const displayValue =
              isExperienceCategory && isApplicable === false
                ? "N/A"
                : `${value}%`;

            return (
              <div className="breakdown-item" key={key}>
                <span>{key.replaceAll("_", " ")}</span>
                <strong>{displayValue}</strong>
              </div>
            );
          })}
      </div>

      <div className="result-grid">
        <article className="result-card">
          <h3><CheckCircle2 size={18} /> Matched skills</h3>
          <ResultList items={matchedSkills} emptyText="No matched skills returned." />
        </article>
        <article className="result-card">
          <h3><CircleAlert size={18} /> Missing skills</h3>
          <ResultList items={missingSkills} emptyText="No missing skills returned." />
        </article>
        <article className="result-card">
          <h3><ListChecks size={18} /> Strengths</h3>
          <ResultList items={matching.strengths} emptyText="No strengths returned." />
        </article>
        <article className="result-card">
          <h3><CircleAlert size={18} /> Weaknesses</h3>
          <ResultList items={matching.weaknesses} emptyText="No weaknesses returned." />
        </article>
        <article className="result-card full">
          <h3><ListChecks size={18} /> Recommendations</h3>
          <ResultList items={matching.recommendations} emptyText="No recommendations returned." />
        </article>
      </div>
    </section>
  )
}
