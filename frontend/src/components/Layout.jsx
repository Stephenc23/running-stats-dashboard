import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { isDemo, setToken } from '../api'

export default function Layout() {
  const navigate = useNavigate()

  const handleLogout = () => {
    setToken(null)
    navigate('/login')
  }

  const navClass = ({ isActive }) =>
    `py-3 border-b-[3px] font-medium ${isActive ? 'border-track' : 'border-transparent text-muted hover:text-ink'}`

  return (
    <div className="min-h-screen flex flex-col">
      {isDemo() && (
        <div className="bg-ink text-white">
          <p className="wrap py-2.5">
            This is a demo with made-up runs.{' '}
            <Link to="/register" className="font-semibold underline underline-offset-4">Create your own account</Link>
          </p>
        </div>
      )}
      <header className="wrap flex flex-wrap items-center gap-x-8">
        <Link to="/" className="py-3 font-extrabold text-lg tracking-tight" style={{ fontStretch: '115%' }}>
          Running Stats
        </Link>
        <nav className="order-last sm:order-none w-full sm:w-auto flex gap-6">
          <NavLink to="/" end className={navClass}>Dashboard</NavLink>
          <NavLink to="/runs" className={navClass}>Runs</NavLink>
          <NavLink to="/recommendations" className={navClass}>Training</NavLink>
        </nav>
        <div className="ml-auto flex items-center gap-5">
          <button onClick={handleLogout} className="py-2 text-muted hover:text-ink font-medium">Log out</button>
          <Link to="/add" className="btn px-4 py-2">Add runs</Link>
        </div>
      </header>
      <main className="flex-1 border-t border-line">
        <Outlet />
      </main>
      <footer className="border-t border-line [main:has([data-loading])+&]:invisible">
        <nav aria-label="Account and privacy" className="wrap py-4 flex gap-6 text-muted">
          <Link to="/account" className="py-2 hover:text-ink">Your account</Link>
          <Link to="/privacy" className="py-2 hover:text-ink">Privacy</Link>
        </nav>
      </footer>
    </div>
  )
}
