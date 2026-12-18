import { useEffect, useState } from 'react'
import { api } from '../api/axiosClient'

const portraits = ['🦁', '🐘', '🦊', '🦒', '🐼', '🦦']

function AnimalPortrait({ animal, index }) {
  const [imageFailed, setImageFailed] = useState(false)
  const showImage = animal.image_url && !imageFailed
  return <div className={`animal-portrait${showImage ? ' has-image' : ''}`}>
    <span className="animal-fallback" aria-hidden="true">{portraits[index % portraits.length]}</span>
    {showImage && <img src={animal.image_url} alt={`${animal.name}, ${animal.species}`} onError={() => setImageFailed(true)} />}
    <small>MEET {animal.name.toUpperCase()}</small>
  </div>
}

export default function AdoptAnimal({ user, onLogin, onSubscribed }) {
  const [animals, setAnimals] = useState([])
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)
  const [success, setSuccess] = useState('')
  useEffect(() => { api('/animals').then(setAnimals).catch((e) => setError(e.message)) }, [])
  async function subscribe(id, name) {
    if (!user) return onLogin()
    setBusyId(id); setError(''); setSuccess('')
    try {
      await api('/subscriptions', { method: 'POST', body: { animal_id: id } })
      setSuccess(`${name} is now part of your story. Your 30-day pass is waiting in My passes.`)
      onSubscribed()
    } catch (e) { setError(e.message) } finally { setBusyId(null) }
  }
  return <section className="animals-page"><div className="page-heading animal-heading"><span className="eyebrow">CARE THAT COMES FULL CIRCLE</span><h1>Pick a favorite.<br /><em>Make a difference.</em></h1><p>Monthly support helps fund food, habitat care, and the little things that make a big difference.</p></div>{error && <div className="alert-error">{error}</div>}{success && <div className="alert-success">{success}</div>}{user?.visitor_type === 'FOREIGN' && <div className="alert-error">Animal subscriptions are available to Indian visitors only.</div>}<div className="animal-grid">{animals.map((animal, index) => <article className={`animal-card animal-${index % 3}`} key={animal.id}><AnimalPortrait animal={animal} index={index} /><div className="animal-details"><span className="eyebrow">{animal.species}</span><h2>{animal.name}</h2><p>{animal.description || 'Your monthly care helps this animal thrive.'}</p><div className="animal-foot"><strong>₹{Number(animal.monthly_fee).toLocaleString('en-IN')}<small> / month</small></strong>{user?.visitor_type !== 'FOREIGN' && <button className="button button-dark button-small" disabled={busyId === animal.id} onClick={() => subscribe(animal.id, animal.name)}>{busyId === animal.id ? 'Joining…' : 'Support ' + animal.name} <span>↗</span></button>}</div></div></article>)}</div><div className="care-note"><span>✳</span><p><strong>Closer care, every month.</strong><br />Each subscription creates one monthly QR pass, good for 30 days of visits.</p><button className="text-button" onClick={() => document.getElementById('care-details')?.scrollIntoView({ behavior: 'smooth' })}>How it works ↓</button></div><div id="care-details" className="how-it-works"><span className="eyebrow">THREE SIMPLE STEPS</span><h2>Care you can see.</h2><p>Choose an animal, join their monthly care circle, then bring your pass along for a visit. Your support stays close to the animals.</p></div></section>
}
