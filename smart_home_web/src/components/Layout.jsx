import { createContext, useContext, useEffect, useRef, useState } from 'react'
import { NavLink } from 'react-router-dom'
import { useMockState } from '../context/MockState'
import VoiceCommandSheet from './VoiceCommandSheet'

const OpenVoiceContext = createContext(() => {})

/** 하단 AI FAB / 홈 CTA에서 음성 명령 시트 열기 */
export function useOpenVoice() {
  return useContext(OpenVoiceContext)
}

export function ConnPill() {
  const { state, bleLink } = useMockState()
  return (
    <span className={`conn-pill${state.connected || bleLink ? '' : ' is-off'}`}>
      <span className="dot" />
      {bleLink ? 'BLE 연결됨' : state.connected ? 'ESP32 연결됨' : '연결 끊김'}
    </span>
  )
}

function RenameHomeDialog({ open, initialName, onClose, onSave }) {
  const [value, setValue] = useState(initialName)
  const inputRef = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    setValue(initialName)
    const t = window.setTimeout(() => {
      inputRef.current?.focus()
      inputRef.current?.select()
    }, 50)
    return () => window.clearTimeout(t)
  }, [open, initialName])

  if (!open) return null

  const submit = (e) => {
    e?.preventDefault()
    onSave(value)
    onClose()
  }

  return (
    <div className="rename-overlay" role="dialog" aria-modal="true" aria-label="집 이름 변경">
      <button type="button" className="rename-backdrop" aria-label="닫기" onClick={onClose} />
      <form className="rename-sheet" onSubmit={submit}>
        <p className="label-pixel muted" style={{ margin: '0 0 8px' }}>HOME NAME</p>
        <h2 className="headline-md" style={{ margin: '0 0 12px', color: 'var(--primary)' }}>
          집 이름 바꾸기
        </h2>
        <input
          ref={inputRef}
          className="field-input"
          value={value}
          maxLength={20}
          onChange={(e) => setValue(e.target.value)}
          placeholder="우리집 AI"
          aria-label="집 이름"
        />
        <p className="muted" style={{ margin: '8px 0 0', fontSize: 12 }}>
          왼쪽 위 제목에 보여요 · 최대 20자
        </p>
        <div className="btn-row" style={{ marginTop: 16 }}>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            취소
          </button>
          <button type="submit" className="btn btn-primary">
            저장
          </button>
        </div>
      </form>
    </div>
  )
}

/** title을 생략하면 저장된 집 이름이 나오고, 탭해서 변경할 수 있습니다. */
export function AppHeader({ title, backTo, showNotif, showSettings, right }) {
  const { state, setHomeName } = useMockState()
  const [renameOpen, setRenameOpen] = useState(false)
  const isBrand = title === undefined
  const displayTitle = isBrand ? state.homeName || '우리집 AI' : title

  return (
    <>
      <header className="app-header">
        <div className="back-row">
          {backTo ? (
            <NavLink to={backTo} aria-label="뒤로">
              <span className="material-symbols-outlined">arrow_back</span>
            </NavLink>
          ) : null}
          {isBrand ? (
            <button
              type="button"
              className="home-name-btn"
              onClick={() => setRenameOpen(true)}
              aria-label="집 이름 변경"
              title="탭해서 이름 변경"
            >
              <h1>{displayTitle}</h1>
              <span className="material-symbols-outlined home-name-btn__icon">edit</span>
            </button>
          ) : (
            <h1>{displayTitle}</h1>
          )}
        </div>
        <div className="header-actions">
          {right}
          {showNotif ? (
            <NavLink to="/notifications" aria-label="알림">
              <span className="material-symbols-outlined">notifications</span>
            </NavLink>
          ) : null}
          {showSettings ? (
            <NavLink to="/settings" aria-label="설정">
              <span className="material-symbols-outlined">settings</span>
            </NavLink>
          ) : null}
        </div>
      </header>
      <RenameHomeDialog
        open={renameOpen}
        initialName={state.homeName || '우리집 AI'}
        onClose={() => setRenameOpen(false)}
        onSave={setHomeName}
      />
    </>
  )
}

export function BottomNav({ onOpenVoice }) {
  return (
    <nav className="bottom-nav" aria-label="주요 메뉴">
      <NavLink to="/" end className={({ isActive }) => (isActive ? 'is-active' : undefined)}>
        <span className="material-symbols-outlined">home</span>
        홈
      </NavLink>
      <NavLink to="/devices" className={({ isActive }) => (isActive ? 'is-active' : undefined)}>
        <span className="material-symbols-outlined">devices</span>
        기기
      </NavLink>
      <button type="button" className="nav-ai" aria-label="음성으로 AI에게 명령" onClick={onOpenVoice}>
        <span className="ai-fab">
          <img src="/assets/ai-character.png" alt="" />
        </span>
        <span className="label">AI</span>
      </button>
      <NavLink to="/activity" className={({ isActive }) => (isActive ? 'is-active' : undefined)}>
        <span className="material-symbols-outlined">history</span>
        활동
      </NavLink>
      <NavLink to="/settings" className={({ isActive }) => (isActive ? 'is-active' : undefined)}>
        <span className="material-symbols-outlined">settings</span>
        설정
      </NavLink>
    </nav>
  )
}

export function Shell({ children }) {
  const [voiceOpen, setVoiceOpen] = useState(false)
  return (
    <OpenVoiceContext.Provider value={() => setVoiceOpen(true)}>
      <div className="phone-shell">
        {children}
        <BottomNav onOpenVoice={() => setVoiceOpen(true)} />
        <VoiceCommandSheet open={voiceOpen} onClose={() => setVoiceOpen(false)} />
      </div>
    </OpenVoiceContext.Provider>
  )
}
