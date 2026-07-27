import { AppHeader, ConnPill, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'

export default function DoorPage() {
  const { doorLabel, state, applyCommand } = useMockState()
  const open = state.door === 'OPEN'
  return (
    <Shell>
      <AppHeader title="자동문" backTo="/devices" right={<ConnPill />} />
      <main className="app-main">
        <section className="card" style={{ textAlign: 'center' }}>
          <div className="illust-box" style={{ marginBottom: 16 }}>
            <span className="material-symbols-outlined" style={{ fontSize: 72, color: open ? 'var(--secondary)' : undefined }}>
              {open ? 'door_open' : 'door_front'}
            </span>
          </div>
          <p className="label-pixel muted" style={{ margin: '0 0 4px' }}>STATUS</p>
          <p className="headline-md" style={{ color: 'var(--primary)' }}>{doorLabel()}</p>
          <p className="muted" style={{ margin: '8px 0 0', fontSize: 13 }}>비밀번호 1-1-1-1 · PIR 안전 닫힘</p>
        </section>
        <section className="btn-row">
          <button type="button" className="btn btn-primary" data-command="DOOR_OPEN" onClick={() => applyCommand('DOOR_OPEN')}>문 열기</button>
          <button type="button" className="btn btn-secondary" data-command="DOOR_CLOSE" onClick={() => applyCommand('DOOR_CLOSE')}>문 닫기</button>
        </section>
        <button type="button" className="btn btn-secondary btn-block" data-command="DOOR_LOCK" onClick={() => applyCommand('DOOR_LOCK')}>잠금</button>
        <section className="card">
          <h3 style={{ margin: '0 0 12px', color: 'var(--primary)' }}>최근 이벤트</h3>
          <div className="list-item">
            <div className="avatar"><span className="material-symbols-outlined">lock</span></div>
            <div><strong>LOCKED</strong><div className="muted" style={{ fontSize: 12 }}>대기 · 터치 입력 가능</div></div>
          </div>
          <div className="list-item">
            <div className="avatar"><span className="material-symbols-outlined">password</span></div>
            <div><strong>PASSWORD_ACCEPTED</strong><div className="muted" style={{ fontSize: 12 }}>성공 시 WELCOME OLED</div></div>
          </div>
          <div className="list-item">
            <div className="avatar"><span className="material-symbols-outlined">sensors</span></div>
            <div><strong>DOOR_PAUSED_BY_MOTION</strong><div className="muted" style={{ fontSize: 12 }}>닫힘 중 움직임 → 정지</div></div>
          </div>
        </section>
      </main>
    </Shell>
  )
}
