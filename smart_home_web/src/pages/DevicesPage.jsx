import { Link } from 'react-router-dom'
import { AppHeader, ConnPill, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'

function DeviceRow({ to, icon, title, sub, badge, purple }) {
  return (
    <Link className="card" to={to} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
      <div className="flex-gap">
        <div style={{ width: 44, height: 44, borderRadius: 12, background: 'var(--surface-container)', display: 'grid', placeItems: 'center' }}>
          <span className="material-symbols-outlined">{icon}</span>
        </div>
        <div>
          <strong style={{ color: 'var(--primary)' }}>{title}</strong>
          <div className="muted" style={{ fontSize: 12 }}>{sub}</div>
        </div>
      </div>
      <span className={`status-badge${purple ? ' purple' : ''}`}>{badge}</span>
    </Link>
  )
}

export default function DevicesPage() {
  const { doorLabel, windowLabel, packageLabel, ledLabel, alarmLabel, state } = useMockState()
  return (
    <Shell>
      <AppHeader showNotif right={<ConnPill />} />
      <main className="app-main">
        <section>
          <h2 className="headline-lg" style={{ marginBottom: 12 }}>전체 기기</h2>
        </section>
        <section style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <DeviceRow to="/door" icon="door_front" title="자동문" sub="비밀번호 · PIR 안전 닫힘" badge={doorLabel()} />
          <DeviceRow to="/window" icon="window" title="자동창문" sub="빗물 감지 자동 닫힘" badge={windowLabel()} />
          <DeviceRow to="/package" icon="package_2" title="택배 감지" sub="초음파 도착·수거" badge={packageLabel()} purple />
          <DeviceRow to="/light" icon="lightbulb" title="조명" sub="색상 · 예약 · 타이머" badge={ledLabel()} />
          <DeviceRow to="/alarm" icon="notifications" title="알람" sub="타이머 · 무음" badge={alarmLabel()} />
          <DeviceRow to="/environment" icon="thermostat" title="환경 모니터" sub="온도 · 습도 · 조도" badge={`${state.temp}°C`} />
          <Link className="card" to="/ai" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div className="flex-gap">
              <img src="/assets/ai-character.png" alt="" className="pixel-char" style={{ width: 44, height: 44, borderRadius: 12 }} />
              <div>
                <strong style={{ color: 'var(--primary)' }}>OLED AI 비서</strong>
                <div className="muted" style={{ fontSize: 12 }}>픽셀 캐릭터 표정</div>
              </div>
            </div>
            <span className="status-badge">ONLINE</span>
          </Link>
        </section>
      </main>
    </Shell>
  )
}
