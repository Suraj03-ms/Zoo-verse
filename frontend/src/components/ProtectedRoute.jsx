import { useAuth } from '../context/AuthContext'

export default function ProtectedRoute({ children, admin = false, onLogin }) {
  const { user, authReady } = useAuth()
  if (!authReady) return <section className="empty-state" role="status">Checking your account…</section>
  if (!user) return <section className="empty-state"><span className="eyebrow">MEMBERS ONLY</span><h2>Sign in to continue</h2><p>Your zoo experience is waiting.</p><button className="button button-dark" onClick={onLogin}>Sign in</button></section>
  if (admin && user.role !== 'ADMIN') return <section className="empty-state"><span className="eyebrow">ADMIN AREA</span><h2>Administrator access required</h2><p>Switch to the demo admin account to open these tools.</p></section>
  return children
}
