/** OpenAI / 로컬 폴백이 쓸 수 있는 스마트홈 도구 정의 */
export const SMART_HOME_COMMANDS = [
  'DOOR_OPEN',
  'DOOR_CLOSE',
  'DOOR_LOCK',
  'WINDOW_OPEN',
  'WINDOW_CLOSE',
  'RAIN_DEMO_ON',
  'RAIN_DEMO_OFF',
  'PACKAGE_ARRIVE_DEMO',
  'PACKAGE_PICKUP_DEMO',
  'PACKAGE_CALIBRATE',
  'PACKAGE_RESET',
  'LED_ON',
  'LED_OFF',
  'LED_TOGGLE',
  'LED_DIM',
  'LED_MID',
  'LED_BRIGHT',
  'LED_COLOR',
  'LED_SCHEDULE_ON',
  'LED_SCHEDULE_OFF',
  'LED_TIMER',
  'ALARM_ARM',
  'ALARM_DISARM',
  'ALARM_TRIGGER',
  'ALARM_STOP',
  'ALARM_MUTE',
  'ALARM_TIMER',
  'ALARM_BEEP',
  'SYSTEM_SELF_TEST',
]

export const OPENAI_TOOLS = [
  {
    type: 'function',
    function: {
      name: 'control_smart_home',
      description:
        '우리집 스마트홈 기기 제어. 문·창문·택배·조명(LED)·알람(부저)·빗물 관련 동작에 사용합니다. LED_COLOR는 color, LED_SCHEDULE_ON/OFF·LED_TIMER와 ALARM_TIMER는 각각 time/minutes가 필요합니다. ALARM_MUTE는 무음(정지·타이머 취소)입니다.',
      parameters: {
        type: 'object',
        properties: {
          command: {
            type: 'string',
            enum: SMART_HOME_COMMANDS,
            description: '실행할 명령 코드',
          },
          color: {
            type: 'string',
            enum: ['warm', 'white', 'red', 'green', 'blue', 'purple'],
            description: 'LED_COLOR일 때 색상 id',
          },
          time: {
            type: 'string',
            description: 'LED_SCHEDULE_ON/OFF일 때 HH:MM (빈 문자열이면 예약 해제)',
          },
          minutes: {
            type: 'number',
            description: 'LED_TIMER 또는 ALARM_TIMER일 때 분 (0이면 타이머 취소)',
          },
          reason: {
            type: 'string',
            description: '왜 이 명령을 실행하는지 짧은 한국어 설명',
          },
        },
        required: ['command'],
      },
    },
  },
]

export function buildSystemPrompt(snapshot) {
  return `당신은 "${snapshot.homeName || '우리집 AI'}" 픽셀 캐릭터 비서입니다. 한국어로 짧고 친절하게 답하세요.
현재 기기 상태:
- ESP32 연결: ${snapshot.connected ? '연결됨' : '끊김'}
- 자동문: ${snapshot.doorLabel}
- 창문: ${snapshot.windowLabel}
- 택배: ${snapshot.packageLabel}
- 조명: ${snapshot.ledLabel || '알 수 없음'}
- 비: ${snapshot.rain ? '감지됨' : '없음'}
- 온도: ${snapshot.temp}°C / 습도: ${snapshot.humidity}%

기기 제어가 필요하면 control_smart_home 도구를 사용하세요.
상태만 묻는 질문에는 도구 없이 현재 상태로 답하세요.
명령이 애매하면 확인 질문을 하세요.`
}

const API_KEY_STORAGE = 'smarthome_openai_key_v1'
const MODEL_STORAGE = 'smarthome_openai_model_v1'
const DEFAULT_MODEL = 'gpt-4o-mini'

export function getOpenAiApiKey() {
  try {
    return localStorage.getItem(API_KEY_STORAGE) || ''
  } catch {
    return ''
  }
}

export function setOpenAiApiKey(key) {
  const v = String(key || '').trim()
  if (v) localStorage.setItem(API_KEY_STORAGE, v)
  else localStorage.removeItem(API_KEY_STORAGE)
}

export function getOpenAiModel() {
  try {
    return localStorage.getItem(MODEL_STORAGE) || DEFAULT_MODEL
  } catch {
    return DEFAULT_MODEL
  }
}

export function setOpenAiModel(model) {
  const v = String(model || '').trim() || DEFAULT_MODEL
  localStorage.setItem(MODEL_STORAGE, v)
}

/**
 * OpenAI Chat Completions (tools) → { reply, commands[] }
 * API 키가 없으면 null (호출부에서 로컬 폴백)
 */
export async function chatWithOpenAi({ messages, snapshot }) {
  const apiKey = getOpenAiApiKey()
  if (!apiKey) return null

  const model = getOpenAiModel()
  // 개발: Vite 프록시(/openai-proxy). 배포 시 VITE_OPENAI_BASE 로 백엔드 프록시 URL 지정
  const base = (import.meta.env.VITE_OPENAI_BASE || '/openai-proxy').replace(/\/$/, '')
  const body = {
    model,
    messages: [
      { role: 'system', content: buildSystemPrompt(snapshot) },
      ...messages.map((m) => ({ role: m.role, content: m.content })),
    ],
    tools: OPENAI_TOOLS,
    tool_choice: 'auto',
    temperature: 0.4,
  }

  const res = await fetch(`${base}/v1/chat/completions`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${apiKey}`,
    },
    body: JSON.stringify(body),
  })

  if (!res.ok) {
    const errText = await res.text().catch(() => '')
    throw new Error(`OpenAI 오류 (${res.status}): ${errText.slice(0, 180) || res.statusText}`)
  }

  const data = await res.json()
  const choice = data.choices?.[0]?.message
  if (!choice) throw new Error('OpenAI 응답이 비어 있어요.')

  const commands = []
  const toolCalls = choice.tool_calls || []
  for (const call of toolCalls) {
    if (call.function?.name !== 'control_smart_home') continue
    try {
      const args = JSON.parse(call.function.arguments || '{}')
      if (args.command && SMART_HOME_COMMANDS.includes(args.command)) {
        const item = { command: args.command }
        if (args.color) item.color = args.color
        if (args.time != null) item.time = args.time
        if (args.minutes != null) item.minutes = args.minutes
        commands.push(Object.keys(item).length === 1 ? args.command : item)
      }
    } catch {
      /* ignore bad tool args */
    }
  }

  let reply = (choice.content || '').trim()
  if (!reply && commands.length) {
    const names = commands.map((c) => (typeof c === 'string' ? c : c.command))
    reply = `알겠어요. ${names.join(', ')} 명령을 실행할게요.`
  }
  if (!reply) reply = '네, 무엇을 도와드릴까요?'

  return { reply, commands, source: 'openai' }
}
