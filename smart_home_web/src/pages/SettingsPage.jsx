import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AppHeader, Shell } from '../components/Layout'
import { useMockState } from '../context/MockState'
import {
  getOpenAiApiKey,
  getOpenAiModel,
  setOpenAiApiKey,
  setOpenAiModel,
} from '../services/openaiChat'

export default function SettingsPage() {
  const {
    state,
    setConnected,
    setHomeName,
    setFeatureEnabled,
    applyCommand,
    showToast,
    bleLink,
    bleSupported,
    connectBluetooth,
    disconnectBluetooth,
  } = useMockState()
  const navigate = useNavigate()
  const [apiKey, setApiKey] = useState(() => getOpenAiApiKey())
  const [model, setModel] = useState(() => getOpenAiModel())
  const [showKey, setShowKey] = useState(false)
  const [homeName, setHomeNameDraft] = useState(() => state.homeName || '우리집 AI')
  const [bleBusy, setBleBusy] = useState(false)

  useEffect(() => {
    setHomeNameDraft(state.homeName || '우리집 AI')
  }, [state.homeName])

  const onToggleConnected = () => {
    const next = !state.connected
    setConnected(next)
    if (!next) navigate('/offline')
  }

  const onConnectBle = async () => {
    setBleBusy(true)
    try {
      await connectBluetooth()
    } catch (err) {
      if (err?.name !== 'NotFoundError' && err?.name !== 'AbortError') {
        showToast(err?.message || '블루투스 연결 실패')
      } else if (err?.name === 'NotFoundError') {
        showToast(err?.message || '호환 기기를 찾지 못했어요')
      }
    } finally {
      setBleBusy(false)
    }
  }

  const onDisconnectBle = async () => {
    setBleBusy(true)
    try {
      await disconnectBluetooth()
      showToast('블루투스 연결 해제')
    } finally {
      setBleBusy(false)
    }
  }

  const saveHomeName = () => {
    const next = setHomeName(homeName)
    setHomeNameDraft(next)
  }

  const saveOpenAi = () => {
    setOpenAiApiKey(apiKey)
    setOpenAiModel(model)
    showToast(apiKey.trim() ? 'OpenAI 설정 저장됨' : 'API 키 삭제됨 · 로컬 모드')
  }

  return (
    <Shell>
      <AppHeader title="설정" />
      <main className="app-main">
        <section className="card">
          <p className="label-pixel muted" style={{ margin: '0 0 8px' }}>HOME</p>
          <label className="field-label" htmlFor="home-name">
            집 이름 (왼쪽 위 제목)
          </label>
          <div className="field-row">
            <input
              id="home-name"
              className="field-input"
              type="text"
              value={homeName}
              maxLength={20}
              onChange={(e) => setHomeNameDraft(e.target.value)}
              placeholder="우리집 AI"
            />
            <button type="button" className="btn btn-primary" onClick={saveHomeName}>
              저장
            </button>
          </div>
          <p className="muted" style={{ margin: '8px 0 0', fontSize: 12 }}>
            홈·기기·활동 화면 왼쪽 위에 표시돼요. 제목을 눌러도 바꿀 수 있어요.
          </p>
        </section>

        <section className="card">
          <p className="label-pixel muted" style={{ margin: '0 0 8px' }}>BLUETOOTH</p>
          <p className="muted" style={{ margin: '0 0 12px', fontSize: 13, lineHeight: 1.45 }}>
            ESP32 장치명 <code>ESP_hyun</code> (필터 <code>ESP_</code>)으로 연결해요.
            iPhone Safari는 Web Bluetooth가 안 되니 <strong>Bluefy</strong>로 이 페이지를 열어 주세요.
          </p>
          <div className="setting-row" style={{ borderBottom: 'none', marginBottom: 12 }}>
            <div>
              <strong style={{ color: 'var(--primary)' }}>BLE 연결</strong>
              <div className="muted" style={{ fontSize: 12 }}>
                {!bleSupported
                  ? '이 브라우저는 Web Bluetooth 미지원'
                  : bleLink
                    ? '연결됨 · 명령이 ESP32로 전송돼요'
                    : '끊김 · 목업 모드'}
              </div>
            </div>
          </div>
          {bleLink ? (
            <button type="button" className="btn btn-secondary btn-block" onClick={onDisconnectBle} disabled={bleBusy}>
              블루투스 끊기
            </button>
          ) : (
            <button type="button" className="btn btn-primary btn-block" onClick={onConnectBle} disabled={bleBusy || !bleSupported}>
              {bleBusy ? '연결 중…' : '블루투스 연결'}
            </button>
          )}
          <button
            type="button"
            className="btn btn-secondary btn-block"
            style={{ marginTop: 8 }}
            onClick={() => applyCommand('SYSTEM_SELF_TEST')}
          >
            SYSTEM_SELF_TEST
          </button>
        </section>

        <section className="card">
          <div className="setting-row">
            <div>
              <strong style={{ color: 'var(--primary)' }}>ESP32 연결 (목업 토글)</strong>
              <div className="muted" style={{ fontSize: 12 }}>{state.connected ? 'ESP32 연결됨' : '연결 끊김'}</div>
            </div>
            <button
              type="button"
              className={`toggle${state.connected ? ' is-on' : ''}`}
              aria-label="ESP32 연결 토글"
              aria-pressed={state.connected}
              onClick={onToggleConnected}
            />
          </div>
          <div className="setting-row">
            <div>
              <strong style={{ color: 'var(--primary)' }}>자동문 자동화</strong>
              <div className="muted" style={{ fontSize: 12 }}>
                {state.featureDoorAuto ? '비밀번호 · 안전 닫힘' : '꺼짐'}
              </div>
            </div>
            <button
              type="button"
              className={`toggle${state.featureDoorAuto ? ' is-on' : ''}`}
              aria-label="자동문 자동화 토글"
              aria-pressed={state.featureDoorAuto}
              onClick={() => setFeatureEnabled('featureDoorAuto', !state.featureDoorAuto)}
            />
          </div>
          <div className="setting-row">
            <div>
              <strong style={{ color: 'var(--primary)' }}>빗물 자동창문</strong>
              <div className="muted" style={{ fontSize: 12 }}>
                {state.featureRainWindow ? '비 확정 시 닫기' : '꺼짐'}
              </div>
            </div>
            <button
              type="button"
              className={`toggle${state.featureRainWindow ? ' is-on' : ''}`}
              aria-label="빗물 자동창문 토글"
              aria-pressed={state.featureRainWindow}
              onClick={() => setFeatureEnabled('featureRainWindow', !state.featureRainWindow)}
            />
          </div>
          <div className="setting-row" style={{ borderBottom: 'none' }}>
            <div>
              <strong style={{ color: 'var(--primary)' }}>택배 감지</strong>
              <div className="muted" style={{ fontSize: 12 }}>
                {state.featurePackage ? '보정 후 도착·수거' : '꺼짐'}
              </div>
            </div>
            <button
              type="button"
              className={`toggle${state.featurePackage ? ' is-on' : ''}`}
              aria-label="택배 감지 토글"
              aria-pressed={state.featurePackage}
              onClick={() => setFeatureEnabled('featurePackage', !state.featurePackage)}
            />
          </div>
        </section>

        <section className="card">
          <p className="label-pixel muted" style={{ margin: '0 0 8px' }}>OPENAI</p>
          <p className="muted" style={{ margin: '0 0 12px', fontSize: 13, lineHeight: 1.45 }}>
            API 키를 저장하면 AI 채팅이 대화를 이해하고 <code>control_smart_home</code> 도구로 기기를 조절해요.
            키는 이 기기 브라우저에만 저장됩니다. 개발 서버에서는 프록시로 호출되고, 배포 시에는 백엔드 프록시가 필요합니다.
          </p>
          <label className="field-label" htmlFor="openai-key">
            API Key
          </label>
          <div className="field-row">
            <input
              id="openai-key"
              className="field-input"
              type={showKey ? 'text' : 'password'}
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="sk-..."
              autoComplete="off"
              spellCheck={false}
            />
            <button type="button" className="btn btn-secondary" onClick={() => setShowKey((v) => !v)}>
              {showKey ? '숨김' : '표시'}
            </button>
          </div>
          <label className="field-label" htmlFor="openai-model" style={{ marginTop: 12 }}>
            Model
          </label>
          <input
            id="openai-model"
            className="field-input"
            type="text"
            value={model}
            onChange={(e) => setModel(e.target.value)}
            placeholder="gpt-4o-mini"
          />
          <button type="button" className="btn btn-primary btn-block" style={{ marginTop: 14 }} onClick={saveOpenAi}>
            OpenAI 설정 저장
          </button>
          <Link to="/ai" className="btn btn-secondary btn-block" style={{ marginTop: 8 }}>
            AI 채팅 열기
          </Link>
        </section>

        <section className="card">
          <p className="label-pixel muted" style={{ margin: '0 0 8px' }}>COMMAND BRIDGE</p>
          <p className="muted" style={{ margin: '0 0 12px', fontSize: 13 }}>
            BLE 연결 시 앱 명령이 ESP32 <code>command_manager</code>로 전달돼요.
          </p>
        </section>
        <Link className="btn btn-danger btn-block" to="/offline">연결 오류 화면 미리보기</Link>
      </main>
    </Shell>
  )
}
