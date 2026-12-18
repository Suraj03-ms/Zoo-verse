import { useState } from 'react'
import ProtectedRoute from '../../components/ProtectedRoute'
import { api } from '../../api/axiosClient'

export default function VerifyPass({ user, onLogin }) {
  const [token, setToken] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(e) { e.preventDefault(); setBusy(true); setResult(null); setError(''); try { setResult(await api('/admin/verify', { method: 'POST', body: { token: token.trim() } })) } catch (e) { setError(e.message) } finally { setBusy(false) } }
  return <ProtectedRoute admin onLogin={onLogin}><section className="verify-page"><div className="verify-graphic"><span className="verify-top">ZOOVERSE · GATE ENTRY</span><span className="verify-code">▦</span><span className="verify-caption">ONE PASS.<br />ONE WILD DAY.</span><span className="verify-orbit">✳</span></div><div className="verify-content"><span className="eyebrow">WELCOME THEM IN</span><h1>Check their<br /><em>wild card.</em></h1><p>Scan the guest’s QR with your device, or paste their pass token below to check it in.</p><form onSubmit={submit} className="form-stack"><label>Pass token<input required value={token} onChange={(e) => setToken(e.target.value)} placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" /></label><button className="button button-dark button-wide" disabled={busy}>{busy ? 'Checking…' : 'Verify & check in'} <span>↗</span></button></form>{error && <div className="alert-error verify-result">{error}</div>}{result && <div className="alert-success verify-result"><strong>{result.message}</strong><br />{result.owner_name} · {result.pass_category?.replaceAll('_', ' ')}<br />Valid through {result.valid_until}</div>}</div></section></ProtectedRoute>
}
