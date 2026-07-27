import { AppHeader, Shell } from '../components/Layout'

export default function NotificationsPage() {
  return (
    <Shell>
      <AppHeader title="알림" backTo="/" />
      <main className="app-main">
        <section className="card" style={{ paddingTop: 8, paddingBottom: 8 }}>
          {[
            ['package_2', '택배 도착', 'PACKAGE_ARRIVED · 우선순위 50', 'var(--tertiary-container)'],
            ['umbrella', '비 감지 · 창문 닫힘', 'RAIN_DETECTED · 우선순위 70', '#1565c0'],
            ['lock_clock', '자동문 입력 잠금', 'DOOR_LOCKOUT · 10초', 'var(--error-container)'],
            ['waving_hand', '환영', 'PASSWORD_ACCEPTED · WELCOME'],
          ].map(([icon, title, sub, bg]) => (
            <div className="list-item" key={title}>
              <div className="avatar" style={bg ? { background: bg, color: bg.includes('error') ? 'var(--error)' : '#fff' } : undefined}>
                <span className="material-symbols-outlined">{icon}</span>
              </div>
              <div>
                <strong>{title}</strong>
                <p className="muted" style={{ margin: '4px 0 0', fontSize: 12 }}>{sub}</p>
              </div>
            </div>
          ))}
        </section>
        <p className="muted" style={{ fontSize: 12, textAlign: 'center' }}>원격 푸시는 2차(Wi-Fi)에서 연결됩니다. 지금은 UI 골격입니다.</p>
      </main>
    </Shell>
  )
}
