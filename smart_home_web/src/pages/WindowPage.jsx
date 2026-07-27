import { AppHeader, ConnPill, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'

export default function WindowPage() {
  const { windowLabel, state, applyCommand } = useMockState()
  return (
    <Shell>
      <AppHeader title="자동창문" backTo="/devices" right={<ConnPill />} />
      <main className="app-main">
        <section className="card" style={{ textAlign: 'center' }}>
          <div className="illust-box" style={{ marginBottom: 16, background: 'linear-gradient(180deg,#e3f2fd,#fff)' }}>
            <span className="material-symbols-outlined" style={{ fontSize: 72, color: '#1565c0' }}>window</span>
          </div>
          <p className="label-pixel muted" style={{ margin: '0 0 4px' }}>WINDOW</p>
          <p className="headline-md" style={{ color: 'var(--primary)' }}>{windowLabel()}</p>
          <p className="muted" style={{ margin: '8px 0 0' }}>{state.rain ? '비 감지' : '맑음'}</p>
        </section>
        <section className="btn-row">
          <button type="button" className="btn btn-primary" data-command="WINDOW_OPEN" onClick={() => applyCommand('WINDOW_OPEN')}>창문 열기</button>
          <button type="button" className="btn btn-secondary" data-command="WINDOW_CLOSE" onClick={() => applyCommand('WINDOW_CLOSE')}>창문 닫기</button>
        </section>
        <section className="suggestion-card">
          <p className="label-pixel" style={{ margin: '0 0 6px' }}>AI Recommendation</p>
          <h4 style={{ margin: '0 0 12px', fontSize: 17, lineHeight: 1.4 }}>
            비가 감지되면 창문을 0°로 닫아요. 비가 그쳐도 자동으로 다시 열지 않아요.
          </h4>
          <div className="btn-row">
            <button type="button" className="btn" style={{ background: 'rgba(255,255,255,.2)', color: '#fff' }} data-command="RAIN_DEMO_ON" onClick={() => applyCommand('RAIN_DEMO_ON')}>비 감지 데모</button>
            <button type="button" className="btn" style={{ background: 'rgba(255,255,255,.2)', color: '#fff' }} data-command="RAIN_DEMO_OFF" onClick={() => applyCommand('RAIN_DEMO_OFF')}>맑음 데모</button>
          </div>
        </section>
      </main>
    </Shell>
  )
}
