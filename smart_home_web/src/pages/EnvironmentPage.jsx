import { Link } from 'react-router-dom'
import { AppHeader, ConnPill, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'

export default function EnvironmentPage() {
  const { state, windowLabel } = useMockState()
  return (
    <Shell>
      <AppHeader title="환경 모니터" backTo="/devices" right={<ConnPill />} />
      <main className="app-main">
        <section className="card flex-gap">
          <img src="/assets/ai-character.png" alt="" className="pixel-char pixel-char--sm" style={{ borderRadius: 14 }} />
          <div>
            <p className="label-pixel muted" style={{ margin: '0 0 4px' }}>AI INSIGHT</p>
            <p style={{ margin: 0, fontWeight: 600, color: 'var(--primary)' }}>
              실내 환경은 안정적이에요. 창문은 {windowLabel()} 상태입니다.
            </p>
          </div>
        </section>
        <section className="metric-row">
          <div className="metric"><div className="muted" style={{ fontSize: 12, marginBottom: 6 }}>온도</div><div className="value">{state.temp}°C</div></div>
          <div className="metric"><div className="muted" style={{ fontSize: 12, marginBottom: 6 }}>습도</div><div className="value">{state.humidity}%</div></div>
          <div className="metric"><div className="muted" style={{ fontSize: 12, marginBottom: 6 }}>날씨·빗물</div><div className="value" style={{ fontSize: 18 }}>{state.rain ? '비 감지' : '맑음'}</div></div>
          <div className="metric"><div className="muted" style={{ fontSize: 12, marginBottom: 6 }}>조도</div><div className="value" style={{ fontSize: 18 }}>Bright</div></div>
        </section>
        <section className="card">
          <h3 style={{ margin: '0 0 8px', color: 'var(--primary)' }}>키트 센서</h3>
          <p className="muted" style={{ margin: 0, fontSize: 13, lineHeight: 1.5 }}>DHT11·CDS는 교육 키트에 있습니다. 1차 자동화 범위 밖이지만 모니터에서 값을 보여 줄 수 있어요.</p>
        </section>
        <Link className="btn btn-secondary btn-block" to="/window">자동창문 상세로</Link>
      </main>
    </Shell>
  )
}
