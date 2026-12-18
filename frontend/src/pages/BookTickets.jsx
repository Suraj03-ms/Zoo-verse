import { useEffect, useMemo, useState } from 'react'
import { api } from '../api/axiosClient'

const today = new Date().toLocaleDateString('en-CA')
const partyDefaults = { domestic_adults: 1, domestic_children: 0, foreign_visitors: 0 }
const rideRates = {
  BUGGY: { domestic: 120, foreign: 360 },
  ELEPHANT: { domestic: 80, foreign: 240 },
  CAMEL: { domestic: 80, foreign: 240 },
}
const formatINR = (amount) => `₹${Number(amount || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
const roundMoney = (amount) => Math.round((amount + Number.EPSILON) * 100) / 100

export default function BookTickets({ user, onLogin, onComplete }) {
  const [slots, setSlots] = useState([])
  const [day, setDay] = useState(today)
  const [kind, setKind] = useState('ENTRY_TICKET')
  const [slotId, setSlotId] = useState('')
  const [comboSlots, setComboSlots] = useState({ BUGGY: '', ELEPHANT: '', CAMEL: '' })
  const [party, setParty] = useState(partyDefaults)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api(`/ride-slots?slot_date=${day}`).then(setSlots).catch((e) => setError(e.message))
  }, [day])

  const selectedSlot = slots.find((slot) => String(slot.id) === slotId)
  const partySize = party.domestic_adults + party.domestic_children + party.foreign_visitors
  const domesticVisitors = party.domestic_adults + party.domestic_children
  const entrySubtotal = party.domestic_adults * 60 + party.domestic_children * 40 + party.foreign_visitors * 180
  const selectedComboSlots = useMemo(() => Object.fromEntries(
    Object.entries(comboSlots).map(([ride, id]) => [ride, slots.find((slot) => String(slot.id) === id)]),
  ), [comboSlots, slots])
  const comboReady = Object.values(selectedComboSlots).every(Boolean)
  const comboSubtotal = comboReady
    ? Object.entries(selectedComboSlots).reduce((sum, [ride]) => sum + domesticVisitors * rideRates[ride].domestic + party.foreign_visitors * rideRates[ride].foreign, 0)
    : 0
  const comboDiscount = roundMoney(comboSubtotal * 0.15)
  const singleRideTotal = selectedSlot
    ? domesticVisitors * rideRates[selectedSlot.ride_type].domestic + party.foreign_visitors * rideRates[selectedSlot.ride_type].foreign
    : 0
  const total = kind === 'ENTRY_TICKET'
    ? entrySubtotal
    : kind === 'RIDE_COMBO'
      ? roundMoney(comboSubtotal - comboDiscount)
      : singleRideTotal

  function changeParty(field, value) {
    const next = { ...party, [field]: Math.max(0, Number(value) || 0) }
    if (next.domestic_adults + next.domestic_children + next.foreign_visitors <= 10) setParty(next)
  }

  async function submit(event) {
    event.preventDefault()
    if (!user) return onLogin()
    if (partySize < 1) return setError('Add at least one visitor to the booking.')
    if (partySize > 10) return setError('A booking can include at most 10 visitors.')
    if (kind === 'RIDE' && !selectedSlot) return setError('Choose an available ride slot.')
    if (kind === 'RIDE_COMBO' && !comboReady) return setError('Choose an available time slot for each ride.')

    setLoading(true); setError(''); setMessage('')
    const counts = { ...party }
    const booking = { visit_date: day, ...counts }
    try {
      if (kind === 'ENTRY_TICKET') {
        await api('/bookings', { method: 'POST', body: { ...booking, booking_type: 'ENTRY_TICKET' } })
      } else if (kind === 'RIDE') {
        await api('/bookings', { method: 'POST', body: { ...booking, booking_type: 'RIDE', ride_slot_id: Number(slotId) } })
      } else {
        await api('/bookings/ride-combo', { method: 'POST', body: {
          ...booking,
          buggy_slot_id: Number(comboSlots.BUGGY),
          elephant_slot_id: Number(comboSlots.ELEPHANT),
          camel_slot_id: Number(comboSlots.CAMEL),
        } })
      }
      setMessage('Booked! Your scannable pass is available with your booking history.')
      onComplete()
    } catch (e) { setError(e.message) } finally { setLoading(false) }
  }

  const slotOptions = (rideType) => slots
    .filter((slot) => !rideType || slot.ride_type === rideType)
    .map((slot) => <option key={slot.id} value={slot.id} disabled={slot.max_capacity <= slot.booked_count}>
      {rideType ? slot.time_window : `${slot.ride_type} · ${slot.time_window}`} · {slot.max_capacity - slot.booked_count} seats left
    </option>)

  return <section className="booking-page">
    <div className="page-heading"><span className="eyebrow">A DAY WELL SPENT</span><h1>Make a little<br /><em>wild time.</em></h1><p>Choose a date, pick your pace, and we’ll take care of the rest.</p></div>
    <div className="booking-layout">
      <div className="booking-art"><div className="booking-art-text"><span>YOUR WILDEST<br />DAY OUT</span><b>starts here.</b></div><span className="booking-art-sun">✳</span><div className="booking-art-foot">GOOD FOR THE SOUL. GREAT FOR THE WILD.</div></div>
      <form className="booking-form" onSubmit={submit}>
        <span className="eyebrow">01 — BUILD YOUR VISIT</span><h2>What sounds good?</h2>
        <div className="choice-row booking-choice-row">
          <button type="button" className={kind === 'ENTRY_TICKET' ? 'choice selected' : 'choice'} onClick={() => setKind('ENTRY_TICKET')}><span>🌿</span><b>Zoo entry</b><small>From ₹40 / guest</small></button>
          <button type="button" className={kind === 'RIDE' ? 'choice selected' : 'choice'} onClick={() => setKind('RIDE')}><span>🚙</span><b>Single ride</b><small>From ₹80 / seat</small></button>
          <button type="button" className={kind === 'RIDE_COMBO' ? 'choice selected' : 'choice'} onClick={() => setKind('RIDE_COMBO')}><span>✳</span><b>All 3 rides</b><small>Save 15%</small></button>
        </div>
        <label>Visit date<input type="date" min={today} value={day} onChange={(e) => { setDay(e.target.value); setSlotId(''); setComboSlots({ BUGGY: '', ELEPHANT: '', CAMEL: '' }) }} required /></label>
        {kind === 'RIDE' && <label>Ride slot<select value={slotId} onChange={(e) => setSlotId(e.target.value)} required><option value="">Select a ride and time</option>{slotOptions()}</select></label>}
        {kind === 'RIDE_COMBO' && <div className="combo-slot-list">{['BUGGY', 'ELEPHANT', 'CAMEL'].map((ride) => <label key={ride}>{ride === 'BUGGY' ? 'Buggy' : ride === 'ELEPHANT' ? 'Elephant' : 'Camel'} time slot<select value={comboSlots[ride]} onChange={(e) => setComboSlots({ ...comboSlots, [ride]: e.target.value })} required><option value="">Choose {ride.toLowerCase()} time</option>{slotOptions(ride)}</select></label>)}</div>}
        <div className="visitor-counts"><span className="eyebrow">VISITORS · UP TO 10 PER BOOKING</span>
          <label>Domestic adults<input type="number" min="0" max="10" value={party.domestic_adults} onChange={(e) => changeParty('domestic_adults', e.target.value)} /></label>
          <label>Domestic children<input type="number" min="0" max="10" value={party.domestic_children} onChange={(e) => changeParty('domestic_children', e.target.value)} /></label>
          <label>Foreign visitors<input type="number" min="0" max="10" value={party.foreign_visitors} onChange={(e) => changeParty('foreign_visitors', e.target.value)} /></label>
        </div>
        <p className="fine-print price-note">Zoo entry: adults ₹60, children ₹40, foreign visitors ₹180. Rides per seat: buggy ₹120 / ₹360, elephant and camel ₹80 / ₹240 (domestic / foreign).</p>
        {error && <div className="alert-error">{error}</div>}{message && <div className="alert-success">{message}</div>}
        {kind === 'RIDE_COMBO' && comboReady && <div className="total-line"><span>Three-ride subtotal · 15% off</span><strong>−{formatINR(comboDiscount)}</strong></div>}
        <div className="total-line"><span>{kind === 'RIDE_COMBO' ? 'Combo total' : 'Total today'}</span><strong>{formatINR(total)}</strong></div>
        <button className="button button-dark button-wide" disabled={loading || partySize < 1 || partySize > 10 || (kind === 'RIDE' && !slotId) || (kind === 'RIDE_COMBO' && !comboReady)}>{loading ? 'Booking…' : user ? 'Reserve my visit' : 'Sign in to book'} <span>↗</span></button>
        <small className="fine-print">Each confirmed entry or ride creates a scannable QR pass.</small>
      </form>
    </div>
    <div className="slot-strip"><span>THREE WAYS TO ROAM</span><b>Buggy rides</b><i>✳</i><b>Elephant encounters</b><i>✳</i><b>Camel trails</b><i>✳</i><b>Room to wander</b></div>
  </section>
}
