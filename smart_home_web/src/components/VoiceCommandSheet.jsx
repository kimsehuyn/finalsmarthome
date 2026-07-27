import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useMockState } from '../context/MockState'
import { parseVoiceCommand, VOICE_HINTS } from '../utils/voiceCommands'

function getSpeechRecognition() {
  if (typeof window === 'undefined') return null
  return window.SpeechRecognition || window.webkitSpeechRecognition || null
}

export default function VoiceCommandSheet({ open, onClose }) {
  const { applyCommand, state } = useMockState()
  const [listening, setListening] = useState(false)
  const [transcript, setTranscript] = useState('')
  const [result, setResult] = useState('')
  const [supported, setSupported] = useState(true)
  const recognitionRef = useRef(null)

  const stopListening = useCallback(() => {
    try {
      recognitionRef.current?.stop()
    } catch {
      /* ignore */
    }
    setListening(false)
  }, [])

  const runParsed = useCallback(
    (text) => {
      setTranscript(text)
      const parsed = parseVoiceCommand(text)
      if (parsed) {
        applyCommand(parsed.command, parsed.payload || {})
        setResult(`실행: ${parsed.label} (${parsed.command})`)
      } else {
        setResult('알아듣지 못했어요. 아래 예시처럼 말해 보세요.')
      }
    },
    [applyCommand],
  )

  const startListening = useCallback(() => {
    const SpeechRecognition = getSpeechRecognition()
    if (!SpeechRecognition) {
      setSupported(false)
      setResult('이 브라우저는 음성 인식을 지원하지 않아요. 아래 칩으로 명령을 눌러 주세요.')
      return
    }
    setSupported(true)
    setResult('')
    setTranscript('')

    const recognition = new SpeechRecognition()
    recognition.lang = 'ko-KR'
    recognition.interimResults = true
    recognition.continuous = false
    recognitionRef.current = recognition

    recognition.onstart = () => setListening(true)
    recognition.onend = () => setListening(false)
    recognition.onerror = () => {
      setListening(false)
      setResult('음성을 듣지 못했어요. 다시 눌러 주세요.')
    }
    recognition.onresult = (event) => {
      let finalText = ''
      let interim = ''
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const chunk = event.results[i][0].transcript
        if (event.results[i].isFinal) finalText += chunk
        else interim += chunk
      }
      if (interim) setTranscript(interim)
      if (finalText) {
        runParsed(finalText)
      }
    }

    try {
      recognition.start()
    } catch {
      setResult('마이크를 시작할 수 없어요. 권한을 확인해 주세요.')
      setListening(false)
    }
  }, [runParsed])

  useEffect(() => {
    if (!open) {
      stopListening()
      setTranscript('')
      setResult('')
      return undefined
    }
    const t = window.setTimeout(() => startListening(), 280)
    return () => window.clearTimeout(t)
    // 시트가 열릴 때만 자동 듣기 시작
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  useEffect(() => () => stopListening(), [stopListening])

  if (!open) return null

  return (
    <div className="voice-overlay" role="dialog" aria-modal="true" aria-label="음성 명령">
      <button type="button" className="voice-backdrop" aria-label="닫기" onClick={onClose} />
      <div className="voice-sheet">
        <div className="voice-sheet__handle" />
        <div className="voice-sheet__hero">
          <img
            src="/assets/ai-character.png"
            alt=""
            className={`pixel-char pixel-char--md${listening ? ' voice-pulse' : ''}`}
          />
          <p className="label-pixel" style={{ color: 'var(--secondary)', margin: '8px 0 4px' }}>
            {listening ? 'LISTENING…' : 'VOICE COMMAND'}
          </p>
          <h2 className="headline-md" style={{ color: 'var(--primary)', textAlign: 'center' }}>
            {listening ? '듣고 있어요' : '마이크로 말해 보세요'}
          </h2>
          <p className="muted" style={{ textAlign: 'center', margin: '8px 0 0', fontSize: 13 }}>
            {state.connected ? '핸드폰 마이크로 말해 주세요. 채팅은 AI 호출하기에서.' : 'ESP32가 연결되지 않았어요.'}
          </p>
        </div>

        <div className="voice-transcript">
          {transcript || result || (supported ? '예: “문 열어줘”, “창문 닫아줘”' : '음성 미지원 · 예시 칩을 눌러 주세요')}
        </div>

        <button
          type="button"
          className={`voice-mic${listening ? ' is-listening' : ''}`}
          aria-label={listening ? '듣기 중지' : '음성 인식 시작'}
          onClick={() => (listening ? stopListening() : startListening())}
        >
          <span className="material-symbols-outlined" style={{ fontSize: 36 }}>
            {listening ? 'stop_circle' : 'mic'}
          </span>
        </button>
        <p className="muted" style={{ textAlign: 'center', fontSize: 12, margin: '8px 0 0' }}>
          {listening ? '말하는 중 · 다시 누르면 중지' : '마이크를 눌러 명령'}
        </p>

        <div className="chip-row" style={{ justifyContent: 'center', marginTop: 16 }}>
          {VOICE_HINTS.map((hint) => (
            <button
              key={hint}
              type="button"
              className="chip"
              onClick={() => {
                stopListening()
                runParsed(hint)
              }}
            >
              {hint}
            </button>
          ))}
        </div>

        <div className="btn-row" style={{ marginTop: 16 }}>
          <Link className="btn btn-secondary" to="/ai" onClick={onClose}>
            AI 화면
          </Link>
          <button type="button" className="btn btn-primary" onClick={onClose}>
            닫기
          </button>
        </div>
      </div>
    </div>
  )
}
