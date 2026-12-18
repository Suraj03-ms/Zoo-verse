import { useEffect, useState } from 'react'
import ProtectedRoute from '../../components/ProtectedRoute'
import { api } from '../../api/axiosClient'

const blankAnimal = { name: '', species: '', monthly_fee: '', description: '', image_url: '' }
const localDate = () => {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}
const blankSlot = () => ({ ride_type: 'BUGGY', slot_date: localDate(), time_window: '10:00 AM - 10:30 AM', max_capacity: 10 })

export default function ManageZoo({ user, onLogin }) {
  const [animals, setAnimals] = useState([])
  const [slots, setSlots] = useState([])
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [animal, setAnimal] = useState(blankAnimal)
  const [animalEditId, setAnimalEditId] = useState(null)
  const [slot, setSlot] = useState(blankSlot())
  const [slotEditId, setSlotEditId] = useState(null)

  async function reload() {
    try {
      const [animalRows, slotRows] = await Promise.all([api('/animals'), api('/ride-slots')])
      setAnimals(animalRows)
      setSlots(slotRows)
      setError('')
    } catch (e) { setError(e.message) }
  }
  useEffect(() => { if (user?.role === 'ADMIN') reload() }, [user])

  async function submitAnimal(event) {
    event.preventDefault(); setError(''); setNotice('')
    try {
      const body = { ...animal, monthly_fee: Number(animal.monthly_fee) }
      await api(animalEditId ? `/admin/animals/${animalEditId}` : '/admin/animals', { method: animalEditId ? 'PUT' : 'POST', body })
      setAnimal(blankAnimal); setAnimalEditId(null)
      setNotice(animalEditId ? 'Animal details updated.' : 'Animal added to the care collection.')
      await reload()
    } catch (e) { setError(e.message) }
  }

  async function submitSlot(event) {
    event.preventDefault(); setError(''); setNotice('')
    try {
      const body = { ...slot, max_capacity: Number(slot.max_capacity) }
      await api(slotEditId ? `/admin/ride-slots/${slotEditId}` : '/admin/ride-slots', { method: slotEditId ? 'PUT' : 'POST', body })
      setSlot(blankSlot()); setSlotEditId(null)
      setNotice(slotEditId ? 'Ride slot details updated.' : 'Ride slot is open for booking.')
      await reload()
    } catch (e) { setError(e.message) }
  }

  function editAnimal(item) {
    setAnimalEditId(item.id)
    setAnimal({ name: item.name, species: item.species, monthly_fee: item.monthly_fee, description: item.description || '', image_url: item.image_url || '', is_active: item.is_active })
    window.scrollTo({ top: 350, behavior: 'smooth' })
  }
  function editSlot(item) {
    setSlotEditId(item.id)
    setSlot({ ride_type: item.ride_type, slot_date: item.slot_date, time_window: item.time_window, max_capacity: item.max_capacity })
    window.scrollTo({ top: 350, behavior: 'smooth' })
  }

  return (
    <ProtectedRoute admin onLogin={onLogin}>
      <section className="admin-page">
        <div className="page-heading"><span className="eyebrow">A LITTLE ZOO MAGIC</span><h1>Make room<br /><em>for more.</em></h1><p>Keep the animal collection fresh and make every ride slot count.</p></div>
        {error && <div className="alert-error">{error}</div>}
        {notice && <div className="alert-success">{notice}</div>}
        <div className="manage-grid">
          <form className="manage-card form-stack" onSubmit={submitAnimal}>
            <span className="eyebrow">01 — ANIMAL COLLECTION</span><h2>{animalEditId ? 'Edit animal' : 'Add an animal'}</h2>
            <label>Name<input required value={animal.name} onChange={(e) => setAnimal({ ...animal, name: e.target.value })} /></label>
            <label>Species<input required value={animal.species} onChange={(e) => setAnimal({ ...animal, species: e.target.value })} /></label>
            <label>Monthly care fee (₹)<input required type="number" min="0.01" step="0.01" value={animal.monthly_fee} onChange={(e) => setAnimal({ ...animal, monthly_fee: e.target.value })} /></label>
            <label>Animal image URL (optional)<input type="url" value={animal.image_url} onChange={(e) => setAnimal({ ...animal, image_url: e.target.value })} placeholder="https://example.com/animal-photo.jpg" /><small>Paste a direct link to the image. The photo appears on the Animal Care page.</small></label>
            {animal.image_url && <img className="animal-image-preview" src={animal.image_url} alt="Animal image preview" onError={(e) => { e.currentTarget.style.display = 'none' }} onLoad={(e) => { e.currentTarget.style.display = 'block' }} />}
            <label>About<textarea rows="3" value={animal.description} onChange={(e) => setAnimal({ ...animal, description: e.target.value })} /></label>
            <div className="form-actions"><button className="button button-dark">{animalEditId ? 'Save animal' : 'Add to zoo'} <span>↗</span></button>{animalEditId && <button type="button" className="text-button" onClick={() => { setAnimal(blankAnimal); setAnimalEditId(null) }}>Cancel</button>}</div>
          </form>
          <form className="manage-card form-stack" onSubmit={submitSlot}>
            <span className="eyebrow">02 — RIDE SCHEDULE</span><h2>{slotEditId ? 'Edit ride slot' : 'Open a ride slot'}</h2>
            <label>Ride<select value={slot.ride_type} onChange={(e) => setSlot({ ...slot, ride_type: e.target.value })}>{['BUGGY', 'ELEPHANT', 'CAMEL'].map((ride) => <option key={ride}>{ride}</option>)}</select></label>
            <p className="ride-price-note">Fixed per-seat rates: Buggy ₹120 domestic / ₹360 foreign. Elephant and camel ₹80 domestic / ₹240 foreign.</p>
            <label>Date<input required type="date" min={localDate()} value={slot.slot_date} onChange={(e) => setSlot({ ...slot, slot_date: e.target.value })} /></label>
            <label>Time window<input required value={slot.time_window} onChange={(e) => setSlot({ ...slot, time_window: e.target.value })} /></label>
            <label>Seat capacity<input required type="number" min="1" max="500" value={slot.max_capacity} onChange={(e) => setSlot({ ...slot, max_capacity: e.target.value })} /></label>
            <div className="form-actions"><button className="button button-dark">{slotEditId ? 'Save slot' : 'Create slot'} <span>↗</span></button>{slotEditId && <button type="button" className="text-button" onClick={() => { setSlot(blankSlot()); setSlotEditId(null) }}>Cancel</button>}</div>
          </form>
        </div>
        <div className="admin-lists">
          <section className="animal-roster"><span className="eyebrow">CURRENT CARE COLLECTION</span><div>{animals.map((item) => <span key={item.id}>{item.name} <small>{item.species}</small><button aria-label={`Edit ${item.name}`} onClick={() => editAnimal(item)}>Edit</button></span>)}</div></section>
          <section className="animal-roster"><span className="eyebrow">UPCOMING RIDE SLOTS</span><div>{slots.slice(0, 30).map((item) => <span key={item.id}>{item.ride_type} · {item.slot_date} · {item.time_window} <small>{item.booked_count}/{item.max_capacity} seats · ₹{item.price}/seat domestic</small><button aria-label={`Edit ${item.ride_type} slot ${item.time_window}`} onClick={() => editSlot(item)}>Edit</button></span>)}</div></section>
        </div>
      </section>
    </ProtectedRoute>
  )
}
