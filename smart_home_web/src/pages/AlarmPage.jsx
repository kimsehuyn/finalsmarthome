import { useEffect, useState } from 'react'
import { AppHeader, ConnPill, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'

function formatRemain(ms) {
  if (ms <= 0) return '곧 울림'
  const total = Math.ceil(ms / 1000)
  const m = Math.floor(total / 60)
  const s = total % 60
  if (m <= 0) return `${s}초 남음`
  return `${m}분 ${String(s).padStart(2, '0')}초 남음`
}

export default function AlarmPage() {
  const { state, alarmLabel, applyCommand } = useMockState()
  const ringing = state.alarmOn
  const [now, setNow] = useState(Date.now())
  const [minutes, setMinutes] = useState('10')

  useEffect(() => {
    if (!state.alarmTimerUntil) return undefined
    const id = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(id)
  }, [state.alarmTimerUntil])

  const timerRemain = state.alarmTimerUntil ? state.alarmTimerUntil - now : 0
  const pending = !!state.alarmTimerUntil && !ringing

  const saveTimer = () => {
    const m = Math.max(1, Math.min(1440, Math.floor(Number(minutes) || 0)))
    setMinutes(String(m))
    applyCommand('ALARM_TIMER', { minutes: m })
  }
  return (
    <Shell>
      <AppHeader title="알람" backTo="/devices" right={<ConnPill />} />
      <main className="app-main">
        <section className="card" style={{ textAlign: 'center' }}>
          <div
            className="illust-box"
            style={{
              marginBottom: 16,
              background: ringing
                ? 'linear-gradient(180deg, #ffebee, #fff)'
                : pending
                  ? 'linear-gradient(180deg, #fff8e1, #fff)'
                  : 'var(--surface-container)',
            }}
          >
            <span
              className="material-symbols-outlined"
              style={{
                fontSize: 72,
                color: ringing ? 'var(--error)' : pending ? '#f9a825' : 'var(--on-surface-variant)',
                fontVariationSettings: ringing ? '"FILL" 1' : undefined,
              }}
            >
              {ringing ? 'notifications_active' : pending ? 'schedule' : 'notifications'}
            </span>
          </div>
          <p className="label-pixel muted" style={{ margin: '0 0 4px' }}>PIEZO BUZZER</p>
          <p className="headline-md" style={{ color: ringing ? 'var(--error)' : 'var(--primary)' }}>
            {pending ? `예약 · ${formatRemain(timerRemain)}` : alarmLabel()}
          </p>
          <p className="muted" style={{ margin: '8px 0 0', fontSize: 13 }}>
            피에조 부저 · {ringing ? '울리는 중' : pending ? '타이머 대기' : '대기'}
          </p>
        </section>

        {ringing ? (
          <button type="button" className="btn btn-danger btn-block" onClick={() => applyCommand('ALARM_STOP')}>
            알람 정지
          </button>
        ) : (
          <section className="btn-row">
            <button type="button" className="btn btn-primary" onClick={() => applyCommand('ALARM_TRIGGER')}>
              알람 울리기
            </button>
            <button type="button" className="btn btn-secondary" onClick={() => applyCommand('ALARM_BEEP')}>
              삐 테스트
            </button>
          </section>
        )}

        <section className="card">
          <h3 style={{ margin: '0 0 4px', color: 'var(--primary)' }}>몇 분 뒤 알람 울리기</h3>
          <p className="muted" style={{ margin: '0 0 12px', fontSize: 13 }}>
            원하는 분을 입력한 뒤 저장하세요
          </p>
          <label className="schedule-row">
            <span className="muted" style={{ fontSize: 13 }}>분</span>
            <input
              className="field-input"
              type="number"
              min={1}
              max={1440}
              inputMode="numeric"
              value={minutes}
              onChange={(e) => setMinutes(e.target.value)}
              aria-label="몇 분 뒤 알람"
            />
            <button type="button" className="btn btn-secondary" style={{ padding: '10px 14px' }} onClick={saveTimer}>
              저장
            </button>
          </label>
          {pending ? (
            <p className="muted" style={{ margin: '0', fontSize: 12 }}>
              {formatRemain(timerRemain)} 후 울림
              <button type="button" className="link-btn" onClick={() => applyCommand('ALARM_TIMER', { minutes: 0 })}>
                취소
              </button>
            </p>
          ) : null}
        </section>

        <button type="button" className="btn btn-secondary btn-block" onClick={() => applyCommand('ALARM_MUTE')}>
          무음
        </button>

        <section className="card">
          <h3 style={{ margin: '0 0 12px', color: 'var(--primary)' }}>최근 이벤트</h3>
          <div className="list-item">
            <div className="avatar"><span className="material-symbols-outlined">volume_up</span></div>
            <div>
              <strong>BUZZER_READY</strong>
              <div className="muted" style={{ fontSize: 12 }}>GPIO 부저 · 짧은 비프 / 연속 알람</div>
            </div>
          </div>
          <div className="list-item">
            <div className="avatar"><span className="material-symbols-outlined">{pending ? 'schedule' : 'volume_off'}</span></div>
            <div>
              <strong>{pending ? 'TIMER_SET' : ringing ? 'RINGING' : 'IDLE'}</strong>
              <div className="muted" style={{ fontSize: 12 }}>
                {pending
                  ? `${formatRemain(timerRemain)} 후 울림`
                  : ringing
                    ? '무음 버튼으로 끌 수 있어요'
                    : '대기 중 · 타이머나 즉시 울리기를 쓸 수 있어요'}
              </div>
            </div>
          </div>
        </section>
      </main>
    </Shell>
  )
}
