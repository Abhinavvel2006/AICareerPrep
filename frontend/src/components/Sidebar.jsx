import { FilePlus2, Gauge, MessagesSquare } from 'lucide-react'

const navItems = [
  { id: 'resume-builder', label: 'Create New Resume', icon: FilePlus2 },
  { id: 'ats', label: 'ATS Score', icon: Gauge },
  { id: 'interview', label: 'Mock Interview', icon: MessagesSquare },
]

export default function Sidebar({ activeSection, onNavigate }) {
  return (
    <aside className="sidebar">
      <button className="brand" type="button" onClick={() => onNavigate('ats')}>
        <span className="brand-mark">CP</span>
        <span>CareerPrep</span>
      </button>
      <nav className="sidebar-nav" aria-label="Primary navigation">
        {navItems.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            className={`nav-item ${activeSection === id ? 'active' : ''}`}
            onClick={() => onNavigate(id)}
          >
            <Icon size={18} strokeWidth={1.8} />
            <span>{label}</span>
          </button>
        ))}
      </nav>
    </aside>
  )
}
