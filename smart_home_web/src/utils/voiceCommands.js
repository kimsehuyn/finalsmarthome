/** 음성/텍스트 → command_manager 명령 매핑 (목업 + 향후 API 공용) */
export function parseVoiceCommand(text) {
  const t = String(text || '')
    .trim()
    .toLowerCase()
    .replace(/\s+/g, '')

  if (!t) return null

  if (/문.*(열|열어|오픈)|door.?open|열어.*문/.test(t) || t.includes('문열어')) {
    return { command: 'DOOR_OPEN', label: '문 열기' }
  }
  if (/문.*(닫|잠|클로즈)|door.?close|door.?lock|잠가|잠궈/.test(t) || t.includes('문닫아') || t.includes('문잠가')) {
    if (/잠/.test(t)) return { command: 'DOOR_LOCK', label: '문 잠금' }
    return { command: 'DOOR_CLOSE', label: '문 닫기' }
  }
  if (/창문.*(열|열어)|window.?open|열어.*창문/.test(t) || t.includes('창문열어')) {
    return { command: 'WINDOW_OPEN', label: '창문 열기' }
  }
  if (/창문.*(닫|클로즈)|window.?close|닫아.*창문|창문닫/.test(t)) {
    return { command: 'WINDOW_CLOSE', label: '창문 닫기' }
  }
  if (/비.*(와|오|감지)|rain/.test(t)) {
    return { command: 'RAIN_DEMO_ON', label: '비 감지 데모' }
  }
  if (/맑|비.*(그쳐|안)/.test(t)) {
    return { command: 'RAIN_DEMO_OFF', label: '맑음 데모' }
  }
  if (/택배.*(도착|왔|있)|package.?arriv|택배가/.test(t)) {
    return { command: 'PACKAGE_ARRIVE_DEMO', label: '택배 도착' }
  }
  if (/택배.*(수거|없|가져)|package.?pick|수거/.test(t)) {
    return { command: 'PACKAGE_PICKUP_DEMO', label: '택배 수거' }
  }
  if (/보정|캘리브|calibrat/.test(t)) {
    return { command: 'PACKAGE_CALIBRATE', label: '택배 기준 보정' }
  }
  const timerMatch = t.match(/(\d+)분(뒤|후).*(꺼|끄)|(\d+)분(뒤|후).*(조명|불)/)
  if (timerMatch) {
    const minutes = Number(timerMatch[1] || timerMatch[4])
    if (minutes > 0) {
      return { command: 'LED_TIMER', label: `${minutes}분 후 조명 끄기`, payload: { minutes } }
    }
  }
  if (/빨간|빨강|레드/.test(t) && /(조명|불|led|라이트|색)/.test(t)) {
    return { command: 'LED_COLOR', label: '빨강 조명', payload: { color: 'red' } }
  }
  if (/파란|파랑|블루/.test(t) && /(조명|불|led|라이트|색)/.test(t)) {
    return { command: 'LED_COLOR', label: '파랑 조명', payload: { color: 'blue' } }
  }
  if (/초록|그린/.test(t) && /(조명|불|led|라이트|색)/.test(t)) {
    return { command: 'LED_COLOR', label: '초록 조명', payload: { color: 'green' } }
  }
  if (/보라|퍼플/.test(t) && /(조명|불|led|라이트|색)/.test(t)) {
    return { command: 'LED_COLOR', label: '보라 조명', payload: { color: 'purple' } }
  }
  if (/(따뜻|웜|백색|하얀|화이트)/.test(t) && /(조명|불|led|라이트|색)/.test(t)) {
    const color = /따뜻|웜/.test(t) ? 'warm' : 'white'
    return { command: 'LED_COLOR', label: color === 'warm' ? '따뜻한 백색' : '백색 조명', payload: { color } }
  }
  if (/조명.*(켜|켜줘|온)|불.*(켜|켜줘)|led.?on|라이트.?온/.test(t) || t.includes('불켜') || t.includes('조명켜')) {
    return { command: 'LED_ON', label: '조명 켜기' }
  }
  if (/조명.*(꺼|끄|오프)|불.*(꺼|끄)|led.?off|라이트.?오프/.test(t) || t.includes('불꺼') || t.includes('조명꺼')) {
    return { command: 'LED_OFF', label: '조명 끄기' }
  }
  if (/밝게|조명.*밝/.test(t)) {
    return { command: 'LED_BRIGHT', label: '조명 밝게' }
  }
  if (/어둡|약하게|조명.*약/.test(t)) {
    return { command: 'LED_DIM', label: '조명 약하게' }
  }
  if (/(\d+)분(뒤|후).*(알람|부저)|알람.*(\d+)분/.test(t)) {
    const m = t.match(/(\d+)분/)
    const minutes = m ? Number(m[1]) : 0
    if (minutes > 0) {
      return { command: 'ALARM_TIMER', label: `${minutes}분 후 알람`, payload: { minutes } }
    }
  }
  if (/알람.*(울|켜|시작)|부저.*(울|켜)|사이렌/.test(t)) {
    return { command: 'ALARM_TRIGGER', label: '알람 울리기' }
  }
  if (/무음|알람.*(꺼|끄|정지|멈춰)|부저.*(꺼|끄)|조용/.test(t)) {
    if (/무음/.test(t)) return { command: 'ALARM_MUTE', label: '무음' }
    return { command: 'ALARM_STOP', label: '알람 정지' }
  }
  if (/알람.*해제|경비.*해제/.test(t)) {
    return { command: 'ALARM_MUTE', label: '무음' }
  }
  if (/알람.*무장|경비.*켜/.test(t)) {
    return { command: 'ALARM_TRIGGER', label: '알람 울리기' }
  }
  if (/상태|어때|정상|연결/.test(t)) {
    return { command: 'SYSTEM_SELF_TEST', label: '상태 확인' }
  }

  return null
}

export const VOICE_HINTS = [
  '문 열어줘',
  '창문 닫아줘',
  '불 켜줘',
  '빨간 불로 바꿔줘',
  '15분 뒤 알람 울려줘',
  '무음',
  '상태 어때?',
]
