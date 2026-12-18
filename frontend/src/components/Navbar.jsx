import { useAuth } from '../context/AuthContext'

export default function Navbar({ page, onNavigate, onSignIn }) {
  const { user, authReady, logout } = useAuth()
  const links = [['home', 'Discover'], ['book', 'Tickets & rides'], ['adopt', 'Animal care'], ...(user ? [['my-bookings', 'My bookings'], ['my-subscriptions', 'My subscriptions'], ['passes', 'My passes']] : []), ...(user?.role === 'ADMIN' ? [['admin', 'Admin']] : [])]
  return <header className="nav-wrap"><a className="brand" href="#home" onClick={(e) => { e.preventDefault(); onNavigate('home') }}><span className="brand-mark">Z</span><span>zoo<span className="brand-light">verse</span><small>WILDLY CLOSE TO NATURE</small></span></a><nav className="main-nav">{links.map(([key, label]) => <button key={key} className={page === key ? 'nav-link active' : 'nav-link'} onClick={() => onNavigate(key)}>{label}</button>)}</nav><div className="nav-actions">{!authReady ? <span className="welcome" role="status">Checking account…</span> : user ? <><span className="welcome">Hi, {user.full_name.split(' ')[0]}</span><button className="button button-small button-outline" onClick={logout}>Log out</button></> : <button className="button button-small button-dark" onClick={onSignIn}>Sign in <span>↗</span></button>}<button className="mobile-menu" aria-label="Open navigation" onClick={() => onNavigate('book')}>☰</button></div></header>
}
