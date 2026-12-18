import { useState } from 'react'
import { AuthProvider, useAuth } from './context/AuthContext'
import Navbar from './components/Navbar'
import Home from './pages/Home'
import LoginRegister from './pages/LoginRegister'
import BookTickets from './pages/BookTickets'
import AdoptAnimal from './pages/AdoptAnimal'
import MyBookings from './pages/MyBookings'
import MySubscriptions from './pages/MySubscriptions'
import AdminDashboard from './pages/admin/AdminDashboard'
import ManageZoo from './pages/admin/ManageZoo'
import VerifyPass from './pages/admin/VerifyPass'
import './App.css'
import './responsive.css'

function ZooApp() {
  const { user, login, register, demoLogin, logout } = useAuth()
  const [page, setPage] = useState('home')
  const [loginTarget, setLoginTarget] = useState('home')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  function openLogin(target = page) { setLoginTarget(target); setError(''); setPage('login') }
  async function authAction(action) {
    setBusy(true); setError('')
    try { const signedInUser = await action(); setPage(signedInUser?.role === 'ADMIN' ? 'admin' : loginTarget) }
    catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }
  function navigate(next) {
    setError('')
    if (user?.role === 'ADMIN' && !['admin', 'manage', 'verify'].includes(next)) next = 'admin'
    setPage(next)
  }

  let content
  if (page === 'login') content = <LoginRegister onLogin={(data) => authAction(() => login(data))} onRegister={(data) => authAction(() => register(data))} onDemo={(role) => authAction(() => demoLogin(role))} busy={busy} error={error} />
  else if (page === 'book') content = <BookTickets user={user} onLogin={() => openLogin('book')} onComplete={() => navigate('my-bookings')} />
  else if (page === 'adopt') content = <AdoptAnimal user={user} onLogin={() => openLogin('adopt')} onSubscribed={() => navigate('my-subscriptions')} />
  else if (page === 'my-bookings') content = <MyBookings key={user?.id || 'guest'} user={user} onLogin={() => openLogin('my-bookings')} />
  else if (page === 'my-subscriptions') content = <MySubscriptions key={user?.id || 'guest'} user={user} onLogin={() => openLogin('my-subscriptions')} />
  else if (page === 'admin') content = <AdminDashboard user={user} onManage={() => navigate('manage')} onVerify={() => navigate('verify')} onLogin={() => openLogin('admin')} />
  else if (page === 'manage') content = <ManageZoo user={user} onLogin={() => openLogin('manage')} />
  else if (page === 'verify') content = <VerifyPass user={user} onLogin={() => openLogin('verify')} />
  else content = <Home onBook={() => navigate('book')} onAdopt={() => navigate('adopt')} />

  return <div className="site-shell"><Navbar page={page} onNavigate={navigate} onSignIn={() => openLogin('home')} onLogout={() => { logout(); setPage('home') }} /><main>{content}</main><footer className="site-footer"><a className="brand footer-brand" href="#home" onClick={(e) => { e.preventDefault(); navigate('home') }}><span className="brand-mark">Z</span><span>zoo<span className="brand-light">verse</span><small>WILDLY CLOSE TO NATURE</small></span></a><span>Good days. Wilder impact.</span><span>© 2026 Zoo-Verse Wildlife Park</span></footer></div>
}

export default function App() {
  return <AuthProvider><ZooApp /></AuthProvider>
}
