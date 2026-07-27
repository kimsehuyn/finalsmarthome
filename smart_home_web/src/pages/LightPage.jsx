import { useEffect, useState } from 'react'
import { AppHeader, ConnPill, Shell } from '../components/Layout'
import { LED_COLORS, ledColorHex, useMockState } from '../context/MockState'

function formatRemain(ms) {
  if (ms <= 0) return '곧 꺼짐'
  const total = Math.ceil(ms / 1000)
  const m = Math.floor(total / 60)
  const s = total % 60
  if (m <= 0) return `${s}초 남음`
  return `${m}분 ${String(s).padStart(2, '0')}초 남음`
}

export default function LightPage() {
  const { state, ledLabel, applyCommand } = useMockState()
  const on = state.ledOn
  const level = state.ledLevel ?? 70
  const color = state.ledColor || 'warm'
  const hex = ledColorHex(color)
  const [onAt, setOnAt] = useState(state.ledOnAt || '')
  const [offAt, setOffAt] = useState(state.ledOffAt || '')
  const [timerMinutes, setTimerMinutes] = useState('30')
  const [now, setNow] = useState(Date.now())

  useEffect(() => {
    setOnAt(state.ledOnAt || '')
    setOffAt(state.ledOffAt || '')
  }, [state.ledOnAt, state.ledOffAt])

  useEffect(() => {
    if (!state.ledTimerUntil) return undefined
    const id = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(id)
  }, [state.ledTimerUntil])

  const timerRemain = state.ledTimerUntil ? state.ledTimerUntil - now : 0

  return (
    <Shell>
      <AppHeader title="조명" backTo="/devices" right={<ConnPill />} />
      <main className="app-main">
        <section className="card" style={{ textAlign: 'center' }}>
          <div
            className="illust-box"
            style={{
              marginBottom: 16,
              background: on
                ? `radial-gradient(circle at 50% 40%, ${hex}55, var(--surface-container))`
                : 'var(--surface-container)',
            }}
          >
            <span
              className="material-symbols-outlined"
              style={{
                fontSize: 72,
                color: on ? hex : 'var(--on-surface-variant)',
                fontVariationSettings: on ? '"FILL" 1' : undefined,
              }}
            >
              {on ? 'lightbulb' : 'lightbulb_outline'}
            </span>
          </div>
          <p className="label-pixel muted" style={{ margin: '0 0 4px' }}>RGB LED</p>
          <p className="headline-md" style={{ color: 'var(--primary)' }}>{ledLabel()}</p>
          <p className="muted" style={{ margin: '8px 0 0', fontSize: 13 }}>
            밝기 {on ? `${level}%` : '—'}
            {state.ledTimerUntil ? ` · 타이머 ${formatRemain(timerRemain)}` : ''}
          </p>
        </section>

        <section className="btn-row">
          <button type="button" className="btn btn-primary" onClick={() => applyCommand('LED_ON')}>
            켜기
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => applyCommand('LED_OFF')}>
            끄기
          </button>
        </section>

        <section className="card">
          <h3 style={{ margin: '0 0 12px', color: 'var(--primary)' }}>색 정하기</h3>
          <div className="color-swatch-row" role="listbox" aria-label="조명 색">
            {LED_COLORS.map((c) => (
              <button
                key={c.id}
                type="button"
                className={`color-swatch${color === c.id ? ' is-active' : ''}`}
                style={{ background: c.hex }}
                aria-label={c.label}
                aria-selected={color === c.id}
                title={c.label}
                onClick={() => applyCommand('LED_COLOR', { color: c.id })}
              />
            ))}
          </div>
          <p className="muted" style={{ margin: '10px 0 0', fontSize: 12 }}>
            {LED_COLORS.find((c) => c.id === color)?.label || '색상'}
          </p>
        </section>

        <section className="card">
          <h3 style={{ margin: '0 0 12px', color: 'var(--primary)' }}>밝기</h3>
          <div className="chip-row">
            <button type="button" className={`chip${on && level <= 35 ? ' is-active' : ''}`} onClick={() => applyCommand('LED_DIM')}>
              약하게
            </button>
            <button type="button" className={`chip${on && level > 35 && level < 85 ? ' is-active' : ''}`} onClick={() => applyCommand('LED_MID')}>
              중간
            </button>
            <button type="button" className={`chip${on && level >= 85 ? ' is-active' : ''}`} onClick={() => applyCommand('LED_BRIGHT')}>
              밝게
            </button>
          </div>
        </section>

        <section className="card">
          <h3 style={{ margin: '0 0 4px', color: 'var(--primary)' }}>조명 알람</h3>
          <p className="muted" style={{ margin: '0 0 14px', fontSize: 13 }}>
            설정한 시간에 켜기·끄기, 또는 몇 분 뒤 자동 끄기
          </p>

          <label className="schedule-row">
            <span className="muted" style={{ fontSize: 13 }}>켜기</span>
            <input
              className="field-input"
              type="time"
              value={onAt}
              onChange={(e) => setOnAt(e.target.value)}
              aria-label="켜기 예약 시각"
            />
            <button
              type="button"
              className="btn btn-secondary"
              style={{ padding: '10px 14px' }}
              onClick={() => applyCommand('LED_SCHEDULE_ON', { time: onAt })}
            >
              저장
            </button>
          </label>
          {state.ledOnAt ? (
            <p className="muted" style={{ margin: '-4px 0 12px', fontSize: 12 }}>
              매일 {state.ledOnAt}에 켜짐
              <button type="button" className="link-btn" onClick={() => applyCommand('LED_SCHEDULE_ON', { time: '' })}>
                해제
              </button>
            </p>
          ) : null}

          <label className="schedule-row">
            <span className="muted" style={{ fontSize: 13 }}>끄기</span>
            <input
              className="field-input"
              type="time"
              value={offAt}
              onChange={(e) => setOffAt(e.target.value)}
              aria-label="끄기 예약 시각"
            />
            <button
              type="button"
              className="btn btn-secondary"
              style={{ padding: '10px 14px' }}
              onClick={() => applyCommand('LED_SCHEDULE_OFF', { time: offAt })}
            >
              저장
            </button>
          </label>
          {state.ledOffAt ? (
            <p className="muted" style={{ margin: '-4px 0 12px', fontSize: 12 }}>
              매일 {state.ledOffAt}에 꺼짐
              <button type="button" className="link-btn" onClick={() => applyCommand('LED_SCHEDULE_OFF', { time: '' })}>
                해제
              </button>
            </p>
          ) : null}

          <p style={{ margin: '8px 0 8px', fontSize: 13, fontWeight: 600, color: 'var(--on-surface)' }}>
            몇 분 뒤 끄기
          </p>
          <label className="schedule-row">
            <span className="muted" style={{ fontSize: 13 }}>분</span>
            <input
              className="field-input"
              type="number"
              min={1}
              max={1440}
              inputMode="numeric"
              value={timerMinutes}
              onChange={(e) => setTimerMinutes(e.target.value)}
              aria-label="몇 분 뒤 조명 끄기"
            />
            <button
              type="button"
              className="btn btn-secondary"
              style={{ padding: '10px 14px' }}
              onClick={() => {
                const m = Math.max(1, Math.min(1440, Math.floor(Number(timerMinutes) || 0)))
                setTimerMinutes(String(m))
                applyCommand('LED_TIMER', { minutes: m })
              }}
            >
              저장
            </button>
          </label>
          {state.ledTimerUntil ? (
            <p className="muted" style={{ margin: '0', fontSize: 12 }}>
              {formatRemain(timerRemain)}
              <button type="button" className="link-btn" onClick={() => applyCommand('LED_TIMER', { minutes: 0 })}>
                취소
              </button>
            </p>
          ) : null}
        </section>

        <section className="card">
          <h3 style={{ margin: '0 0 12px', color: 'var(--primary)' }}>안내</h3>
          <p className="muted" style={{ margin: 0, fontSize: 13, lineHeight: 1.45 }}>
            키트 RGB LED로 색·밝기·예약을 제어하는 목업이에요. 나중에 ESP32 `command_manager`와 연결됩니다.
          </p>
        </section>
      </main>
    </Shell>
  )
}
