import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import {
  connectBle,
  disconnectBle,
  isBleConnected,
  isWebBluetoothAvailable,
  onBleEvent,
  onBleStatus,
  sendBleCommand,
  snapshotToPatch,
} from '../services/bluetoothBridge'

const KEY = 'smarthome_mock_v1'

export const LED_COLORS = [
  { id: 'warm', label: '따뜻한 백색', hex: '#ffcc66' },
  { id: 'white', label: '백색', hex: '#f5f5f5' },
  { id: 'red', label: '빨강', hex: '#ef5350' },
  { id: 'green', label: '초록', hex: '#66bb6a' },
  { id: 'blue', label: '파랑', hex: '#42a5f5' },
  { id: 'purple', label: '보라', hex: '#ab47bc' },
]

const defaults = {
  connected: true,
  homeName: '우리집 AI',
  featureDoorAuto: true,
  featureRainWindow: true,
  featurePackage: true,
  door: 'LOCKED',
  window: 'OPEN',
  package: 'UNCALIBRATED',
  packageBaseline: false,
  packageBaselineCm: null,
  packageDistanceCm: null,
  rain: false,
  temp: 24,
  humidity: 48,
  light: 'bright',
  ledOn: false,
  ledLevel: 70,
  ledColor: 'warm',
  ledOnAt: '',
  ledOffAt: '',
  ledTimerUntil: null,
  ledScheduleStamp: '',
  alarmOn: false,
  alarmArmed: true,
  alarmTimerUntil: null,
}

function load() {
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return { ...defaults }
    return { ...defaults, ...JSON.parse(raw) }
  } catch {
    return { ...defaults }
  }
}

function save(state) {
  localStorage.setItem(KEY, JSON.stringify(state))
}

export function doorLabel(s) {
  if (s === 'OPEN' || s === 'OPENING_FAST') return '열림'
  if (s === 'CLOSING_SLOW') return '닫는 중'
  if (s === 'LOCKOUT') return '잠금'
  return '잠김'
}

export function windowLabel(s) {
  if (s === 'CLOSED' || s === 'CLOSED_BY_RAIN') return '닫힘'
  return '열림'
}

export function packageLabel(s) {
  if (s === 'UNCALIBRATED') return '미보정'
  if (s === 'ARRIVED') return '택배 도착'
  if (s === 'ARRIVAL_CHECKING') return '도착 확인 중'
  if (s === 'PICKED_UP') return '수거됨'
  if (s === 'PICKUP_CHECKING') return '수거 확인 중'
  if (s === 'EMPTY') return '비어 있음'
  return '비어 있음'
}

export function ledLabel(on, level = 70, color = 'warm') {
  if (!on) return '꺼짐'
  const c = LED_COLORS.find((x) => x.id === color)
  const colorName = c ? c.label : '조명'
  if (level <= 35) return `${colorName} · 약하게`
  if (level >= 85) return `${colorName} · 밝게`
  return `${colorName} · 켜짐`
}

export function ledColorHex(colorId) {
  return LED_COLORS.find((c) => c.id === colorId)?.hex || '#ffcc66'
}

