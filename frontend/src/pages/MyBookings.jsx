import { useEffect, useState } from 'react'
import ProtectedRoute from '../components/ProtectedRoute'
import QrPassCard from '../components/QrPassCard'
import { api } from '../api/axiosClient'
const money = (value) => `₹${Number(value || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`


export default function MyBookings({ user, onLogin }) {
  const [bookings, setBookings] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!user) return
    setLoading(true)
    api('/bookings/mine').then(setBookings).catch((e) => setError(e.message)).finally(() => setLoading(false))
  }, [user])

  return <ProtectedRoute onLogin={onLogin}><section className="history-page"><div className="page-heading"><span className="eyebrow">YOUR VISIT HISTORY</span><h1>Good days,<br /><em>kept close.</em></h1><p>See what you booked, who’s coming, what you paid, and the pass for each visit.</p></div>{error && <div className="alert-error">{error}</div>}{loading ? <div className="empty-state">Loading your bookings…</div> : bookings.length === 0 ? <div className="empty-state"><span className="empty-icon">✳</span><h2>No bookings just yet.</h2><p>Your next great day is one visit away.</p></div> : <div className="history-list">{bookings.map((booking) => <article className="history-card" key={booking.id}><div className="history-card-top"><span className="eyebrow">{booking.booking_type === 'RIDE' ? `${booking.ride_type || 'RIDE'} RIDE` : 'ZOO ENTRY'}</span><span className={`record-status ${booking.status.toLowerCase()}`}>{booking.status}</span></div><h2>{booking.booking_type === 'RIDE' ? booking.time_window || 'Timed ride' : 'A day at the zoo'}</h2><div className="history-fields"><span><small>VISIT DATE</small><b>{new Date(`${booking.visit_date}T00:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}</b></span><span><small>PEOPLE / SEATS</small><b>{booking.quantity}</b><small>{booking.domestic_adults + booking.domestic_children + booking.foreign_visitors > 0 ? `${booking.domestic_adults} adult · ${booking.domestic_children} child · ${booking.foreign_visitors} foreign` : ""}</small></span><span><small>AMOUNT PAID</small><b>{money(booking.total_amount)}</b>{Number(booking.discount_amount) > 0 && <small>Includes {money(booking.discount_amount)} combo discount</small>}</span><span><small>PASS</small><b>{booking.pass_status}</b></span></div>{booking.qr_code && <QrPassCard pass={{ pass_category: 'TICKET_PASS', valid_until: booking.pass_valid_until, qr_code: booking.qr_code, is_used: booking.pass_is_used, qr_token: booking.pass_token }} />}</article>)}</div>}</section></ProtectedRoute>
}
