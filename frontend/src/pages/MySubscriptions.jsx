import { useEffect, useState } from 'react'
import ProtectedRoute from '../components/ProtectedRoute'
import { api } from '../api/axiosClient'

const displayDate = (value) => value ? new Date(`${value}T00:00:00`).toLocaleDateString(undefined, { month: 'long', day: 'numeric', year: 'numeric' }) : '—'

export default function MySubscriptions({ user, onLogin }) {
  const [subscriptions, setSubscriptions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!user) return
    setLoading(true)
    api('/subscriptions/mine').then(setSubscriptions).catch((e) => setError(e.message)).finally(() => setLoading(false))
  }, [user])

  return <ProtectedRoute onLogin={onLogin}><section className="history-page"><div className="page-heading"><span className="eyebrow">YOUR ANIMAL CARE CIRCLE</span><h1>Care that<br /><em>keeps growing.</em></h1><p>See the animals you support, your monthly contribution, and when your current visit pass expires.</p></div>{error && <div className="alert-error">{error}</div>}{loading ? <div className="empty-state">Loading your subscriptions…</div> : subscriptions.length === 0 ? <div className="empty-state"><span className="empty-icon">♡</span><h2>Your care circle is waiting.</h2><p>Choose an animal and become part of their story.</p></div> : <div className="subscription-list">{subscriptions.map((item) => <article className="subscription-card" key={item.id}><div className="subscription-avatar">✳</div><div className="subscription-main"><span className="eyebrow">{item.species}</span><h2>{item.animal_name}</h2><div className="history-fields"><span><small>MONTHLY SUPPORT</small><b>₹{Number(item.monthly_fee).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} / month</b></span><span><small>STARTED</small><b>{displayDate(item.start_date)}</b></span><span><small>NEXT RENEWAL</small><b>{displayDate(item.next_renewal_date)}</b></span><span><small>PASS EXPIRES</small><b>{displayDate(item.pass_expiry_date)}</b></span></div></div><span className={`record-status ${item.pass_status.toLowerCase()}`}>{item.pass_status === 'VALID' ? 'PASS VALID' : item.pass_status.replace('_', ' ')}</span></article>)}</div>}</section></ProtectedRoute>
}
