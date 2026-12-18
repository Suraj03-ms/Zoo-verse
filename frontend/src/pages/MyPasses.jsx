import { useEffect, useState } from 'react'
import ProtectedRoute from '../components/ProtectedRoute'
import QrPassCard from '../components/QrPassCard'
import { api } from '../api/axiosClient'

export default function MyPasses({ user, onLogin }) {
  const [passes, setPasses] = useState([])
  const [error, setError] = useState('')
  useEffect(() => { if (user) api('/passes/mine').then(setPasses).catch((e) => setError(e.message)) }, [user])
  return <ProtectedRoute onLogin={onLogin}><section className="passes-page"><div className="page-heading"><span className="eyebrow">YOUR LITTLE WILD ARCHIVE</span><h1>Ready when<br /><em>you are.</em></h1><p>Keep your passes close. Show the QR at the gate, and let the adventure begin.</p></div>{error && <div className="alert-error">{error}</div>}<div className="pass-list">{passes.length ? passes.map((item) => <QrPassCard key={item.id} pass={item} />) : <div className="empty-state"><span className="empty-icon">✳</span><h2>Your next great day starts here.</h2><p>Book a visit or support an animal to see your first pass.</p></div>}</div></section></ProtectedRoute>
}