function nowHm() {
  const d = new Date()
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function stampMinute() {
  const d = new Date()
  return `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}-${d.getHours()}-${d.getMinutes()}`
}

export function alarmLabel(on, armed = true) {
  if (on) return '울리는 중'
  if (!armed) return '해제'
  return '대기'
}

const FEATURE_LABELS = {
  featureDoorAuto: '자동문 자동화',
  featureRainWindow: '빗물 자동창문',
  featurePackage: '택배 감지',
}

const MockStateContext = createContext(null)

export function MockStateProvider({ children }) {
  const [state, setState] = useState(load)
  const [toast, setToast] = useState('')
  const [bleLink, setBleLink] = useState(() => isBleConnected())

  const showToast = useCallback((msg) => {
    setToast(msg)
    clearTimeout(showToast._t)
    showToast._t = setTimeout(() => setToast(''), 1800)
  }, [])

  const patch = useCallback((partial) => {
    setState((prev) => {
      const next = { ...prev, ...partial }
      save(next)
      return next
    })
  }, [])

  useEffect(() => {
    return onBleEvent((event, detail) => {
      if (event === 'connected') {
        setBleLink(true)
        patch({ connected: true })
        showToast(`블루투스 연결 · ${detail?.name || 'ESP'}`)
      }
      if (event === 'disconnected') {
        setBleLink(false)
        showToast('블루투스 연결 해제')
      }
    })
  }, [patch, showToast])

  // ESP32 → 웹 푸시 (택배 도착/수거 등) + 명령 회신 스냅샷
  useEffect(() => {
    return onBleStatus((obj) => {
      if (!obj || typeof obj !== 'object') return
      if (obj.s) {
        const p = snapshotToPatch(obj.s)
        if (Object.keys(p).length) patch(p)
      }
      if (obj.e === 'PACKAGE_ARRIVED') {
        patch({ package: 'ARRIVED' })
        showToast('택배 도착했어요')
      } else if (obj.e === 'PACKAGE_PICKED_UP') {
        patch({ package: 'EMPTY' })
        showToast('택배를 수거했어요')
      }
    })
  }, [patch, showToast])

  // BLE 연결 중 3초마다 상태 동기화 (푸시 유실 대비)
  useEffect(() => {
    if (!bleLink) return undefined
    const poll = () => {
      if (!isBleConnected()) return
      sendBleCommand('GET_STATUS')
        .then((reply) => {
          if (reply?.s) {
            const p = snapshotToPatch(reply.s)
            if (Object.keys(p).length) patch(p)
          }
        })
        .catch(() => {})
    }
    poll()
    const id = window.setInterval(poll, 3000)
    return () => window.clearInterval(id)
  }, [bleLink, patch])

  const applyCommand = useCallback(
    (cmd, payload = {}) => {
      const s = load()
      const bleOn = isBleConnected()
      if (!s.connected && !bleOn && cmd !== 'SYSTEM_SELF_TEST') {
        showToast('ESP32가 연결되어 있지 않아요')
        return
      }

      const runLocal = () => {
      switch (cmd) {
        case 'DOOR_OPEN':
          // BLE 연결 시에는 성공 응답 후에만 UI 반영 (가짜 OPEN 방지)
          if (!bleOn) {
            patch({ door: 'OPEN' })
            showToast('문 열기 · DOOR_OPEN')
          }
          break
        case 'DOOR_CLOSE':
        case 'DOOR_LOCK':
          if (!bleOn) {
            patch({ door: 'LOCKED' })
            showToast(`문 닫기 · ${cmd}`)
          }
          break
        case 'WINDOW_OPEN':
          patch({ window: 'OPEN', rain: false })
          showToast('창문 열기 · WINDOW_OPEN')
          break
        case 'WINDOW_CLOSE':
          patch({ window: 'CLOSED' })
          showToast('창문 닫기 · WINDOW_CLOSE')
          break
        case 'PACKAGE_CALIBRATE':
          if (!bleOn) {
            patch({ package: 'EMPTY', packageBaseline: true })
            showToast('기준 거리 보정 · PACKAGE_CALIBRATE')
          }
          break
        case 'PACKAGE_RESET':
          if (!bleOn) {
            patch({ package: 'UNCALIBRATED', packageBaseline: false, packageBaselineCm: null })
            showToast('택배 감지 초기화 · PACKAGE_RESET')
          }
          break
        case 'PACKAGE_ARRIVE_DEMO':
          patch({ package: 'ARRIVED' })
          showToast('택배 도착 (목업)')
          break
        case 'PACKAGE_PICKUP_DEMO':
          patch({ package: 'EMPTY' })
          showToast('택배 수거 (목업)')
          break
        case 'RAIN_DEMO_ON':
          patch({ rain: true, window: 'CLOSED_BY_RAIN' })
          showToast('비 감지 · 창문 닫힘 (목업)')
          break
        case 'RAIN_DEMO_OFF':
          patch({ rain: false })
          showToast('비 해제 (목업)')
          break
        case 'LED_ON':
          patch({ ledOn: true })
          showToast(bleOn ? '조명 켜기 · BLE' : '조명 켜기 · LED_ON')
          break
        case 'LED_OFF':
          patch({ ledOn: false, ledTimerUntil: null })
          showToast(bleOn ? '조명 끄기 · BLE' : '조명 끄기 · LED_OFF')
          break
        case 'LED_TOGGLE': {
          const next = !s.ledOn
          patch({ ledOn: next, ...(next ? {} : { ledTimerUntil: null }) })
          showToast(next ? '조명 켜기 · LED_TOGGLE' : '조명 끄기 · LED_TOGGLE')
          break
        }
        case 'LED_DIM':
          patch({ ledOn: true, ledLevel: 30 })
          showToast('조명 약하게 · LED_DIM')
          break
        case 'LED_MID':
          patch({ ledOn: true, ledLevel: 70 })
          showToast('조명 중간 · LED_MID')
          break
        case 'LED_BRIGHT':
          patch({ ledOn: true, ledLevel: 100 })
          showToast('조명 밝게 · LED_BRIGHT')
          break
        case 'LED_COLOR': {
          const color = payload.color || 'warm'
          if (!LED_COLORS.some((c) => c.id === color)) {
            showToast('알 수 없는 색상')
            break
          }
          patch({ ledColor: color, ledOn: true })
          showToast(`조명 색 · ${LED_COLORS.find((c) => c.id === color).label}`)
          break
        }
        case 'LED_SCHEDULE_ON': {
          const time = String(payload.time || '').trim()
          patch({ ledOnAt: time })
          showToast(time ? `켜기 예약 ${time}` : '켜기 예약 해제')
          break
        }
        case 'LED_SCHEDULE_OFF': {
          const time = String(payload.time || '').trim()
          patch({ ledOffAt: time })
          showToast(time ? `끄기 예약 ${time}` : '끄기 예약 해제')
          break
        }
        case 'LED_TIMER': {
          const minutes = Number(payload.minutes) || 0
          if (minutes <= 0) {
            patch({ ledTimerUntil: null })
            showToast('타이머 취소')
            break
          }
          const until = Date.now() + minutes * 60 * 1000
          patch({ ledOn: true, ledTimerUntil: until })
          showToast(`${minutes}분 후 조명 끄기`)
          break
        }
        case 'ALARM_ARM':
          patch({ alarmArmed: true, alarmOn: false })
          showToast('알람 무장 · ALARM_ARM')
          break
        case 'ALARM_DISARM':
          patch({ alarmArmed: false, alarmOn: false, alarmTimerUntil: null })
          showToast('알람 해제 · ALARM_DISARM')
          break
        case 'ALARM_TRIGGER':
          patch({ alarmOn: true, alarmArmed: true, alarmTimerUntil: null })
          showToast('알람 울림 · ALARM_TRIGGER')
          break
        case 'ALARM_STOP':
          patch({ alarmOn: false })
          showToast('알람 정지 · ALARM_STOP')
          break
        case 'ALARM_MUTE':
          patch({ alarmOn: false, alarmTimerUntil: null })
          showToast('무음 · ALARM_MUTE')
          break
        case 'ALARM_TIMER': {
          const minutes = Number(payload.minutes) || 0
          if (minutes <= 0) {
            patch({ alarmTimerUntil: null })
            showToast('알람 타이머 취소')
            break
          }
          patch({
            alarmOn: false,
            alarmArmed: true,
            alarmTimerUntil: Date.now() + minutes * 60 * 1000,
          })
          showToast(`${minutes}분 후 알람 울리기`)
          break
        }
        case 'ALARM_BEEP':
          showToast(bleOn ? '삐 테스트 · BLE' : '삐 소리 테스트 · ALARM_BEEP (목업)')
          break
        case 'SYSTEM_SELF_TEST':
          showToast(bleOn ? 'SELF_TEST · BLE' : 'SELF_TEST OK (목업)')
          break
        default:
          showToast(cmd)
      }
      }

      runLocal()
      if (bleOn) {
        sendBleCommand(cmd, payload)
          .then((reply) => {
            if (reply?.ok === 1) {
              if (reply?.s || reply?.d) patch(snapshotToPatch(reply.s, reply.d))
              if (cmd === 'DOOR_OPEN') {
                patch({ door: 'OPEN' })
                showToast('문 열기 · DOOR_OPEN')
              } else if (cmd === 'DOOR_CLOSE' || cmd === 'DOOR_LOCK') {
                patch({ door: 'LOCKED' })
                showToast(`문 닫기 · ${cmd}`)
              } else if (String(cmd).startsWith('LED_')) {
                showToast(`조명 OK · ${cmd}`)
              } else if (cmd === 'PACKAGE_CALIBRATE') {
                const cm = reply?.d?.baseline_cm
                showToast(
                  cm != null
                    ? `기준 보정 완료 · ${Number(cm).toFixed(1)}cm`
                    : '기준 보정 완료',
                )
              } else if (cmd === 'PACKAGE_RESET') {
                patch({
                  package: 'UNCALIBRATED',
                  packageBaseline: false,
                  packageBaselineCm: null,
                })
                showToast('택배 감지 초기화')
              }
            } else if (reply && reply.ok === 0) {
              if (cmd === 'PACKAGE_CALIBRATE' || cmd === 'PACKAGE_RESET') {
                patch({
                  package: 'UNCALIBRATED',
                  packageBaseline: false,
                  packageBaselineCm: null,
                })
              }
              const msg = reply.m || cmd
              const msgStr = String(msg)
              if (msgStr.includes('Unknown command')) {
                showToast('BLE 실패 · Unknown command — config/main 재업로드')
              } else if (
                msgStr.includes('boot OOM') ||
                msgStr.includes('door unavailable') ||
                msgStr.includes('package unavailable')
              ) {
                showToast('BLE 실패 · 부팅 OOM — main.py 재업로드 후 USB 재연결')
              } else if (msgStr.includes('RGB unavailable')) {
                showToast('조명 RGB 오류 — drivers/rgb_led.py 재업로드 후 USB 재연결')
              } else {
                showToast(`BLE 실패 · ${msg}`)
              }
            } else if (reply == null && String(cmd).startsWith('LED_')) {
              // 로컬 UI는 이미 반영 — 하드웨어는 켜졌을 가능성 높음
              showToast('조명 명령 전송됨')
            } else if (reply?.s || reply?.d) {
              patch(snapshotToPatch(reply.s, reply.d))
            }
          })
          .catch((err) => showToast(err?.message || 'BLE 전송 실패'))
      }
    },
    [patch, showToast],
  )

  const connectBluetooth = useCallback(async () => {
    await connectBle({ namePrefix: 'ESP_' })
    setBleLink(true)
    patch({ connected: true })
  }, [patch])

  const disconnectBluetooth = useCallback(async () => {
    await disconnectBle()
    setBleLink(false)
  }, [])

  useEffect(() => {
    const tick = () => {
      const s = load()
      const now = Date.now()
      if (s.ledTimerUntil && now >= s.ledTimerUntil) {
        patch({ ledOn: false, ledTimerUntil: null })
        showToast('타이머 · 조명 자동 꺼짐')
        return
      }
      if (s.alarmTimerUntil && now >= s.alarmTimerUntil) {
        patch({ alarmOn: true, alarmArmed: true, alarmTimerUntil: null })
        showToast('타이머 · 알람 울림')
        return
      }
      const hm = nowHm()
      const stamp = stampMinute()
      if (s.ledScheduleStamp === stamp) return
      if (s.ledOnAt && s.ledOnAt === hm && !s.ledOn) {
        patch({ ledOn: true, ledScheduleStamp: stamp })
        showToast(`예약 · ${hm} 조명 켜짐`)
        return
      }
      if (s.ledOffAt && s.ledOffAt === hm && s.ledOn) {
        patch({ ledOn: false, ledTimerUntil: null, ledScheduleStamp: stamp })
        showToast(`예약 · ${hm} 조명 꺼짐`)
      }
    }
    tick()
    const id = window.setInterval(tick, 10000)
    return () => window.clearInterval(id)
  }, [patch, showToast])

  const setConnected = useCallback(
    (connected) => {
      patch({ connected })
      showToast(connected ? 'ESP32 연결됨 (목업)' : '연결 끊김 (목업)')
    },
    [patch, showToast],
  )

  const setHomeName = useCallback(
    (name) => {
      const next = String(name || '').trim().slice(0, 20) || '우리집 AI'
      patch({ homeName: next })
      showToast(`이름이 “${next}”(으)로 바뀌었어요`)
      return next
    },
    [patch, showToast],
  )

  const setFeatureEnabled = useCallback(
    (key, enabled) => {
      if (!FEATURE_LABELS[key]) return
      patch({ [key]: Boolean(enabled) })
      showToast(`${FEATURE_LABELS[key]} ${enabled ? '켜짐' : '꺼짐'}`)
    },
    [patch, showToast],
  )

  const aiStatus = useMemo(() => {
    if (!state.connected) return '스마트홈 기기와 연결할 수 없어요.'
    return `모든 장치가 정상이에요. 자동문은 ${doorLabel(state.door)} 상태이고 창문은 ${windowLabel(state.window)} 있어요.`
  }, [state])

  const value = {
    state,
    aiStatus,
    toast,
    bleLink,
    bleSupported: isWebBluetoothAvailable(),
    applyCommand,
    setConnected,
    setHomeName,
    setFeatureEnabled,
    connectBluetooth,
    disconnectBluetooth,
    patch,
    showToast,
    doorLabel: () => doorLabel(state.door),
    windowLabel: () => windowLabel(state.window),
    packageLabel: () => packageLabel(state.package),
    ledLabel: () => ledLabel(state.ledOn, state.ledLevel, state.ledColor),
    alarmLabel: () => alarmLabel(state.alarmOn, state.alarmArmed),
  }

  return (
    <MockStateContext.Provider value={value}>
      {children}
      <div className={`toast${toast ? ' is-show' : ''}`}>{toast}</div>
    </MockStateContext.Provider>
  )
}

export function useMockState() {
  const ctx = useContext(MockStateContext)
  if (!ctx) throw new Error('useMockState must be used within MockStateProvider')
  return ctx
}
