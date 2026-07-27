import { parseVoiceCommand } from '../utils/voiceCommands'
import { chatWithOpenAi } from './openaiChat'
import { doorLabel, ledLabel, packageLabel, windowLabel } from '../context/MockState'

/**
 * 사용자 한 턴 처리: OpenAI(키 있으면) → 없으면 로컬 규칙
 * @returns {{ reply: string, commands: Array<string|{command:string}>, source: 'openai'|'local' }}
 */
export async function handleAiTurn({ userText, state, history = [] }) {
  const text = String(userText || '').trim()
  if (!text) {
    return { reply: '메시지를 입력해 주세요.', commands: [], source: 'local' }
  }

  const snapshot = {
    connected: state.connected,
    homeName: state.homeName || '우리집 AI',
    doorLabel: doorLabel(state.door),
    windowLabel: windowLabel(state.window),
    packageLabel: packageLabel(state.package),
    ledLabel: ledLabel(state.ledOn, state.ledLevel, state.ledColor),
    rain: state.rain,
    temp: state.temp,
    humidity: state.humidity,
  }

  try {
    const ai = await chatWithOpenAi({
      messages: [...history, { role: 'user', content: text }],
      snapshot,
    })
    if (ai) return ai
  } catch (err) {
    const msg = err?.message || 'OpenAI 호출에 실패했어요.'
    // 키는 있는데 실패 → 로컬 폴백 + 안내
    const local = localReply(text, snapshot)
    return {
      reply: `${local.reply}\n\n(참고: ${msg})`,
      commands: local.commands,
      source: 'local',
    }
  }

  return localReply(text, snapshot)
}

function localReply(text, snapshot) {
  const parsed = parseVoiceCommand(text)
  if (parsed) {
    const cmd = parsed.payload
      ? { command: parsed.command, ...parsed.payload }
      : parsed.command
    return {
      reply: `알겠어요. ${parsed.label} 실행할게요.`,
      commands: [cmd],
      source: 'local',
    }
  }

  const t = text.toLowerCase()
  if (/문|door/.test(t) && /상태|어때|잠|열/.test(t)) {
    return {
      reply: `자동문은 지금 ${snapshot.doorLabel} 상태예요.`,
      commands: [],
      source: 'local',
    }
  }
  if (/창문|window/.test(t) && /상태|어때|열|닫/.test(t)) {
    return {
      reply: `창문은 지금 ${snapshot.windowLabel}이에요.${snapshot.rain ? ' 비가 감지된 상태예요.' : ''}`,
      commands: [],
      source: 'local',
    }
  }
  if (/택배|package/.test(t)) {
    return {
      reply: `택배 감지는 ${snapshot.packageLabel}이에요.`,
      commands: [],
      source: 'local',
    }
  }
  if (/조명|불|led/.test(t) && /상태|어때/.test(t)) {
    return {
      reply: `조명은 지금 ${snapshot.ledLabel}이에요.`,
      commands: [],
      source: 'local',
    }
  }
  if (/상태|어때|요약|집/.test(t)) {
    return {
      reply: `지금은 문 ${snapshot.doorLabel}, 창문 ${snapshot.windowLabel}, 조명 ${snapshot.ledLabel}, 택배 ${snapshot.packageLabel}이에요. 온도는 ${snapshot.temp}°C예요.`,
      commands: [],
      source: 'local',
    }
  }

  return {
    reply:
      '로컬 모드예요. 「문 열어줘」「불 켜줘」「빨간 불로」처럼 말해 주시거나, 설정에서 OpenAI API 키를 넣으면 더 자연스럽게 대화해요.',
    commands: [],
    source: 'local',
  }
}
