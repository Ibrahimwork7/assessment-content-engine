import { BarChart3, Gamepad2, History, LogOut, Menu, Settings, User, X } from 'lucide-react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'
import { useUIStore } from '../store/uiStore'

const links = [
  { to: '/dashboard', label: 'Dashboard', icon: BarChart3 },
  { to: '/games', label: 'Games', icon: Gamepad2 },
  { to: '/history', label: 'History', icon: History },
  { to: '/profile', label: 'Profile', icon: User },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export function AppLayout() {
  const navigate = useNavigate()
  const logout = useAuthStore((state) => state.logout)
  const user = useAuthStore((state) => state.user)
  const open = useUIStore((state) => state.navigationOpen)
  const setOpen = useUIStore((state) => state.setNavigationOpen)
  const signOut = async () => { await logout(); navigate('/login') }
  return (
    <div className="app-bg">
      <header className="sticky top-0 z-40 border-b border-line bg-midnight/90 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-[1500px] items-center justify-between px-4 sm:px-6 lg:px-8">
          <NavLink to="/dashboard" className="flex min-w-0 items-center gap-3">
            <span className="grid h-9 w-9 shrink-0 place-items-center bg-accent font-black" style={{ borderRadius: 8 }}>A</span>
            <span className="truncate font-extrabold">Assessment Content Engine</span>
          </NavLink>
          <nav className="hidden items-center gap-1 lg:flex">
            {links.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to} className={({ isActive }) => `flex items-center gap-2 px-3 py-2 text-sm font-semibold ${isActive ? 'bg-elevated text-white' : 'text-slate-400 hover:text-white'}`} style={{ borderRadius: 6 }}><Icon size={16} />{label}</NavLink>)}
          </nav>
          <div className="hidden items-center gap-3 lg:flex">
            <span className="max-w-40 truncate text-sm text-slate-400">{user?.fullName ?? user?.email}</span>
            <button title="Log out" aria-label="Log out" onClick={signOut} className="p-2 text-slate-400 hover:text-white"><LogOut size={19} /></button>
          </div>
          <button className="p-2 lg:hidden" aria-label="Toggle navigation" onClick={() => setOpen(!open)}>{open ? <X /> : <Menu />}</button>
        </div>
        {open && <nav className="border-t border-line p-3 lg:hidden">{links.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to} onClick={() => setOpen(false)} className="flex items-center gap-3 px-3 py-3 text-slate-300"><Icon size={18} />{label}</NavLink>)}<button onClick={signOut} className="flex w-full items-center gap-3 px-3 py-3 text-rose-300"><LogOut size={18} />Log out</button></nav>}
      </header>
      <Outlet />
    </div>
  )
}
