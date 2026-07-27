import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AppHeader, ConnPill, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'
import { handleAiTurn } from '../services/aiAssistant'
import { getOpenAiApiKey } from '../services/openaiChat'

const CHAT_KEY = 'smarthome_ai_chat_v1'
const SUGGESTIONS = ['집 상태 어때?', '문 열어줘', '창문 닫아줘', '택배 왔어?']

function loadChat() {
  try {
    const raw = localStorage.getItem(CHAT_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed.slice(-40) : []
  } catch {
    return []
  }
}

function saveChat(messages) {
  try {
    localStorage.setItem(CHAT_KEY, JSON.stringify(messages.slice(-40)))
  } catch {
    /* ignore */
  }
}

export default function AiPage() {
  const { state, aiStatus, applyCommand } = useMockState()
  const [messages, setMessages] = useState(loadChat)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [hasKey, setHasKey] = useState(() => Boolean(getOpenAiApiKey()))
  const listRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    setHasKey(Boolean(getOpenAiApiKey()))
  }, [])

  useEffect(() => {
    saveChat(messages)
    const el = listRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [messages])

  const send = async (raw) => {
    const text = String(raw ?? input).trim()
    if (!text || busy) return

    const userMsg = { id: `u-${Date.now()}`, role: 'user', content: text }
    const nextHistory = [...messages, userMsg]
    setMessages(nextHistory)
    setInput('')
    setBusy(true)

    try {
      const historyForApi = nextHistory
        .filter((m) => m.role === 'user' || m.role === 'assistant')
        .map((m) => ({ role: m.role, content: m.content }))
        .slice(0, -1)

      const result = await handleAiTurn({
        userText: text,
        state,
        history: historyForApi,
      })

      for (const cmd of result.commands || []) {
        if (typeof cmd === 'string') applyCommand(cmd)
        else {
          const { command, ...payload } = cmd
          applyCommand(command, payload)
        }
      }

      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: result.reply,
          source: result.source,
          commands: (result.commands || []).map((c) => (typeof c === 'string' ? c : c.command)),
        },
      ])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: err?.message || '잠시 문제가 생겼어요. 다시 시도해 주세요.',
          source: 'local',
        },
      ])
    } finally {
      setBusy(false)
      inputRef.current?.focus()
    }
  }

  const clearChat = () => {
    setMessages([])
    saveChat([])
  }

  return (
    <Shell>
      <AppHeader title="AI 호출" right={<ConnPill />} />
      <main className="app-main ai-chat-page">
        <div className="ai-chat-banner">
          <img src="/assets/ai-character.png" alt="" className="pixel-char pixel-char--sm" />
          <div>
            <p className="label-pixel" style={{ margin: 0, color: 'var(--secondary)' }}>
              {hasKey ? 'OPENAI 연결됨' : '로컬 모드'}
            </p>
            <p className="muted" style={{ margin: '4px 0 0', fontSize: 12, lineHeight: 1.35 }}>
              {hasKey ? '대화에 맞춰 기기를 조절해요.' : '설정에서 API 키를 넣을 수 있어요.'}
            </p>
          </div>
          <Link to="/settings" className="chip" style={{ flexShrink: 0 }}>
            키 설정
          </Link>
        </div>

        <div className="ai-chat-list" ref={listRef}>
          {messages.length === 0 ? (
            <div className="ai-chat-empty">
              <img src="/assets/ai-character.png" alt="" className="pixel-char pixel-char--md" />
              <p className="body-lg" style={{ margin: '12px 0 4px', color: 'var(--primary)' }}>
                무엇을 도와드릴까요?
              </p>
              <p className="muted" style={{ margin: 0, fontSize: 13, textAlign: 'center' }}>
                {aiStatus}
              </p>
            </div>
          ) : (
            messages.map((m) => (
              <div key={m.id} className={`ai-msg ai-msg--${m.role}`}>
                {m.role === 'assistant' ? (
                  <img src="/assets/ai-character.png" alt="" className="pixel-char pixel-char--xs ai-msg__avatar" />
                ) : null}
                <div className="ai-msg__bubble">
                  <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{m.content}</p>
                  {m.commands?.length ? (
                    <p className="ai-msg__meta">{m.commands.join(' · ')}</p>
                  ) : null}
                </div>
              </div>
            ))
          )}
          {busy ? (
            <div className="ai-msg ai-msg--assistant">
              <img src="/assets/ai-character.png" alt="" className="pixel-char pixel-char--xs ai-msg__avatar" />
              <div className="ai-msg__bubble ai-msg__bubble--typing">작성 중…</div>
            </div>
          ) : null}
        </div>

        <div className="ai-chat-dock">
          <div className="chip-row ai-chat-suggestions">
            {SUGGESTIONS.map((s) => (
              <button key={s} type="button" className="chip" disabled={busy} onClick={() => send(s)}>
                {s}
              </button>
            ))}
          </div>

          <form
            className="ai-chat-composer"
            onSubmit={(e) => {
              e.preventDefault()
              send()
            }}
          >
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="메시지 입력…"
              disabled={busy}
              autoComplete="off"
              aria-label="AI에게 메시지"
            />
            <button type="submit" className="btn btn-primary" disabled={busy || !input.trim()}>
              전송
            </button>
          </form>

          {messages.length > 0 ? (
            <button type="button" className="btn btn-secondary btn-block" onClick={clearChat}>
              대화 지우기
            </button>
          ) : null}
        </div>
      </main>
    </Shell>
  )
}
