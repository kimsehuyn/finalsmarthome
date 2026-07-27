import { AppHeader, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'

export default function PackagePage() {
  const { packageLabel, state, applyCommand, bleLink } = useMockState()
  const pkg = state.package
  const arrived = pkg === 'ARRIVED'
  const checking = pkg === 'ARRIVAL_CHECKING'
  const picked = pkg === 'PICKED_UP'
  const uncalibrated = !state.packageBaseline || pkg === 'UNCALIBRATED'

  let arrivalStatus = '비어 있음'
  let arrivalHint = '현관 앞이 비어 있어요'
  let heroTitle = '현관 앞이 비어 있어요'
  if (uncalibrated) {
    arrivalStatus = '미보정'
    arrivalHint = '먼저 기준 거리를 보정하세요'
    heroTitle = '먼저 기준 거리를 보정하세요'
  } else if (checking) {
    arrivalStatus = '도착 확인 중'
    arrivalHint = '거리 변화를 확인하는 중이에요'
    heroTitle = '택배 도착을 확인하는 중…'
  } else if (arrived) {
    arrivalStatus = '택배 도착'
    arrivalHint = '택배가 도착했어요'
    heroTitle = '택배가 도착했어요!'
  } else if (picked) {
    arrivalStatus = '수거됨'
    arrivalHint = '택배를 가져갔어요'
    heroTitle = '택배를 수거했어요'
  }

  return (
    <Shell>
      <AppHeader
        title="택배 감지"
        backTo="/devices"
        right={<span className="status-badge purple">{packageLabel()}</span>}
      />
      <main className="app-main">
        <section className="hero-gradient" style={{ minHeight: 220, background: 'linear-gradient(145deg,var(--tertiary-container),var(--primary-container))' }}>
          <img className="pixel-char" src="/assets/ai-character.png" alt="택배" style={{ width: 96, height: 96 }} />
          <div>
            <h2 style={{ margin: '0 0 6px', fontSize: 22 }}>{heroTitle}</h2>
            <p style={{ margin: 0, opacity: 0.9, fontSize: 14 }}>
              {bleLink ? 'BLE 연결됨 · ' : ''}
              초음파로 도착·수거를 판단합니다.
              {state.packageBaseline && state.packageBaselineCm != null && (
                <> 기준 {Number(state.packageBaselineCm).toFixed(1)}cm</>
              )}
              {state.packageDistanceCm != null && (
                <> · 현재 {Number(state.packageDistanceCm).toFixed(1)}cm</>
              )}
            </p>
          </div>
        </section>
        <section className="btn-row">
          <button type="button" className="btn btn-primary" data-command="PACKAGE_CALIBRATE" onClick={() => applyCommand('PACKAGE_CALIBRATE')}>기준 보정</button>
          <button type="button" className="btn btn-secondary" data-command="PACKAGE_RESET" onClick={() => applyCommand('PACKAGE_RESET')}>초기화</button>
        </section>
        <section className="card">
          <div className="list-item" style={{ margin: 0, alignItems: 'center' }}>
            <div className="avatar"><span className="material-symbols-outlined">package_2</span></div>
            <div style={{ flex: 1 }}>
              <p className="muted" style={{ margin: 0, fontSize: 12 }}>택배 도착 유무</p>
              <p style={{ margin: '4px 0 0', fontWeight: 700, color: arrived ? 'var(--primary)' : undefined }}>
                {arrivalStatus}
              </p>
              <p className="muted" style={{ margin: '4px 0 0', fontSize: 12 }}>{arrivalHint}</p>
            </div>
            <span className={`status-badge${arrived || checking ? ' purple' : ''}`}>{arrivalStatus}</span>
          </div>
        </section>
        <section className="card">
          <h3 style={{ margin: '0 0 12px', color: 'var(--primary)' }}>타임라인</h3>
          <div className="list-item">
            <div className="avatar"><span className="material-symbols-outlined">straighten</span></div>
            <div><p style={{ margin: 0, fontWeight: 700 }}>PACKAGE_CALIBRATE</p><p className="muted" style={{ margin: '4px 0 0', fontSize: 12 }}>빈 공간 기준 거리 저장</p></div>
          </div>
          <div className="list-item">
            <div className="avatar"><span className="material-symbols-outlined">package_2</span></div>
            <div><p style={{ margin: 0, fontWeight: 700 }}>PACKAGE_ARRIVED</p><p className="muted" style={{ margin: '4px 0 0', fontSize: 12 }}>기준보다 1.5cm 짧음 · 3초 · 웹 알림</p></div>
          </div>
          <div className="list-item">
            <div className="avatar"><span className="material-symbols-outlined">check_circle</span></div>
            <div><p style={{ margin: 0, fontWeight: 700 }}>PACKAGE_PICKED_UP</p><p className="muted" style={{ margin: '4px 0 0', fontSize: 12 }}>기준 복귀(±1.5cm) · 5초 · 웹 알림</p></div>
          </div>
        </section>
      </main>
    </Shell>
  )
}
