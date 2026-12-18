import { useEffect, useMemo, useState } from 'react'
import ProtectedRoute from '../../components/ProtectedRoute'
import { api } from '../../api/axiosClient'

const moneyINR = (value) => `₹${Number(value || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
const dateText = (value) => value ? new Date(`${value}T00:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' }) : '—'

function queryString(values) {
  const query = new URLSearchParams()
  Object.entries(values).forEach(([key, value]) => { if (value !== '' && value !== null && value !== undefined) query.set(key, value) })
  return query.toString()
}

export default function AdminDashboard({ user, onManage, onVerify, onLogin }) {
  const [filters, setFilters] = useState({ start_date: '', end_date: '', ride_type: '', animal_id: '', status: '' })
  const [metrics, setMetrics] = useState(null)
  const [animals, setAnimals] = useState([])
  const [rideRows, setRideRows] = useState({ items: [], total: 0, page: 1, page_size: 10 })
  const [subscriptionRows, setSubscriptionRows] = useState({ items: [], total: 0, page: 1, page_size: 10 })
  const [ridePage, setRidePage] = useState(1)
  const [subscriptionPage, setSubscriptionPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const baseQuery = useMemo(() => queryString(filters), [filters])

  useEffect(() => { api('/animals').then(setAnimals).catch(() => {}) }, [])
  useEffect(() => {
    if (user?.role !== 'ADMIN') return
    let active = true
    setLoading(true); setError('')
    const rideQuery = queryString({ ...filters, page: ridePage, page_size: 10 })
    const subscriptionQuery = queryString({ ...filters, page: subscriptionPage, page_size: 10 })
    Promise.all([
      api(`/admin/metrics${baseQuery ? `?${baseQuery}` : ''}`),
      api(`/admin/ride-bookings?${rideQuery}`),
      api(`/admin/animal-subscriptions?${subscriptionQuery}`),
    ]).then(([nextMetrics, nextRides, nextSubscriptions]) => {
      if (!active) return
      setMetrics(nextMetrics); setRideRows(nextRides); setSubscriptionRows(nextSubscriptions)
    }).catch((e) => { if (active) setError(e.message) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [user, filters, baseQuery, ridePage, subscriptionPage])

  function changeFilter(key, value) {
    setFilters((current) => ({ ...current, [key]: value }))
    setRidePage(1); setSubscriptionPage(1)
  }
  const metricCards = metrics ? [
    ['Ride bookings', metrics.ride_booking_count, `${metrics.ride_seats_booked} seats booked · ${moneyINR(metrics.ride_revenue)} paid`],
    ['Zoo entry', metrics.entry_booking_count, `${metrics.entry_tickets_sold} tickets · ${moneyINR(metrics.entry_revenue)} paid`],
    ['Booking revenue', moneyINR(metrics.revenue_total), 'confirmed bookings'],
    ['Animal subscribers', metrics.active_subscriptions, `${moneyINR(metrics.monthly_subscription_revenue)} recurring / month`],
    ['Passes scanned', metrics.passes_used, 'entry already recorded'],
    ['Unused valid passes', metrics.passes_unused, 'still ready to scan'],
  ] : []

  return <ProtectedRoute admin onLogin={onLogin}><section className="admin-page"><div className="page-heading"><span className="eyebrow">THE BACKSTAGE</span><h1>Good morning,<br /><em>gatekeeper.</em></h1><p>Bookings, visitor details, animal care, and pass activity in one place.</p></div><div className="report-toolbar"><label>From<input type="date" value={filters.start_date} onChange={(e) => changeFilter('start_date', e.target.value)} /></label><label>To<input type="date" value={filters.end_date} onChange={(e) => changeFilter('end_date', e.target.value)} /></label><label>Ride<select value={filters.ride_type} onChange={(e) => changeFilter('ride_type', e.target.value)}><option value="">All rides</option>{['BUGGY', 'ELEPHANT', 'CAMEL'].map((item) => <option key={item}>{item}</option>)}</select></label><label>Animal<select value={filters.animal_id} onChange={(e) => changeFilter('animal_id', e.target.value)}><option value="">All animals</option>{animals.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><label>Status<select value={filters.status} onChange={(e) => changeFilter('status', e.target.value)}><option value="">All statuses</option><option value="CONFIRMED">Confirmed</option><option value="CANCELLED">Cancelled</option><option value="ACTIVE">Active subscription</option></select></label><button className="text-button" onClick={() => { setFilters({ start_date: '', end_date: '', ride_type: '', animal_id: '', status: '' }); setRidePage(1); setSubscriptionPage(1) }}>Clear filters</button></div>{error && <div className="alert-error report-alert">{error}</div>}{loading && !metrics ? <div className="empty-state">Loading dashboard…</div> : <><div className="metrics-grid report-metrics">{metricCards.map(([title, value, note]) => <article className="metric-card" key={title}><span>{title}</span><strong>{value}</strong><small>{note}</small></article>)}</div><section className="report-section"><div className="report-section-heading"><div><span className="eyebrow">VISITORS & RIDE SLOTS</span><h2>Ride bookings</h2></div><small>{rideRows.total} records</small></div><div className="table-scroll"><table className="report-table"><thead><tr><th>Visitor</th><th>Visit</th><th>Ride / time</th><th>Seats</th><th>Paid</th><th>Booking</th><th>Pass</th><th>Booked at</th></tr></thead><tbody>{rideRows.items.map((row) => <tr key={row.id}><td><b>{row.visitor_name}</b><small>{row.visitor_email}</small></td><td>{dateText(row.visit_date)}</td><td>{row.ride_type || 'Ride'}<small>{row.time_window || 'Slot removed'}</small></td><td>{row.quantity}<small>{row.domestic_adults + row.domestic_children + row.foreign_visitors > 0 ? `${row.domestic_adults} adult · ${row.domestic_children} child · ${row.foreign_visitors} foreign` : ""}</small></td><td>{moneyINR(row.total_amount)}{Number(row.discount_amount) > 0 && <small>{moneyINR(row.discount_amount)} combo discount</small>}</td><td><span className={`record-status ${row.booking_status.toLowerCase()}`}>{row.booking_status}</span></td><td><span className={`record-status ${row.pass_status.toLowerCase()}`}>{row.pass_status}</span></td><td>{new Date(row.created_at).toLocaleString()}</td></tr>)}</tbody></table>{rideRows.items.length === 0 && <div className="table-empty">No ride bookings match these filters.</div>}</div><div className="pagination"><button disabled={ridePage <= 1} onClick={() => setRidePage((n) => n - 1)}>← Previous</button><span>Page {rideRows.page} of {Math.max(1, Math.ceil(rideRows.total / rideRows.page_size))}</span><button disabled={ridePage >= Math.ceil(rideRows.total / rideRows.page_size)} onClick={() => setRidePage((n) => n + 1)}>Next →</button></div></section><section className="report-section"><div className="report-section-heading"><div><span className="eyebrow">ANIMAL CARE CIRCLE</span><h2>Subscriptions</h2></div><small>{subscriptionRows.total} records</small></div><div className="table-scroll"><table className="report-table"><thead><tr><th>Subscriber</th><th>Animal</th><th>Monthly fee</th><th>Started</th><th>Renews</th><th>Pass expiry</th><th>Subscription</th><th>Pass</th></tr></thead><tbody>{subscriptionRows.items.map((row) => <tr key={row.id}><td><b>{row.subscriber_name}</b><small>{row.subscriber_email}</small></td><td>{row.animal_name}<small>{row.species}</small></td><td>{moneyINR(row.monthly_fee)}</td><td>{dateText(row.start_date)}</td><td>{dateText(row.next_renewal_date)}</td><td>{dateText(row.pass_expiry_date)}</td><td><span className={`record-status ${row.subscription_status.toLowerCase()}`}>{row.subscription_status}</span></td><td><span className={`record-status ${row.pass_status.toLowerCase()}`}>{row.pass_status}</span></td></tr>)}</tbody></table>{subscriptionRows.items.length === 0 && <div className="table-empty">No subscriptions match these filters.</div>}</div><div className="pagination"><button disabled={subscriptionPage <= 1} onClick={() => setSubscriptionPage((n) => n - 1)}>← Previous</button><span>Page {subscriptionRows.page} of {Math.max(1, Math.ceil(subscriptionRows.total / subscriptionRows.page_size))}</span><button disabled={subscriptionPage >= Math.ceil(subscriptionRows.total / subscriptionRows.page_size)} onClick={() => setSubscriptionPage((n) => n + 1)}>Next →</button></div></section><div className="admin-actions"><button className="admin-action" onClick={onManage}><span className="action-icon">✳</span><span><small>KEEP THE ZOO IN BLOOM</small><b>Manage the zoo</b><i>Add or edit animals and timed ride slots</i></span><span className="action-arrow">↗</span></button><button className="admin-action" onClick={onVerify}><span className="action-icon">▦</span><span><small>AT THE GATE</small><b>Verify a pass</b><i>Scan or enter a visitor’s QR token</i></span><span className="action-arrow">↗</span></button></div></>}</section></ProtectedRoute>
}
