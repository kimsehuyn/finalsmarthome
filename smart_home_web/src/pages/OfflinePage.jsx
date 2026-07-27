import { Link, useNavigate } from 'react-router-dom'
import { useEffect } from 'react'
import { Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'

export default function OfflinePage() {
  const { setConnected, showToast, patch } = useMockState()
  const navigate = useNavigate()

  useEffect(() => {
    patch({ connected: false })
  }, [patch])

  return (
    <Shell>
      <main className="offline-wrap">
        <img
          src="/assets/ai-character.png"
          alt="오류"
          className="pixel-char"
          style={{ width: 180, height: 180, borderRadius: 24, boxShadow: '0 12px 40px rgba(186,26,26,.25)' }}
        />
        <h1 className="headline-lg" style={{ color: 'var(--primary)' }}>
          스마트홈 기기와
          <br />
          연결할 수 없어요
        </h1>
        <p className="muted body-lg" style={{ margin: 0, maxWidth: 280 }}>
          ESP32 전원·USB·Wi-Fi(2차)를 확인한 뒤 다시 시도해 주세요. 로컬 펌웨어는 시리얼로도 동작합니다.
        </p>
        <button
          type="button"
          className="btn btn-primary btn-block"
          style={{ maxWidth: 280 }}
          onClick={() => {
            setConnected(true)
            showToast('다시 연결됨 (목업)')
            navigate('/')
          }}
        >
          다시 연결
        </button>
        <Link className="muted" to="/" style={{ fontWeight: 600 }}>홈으로</Link>
      </main>
    </Shell>
  )
}
