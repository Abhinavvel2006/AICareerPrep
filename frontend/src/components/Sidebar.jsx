import { NavLink, useNavigate } from 'react-router-dom'
import { FilePlus2, Gauge, MessagesSquare } from 'lucide-react'

const navItems = [
  { path: '/resume-builder', label: 'Create New Resume', icon: FilePlus2 },
  { path: '/ats', label: 'ATS Score', icon: Gauge },
  { path: '/interview', label: 'Mock Interview', icon: MessagesSquare },
]

export default function Sidebar() {
  const navigate = useNavigate()

  return (
    <aside className="sidebar">
      <button
        className="brand"
        type="button"
        onClick={() => navigate('/ats')}
      >
        <span className="brand-mark">CP</span>
        <span>CareerPrep</span>
      </button>

      <nav className="sidebar-nav" aria-label="Primary navigation">
        {navItems.map(({ path, label, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `nav-item ${isActive ? 'active' : ''}`
            }
          >
            <Icon size={18} strokeWidth={1.8} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
