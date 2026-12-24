export default function DemoLoginBanner({ onDemo, busy }) {
  return <div className="demo-banner"><span className="demo-spark">✦</span><span><strong>Exploring as a guest?</strong> Jump in with a one-click demo account.</span><button onClick={() => onDemo('user')} disabled={busy}>Try demo visitor <span>→</span></button>{!import.meta.env.PROD && <button className="demo-admin" onClick={() => onDemo('admin')} disabled={busy}>Demo admin</button>}</div>
}
