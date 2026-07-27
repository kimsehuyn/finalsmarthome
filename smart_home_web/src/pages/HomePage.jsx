import { Link } from 'react-router-dom'
import { AppHeader, ConnPill, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'

export default function HomePage() {
  const { aiStatus, doorLabel, windowLabel, packageLabel, ledLabel, alarmLabel, state } = useMockState()
  return (
    <Shell>
      <AppHeader
        showNotif
        showSettings
        right={<ConnPill />}
      />
      <main className="app-main">
        <section className="hero-gradient">
          <div className="row-between">
            <span className="pixel-char-stage pixel-char-stage--md">
              <span className="pixel-char-float">
                <img
                  className="pixel-char pixel-char--md pixel-char--open"
                  src="/assets/ai-character-clear.png"
                  alt="픽셀 캐릭터"
                />
                <img
                  className="pixel-char pixel-char--md pixel-char--blink"
                  src="/assets/ai-character-blink-clear.png"
                  alt=""
                  aria-hidden="true"
                />
              </span>
            </span>
            <span className="label-pixel" style={{ opacity: 0.85 }}>PIXEL ASSISTANT</span>
          </div>
          <div>
            <p className="body-lg" style={{ margin: '0 0 8px', opacity: 0.95 }}>{aiStatus}</p>
            <Link className="btn btn-primary" to="/ai" style={{ background: '#fff', color: 'var(--primary-container)' }}>
              AI 호출하기
            </Link>
          </div>
        </section>

        <section>
          <div className="row-between" style={{ marginBottom: 12 }}>
            <h2 className="headline-md" style={{ color: 'var(--primary)' }}>바로 제어</h2>
            <Link to="/devices" className="muted" style={{ fontWeight: 600, fontSize: 13 }}>전체 보기</Link>
          </div>
          <div className="device-grid">
            <Link className="device-tile" to="/door">
              <div className="icon"><span className="material-symbols-outlined">door_front</span></div>
              <div>
                <h3>자동문</h3>
                <span className="status-badge">{doorLabel()}</span>
              </div>
            </Link>
            <Link className="device-tile" to="/window">
              <div className="icon"><span className="material-symbols-outlined">window</span></div>
              <div>
                <h3>자동창문</h3>
                <span className="status-badge">{windowLabel()}</span>
              </div>
            </Link>
            <Link className="device-tile" to="/package">
              <div className="icon"><span className="material-symbols-outlined">package_2</span></div>
              <div>
                <h3>택배 감지</h3>
                <span className="status-badge purple">{packageLabel()}</span>
              </div>
            </Link>
            <Link className="device-tile" to="/environment">
              <div className="icon"><span className="material-symbols-outlined">thermostat</span></div>
              <div>
                <h3>환경</h3>
                <span className="status-badge">{state.temp}°C</span>
              </div>
            </Link>
            <Link className="device-tile" to="/light">
              <div className="icon"><span className="material-symbols-outlined">lightbulb</span></div>
              <div>
                <h3>조명</h3>
                <span className="status-badge">{ledLabel()}</span>
              </div>
            </Link>
            <Link className="device-tile" to="/alarm">
              <div className="icon"><span className="material-symbols-outlined">notifications</span></div>
              <div>
                <h3>알람</h3>
                <span className="status-badge">{alarmLabel()}</span>
              </div>
            </Link>
          </div>
        </section>

        <section className="suggestion-card">
          <p className="label-pixel" style={{ margin: '0 0 8px', opacity: 0.9 }}>AI SUGGESTION</p>
          <p className="body-lg" style={{ margin: '0 0 14px' }}>
            비가 오면 창문을 자동으로 닫아요. 택배 도착 시 OLED와 알림으로 알려 드려요.
          </p>
          <Link className="btn" to="/activity" style={{ background: 'rgba(255,255,255,.2)', color: '#fff', border: '1px solid rgba(255,255,255,.35)' }}>
            활동 기록 보기
          </Link>
        </section>
      </main>
    </Shell>
  )
}
