import { lazy, Suspense, useEffect } from 'react'
import { Link, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import Home from './pages/Home'
import Catalog from './pages/Catalog'
import Details from './pages/Details'
import Lists from './pages/Lists'
import Profile from './pages/Profile'
import { useAccount } from './lib/account'
import { Spinner, Toaster } from './components/ui'
import { IBookmark, IGrid, IHome, ISearch, IUser } from './components/Icons'

const Watch = lazy(() => import('./pages/Watch'))

const TABS = [
  { to: '/', title: 'Главная', icon: IHome, end: true },
  { to: '/catalog', title: 'Каталог', icon: IGrid, end: false },
  { to: '/lists', title: 'Списки', icon: IBookmark, end: false },
  { to: '/profile', title: 'Профиль', icon: IUser, end: false },
]

export default function App() {
  const loc = useLocation()
  const watching = loc.pathname.startsWith('/watch/')

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [loc.pathname])

  return (
    <div className={`app ${watching ? 'app-watch' : ''}`}>
      <Header />
      <main className="main">
        <Suspense fallback={<div className="page center"><Spinner size={40} /></div>}>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/catalog" element={<Catalog />} />
            <Route path="/anime/:id" element={<Details />} />
            <Route path="/watch/:id/:ep" element={<Watch />} />
            <Route path="/lists" element={<Lists />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="*" element={<Home />} />
          </Routes>
        </Suspense>
      </main>
      {!watching && <BottomNav />}
      <Toaster />
    </div>
  )
}

function Header() {
  const nav = useNavigate()
  const profile = useAccount((s) => s.profile)
  const loggedIn = useAccount((s) => !!s.userId)
  return (
    <header className="header">
      <div className="header-inner">
        <Link to="/" className="logo">
          <span className="logo-mark">A</span>
          <span className="logo-text">Animedroch</span>
        </Link>
        <nav className="top-nav">
          {TABS.slice(0, 3).map((t) => (
            <NavLink key={t.to} to={t.to} end={t.end} className={({ isActive }) => (isActive ? 'on' : '')}>
              {t.title}
            </NavLink>
          ))}
        </nav>
        <div className="grow" />
        <button className="icon-btn" onClick={() => nav('/catalog?focus=1')} aria-label="Поиск">
          <ISearch />
        </button>
        <Link to="/profile" className="header-avatar" aria-label="Профиль">
          {loggedIn && profile?.avatarUrl ? (
            <img src={profile.avatarUrl} alt="" referrerPolicy="no-referrer" />
          ) : loggedIn ? (
            <span>{(profile?.nickname || '?').slice(0, 1).toUpperCase()}</span>
          ) : (
            <IUser size={18} />
          )}
        </Link>
      </div>
    </header>
  )
}

function BottomNav() {
  return (
    <nav className="bottom-nav">
      {TABS.map((t) => (
        <NavLink key={t.to} to={t.to} end={t.end} className={({ isActive }) => (isActive ? 'on' : '')}>
          <t.icon size={22} />
          <span>{t.title}</span>
        </NavLink>
      ))}
    </nav>
  )
}
