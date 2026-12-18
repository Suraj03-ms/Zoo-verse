import { useState } from 'react'
import DemoLoginBanner from '../components/DemoLoginBanner'

export default function LoginRegister({ onLogin, onRegister, onDemo, busy, error }) {
  const [registering, setRegistering] = useState(false)
  const [form, setForm] = useState({ full_name: '', email: '', password: '', visitor_type: 'INDIAN' })
  const submit = (event) => {
    event.preventDefault()
    registering ? onRegister(form) : onLogin({ email: form.email, password: form.password })
  }
  const change = (event) => setForm({ ...form, [event.target.name]: event.target.value })
  return <section className="auth-page"><div className="auth-intro"><span className="eyebrow">WELCOME TO THE WILD SIDE</span><h1>Good to have<br /><em>you here.</em></h1><p>Your tickets, passes, and favorite animal stories all in one place.</p><div className="auth-doodle">✳ <span>SEE YOU<br />OUT THERE</span></div></div><div className="auth-card"><span className="eyebrow">{registering ? 'START YOUR STORY' : 'COME ON IN'}</span><h2>{registering ? 'Create an account' : 'Sign in'}</h2><p>{registering ? 'It only takes a moment.' : 'Your next great day is just ahead.'}</p>{error && <div className="alert-error">{error}</div>}<form onSubmit={submit} className="form-stack">{registering && <><label>Your name<input name="full_name" required minLength="2" value={form.full_name} onChange={change} placeholder="Jamie Parker" /></label><label>Visitor type<select name="visitor_type" value={form.visitor_type} onChange={change}><option value="INDIAN">Indian visitor</option><option value="FOREIGN">Foreign visitor</option></select><small>Animal subscriptions are available to Indian visitors.</small></label></>}<label>Email address<input name="email" type="email" required value={form.email} onChange={change} placeholder="you@example.com" /></label><label>Password<input name="password" type="password" required minLength={registering ? 8 : 1} value={form.password} onChange={change} placeholder="••••••••" /></label><button className="button button-dark button-wide" disabled={busy}>{busy ? 'One moment…' : registering ? 'Create account' : 'Sign in'} <span>↗</span></button></form><button className="text-button auth-toggle" onClick={() => setRegistering(!registering)}>{registering ? 'Already have an account? Sign in' : 'New around here? Create an account'}</button><div className="auth-divider"><span>OR JUMP RIGHT IN</span></div><DemoLoginBanner onDemo={onDemo} busy={busy} /></div></section>
}
