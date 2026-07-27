/** Web Bluetooth (Nordic UART) ↔ ESP32 ble_library.BLESimplePeripheral
 * iOS Safari는 미지원 → Bluefy 브라우저 사용
 */

export const NUS_SERVICE = '6e400001-b5a3-f393-e0a9-e50e24dcca9e'
export const NUS_RX = '6e400002-b5a3-f393-e0a9-e50e24dcca9e' // phone → ESP32 (write)
export const NUS_TX = '6e400003-b5a3-f393-e0a9-e50e24dcca9e' // ESP32 → phone (notify)

const NAME_PREFIX = 'ESP_'

let device = null
let server = null
let rxChar = null
let txChar = null
let rxBuffer = ''
let listeners = new Set()
let statusListeners = new Set()

function emit(event, detail) {
  listeners.forEach((fn) => {
    try {
      fn(event, detail)
    } catch {
      /* ignore */
    }
  })
}

function emitStatus(obj) {
  statusListeners.forEach((fn) => {
    try {
      fn(obj)
    } catch {
      /* ignore */
    }
  })
}

export function isWebBluetoothAvailable() {
  return typeof navigator !== 'undefined' && !!navigator.bluetooth
}

export function isBleConnected() {
  return !!(device && device.gatt && device.gatt.connected && rxChar)
}

export function onBleEvent(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

export function onBleStatus(fn) {
  statusListeners.add(fn)
  return () => statusListeners.delete(fn)
}

function handleTxValue(event) {
  const value = event.target.value
  if (!value) return
  const chunk = new TextDecoder('utf-8').decode(value)
  rxBuffer += chunk
  let idx
  while ((idx = rxBuffer.indexOf('\n')) >= 0) {
    const line = rxBuffer.slice(0, idx).trim()
    rxBuffer = rxBuffer.slice(idx + 1)
    if (!line) continue
    try {
      const obj = JSON.parse(line)
      emitStatus(obj)
      emit('message', obj)
    } catch {
      emit('message', { raw: line })
    }
  }
}

async function onDisconnected() {
  rxChar = null
  txChar = null
  server = null
  emit('disconnected', {})
}

export async function connectBle({ namePrefix = NAME_PREFIX } = {}) {
  if (!isWebBluetoothAvailable()) {
    throw new Error('이 브라우저는 Web Bluetooth를 지원하지 않아요. Chrome/Edge 또는 iOS Bluefy를 사용해 주세요.')
  }
  if (isBleConnected()) return device

  try {
    device = await navigator.bluetooth.requestDevice({
      // namePrefix 또는 NUS 서비스 UUID 중 하나라도 맞으면 표시
      filters: [{ namePrefix }, { services: [NUS_SERVICE] }],
      optionalServices: [NUS_SERVICE],
    })
  } catch (err) {
    if (err?.name === 'NotFoundError') {
      throw new Error(
        'ESP32를 찾지 못했어요. main.py 실행·Thonny에 "BLE advertising" 로그·PC 블루투스 ON·lib/ 업로드를 확인하세요.'
      )
    }
    throw err
  }

  device.addEventListener('gattserverdisconnected', onDisconnected)
  server = await device.gatt.connect()
  const service = await server.getPrimaryService(NUS_SERVICE)
  rxChar = await service.getCharacteristic(NUS_RX)
  txChar = await service.getCharacteristic(NUS_TX)
  await txChar.startNotifications()
  txChar.addEventListener('characteristicvaluechanged', handleTxValue)

  emit('connected', { name: device.name || namePrefix })
  return device
}

export async function disconnectBle() {
  try {
    if (txChar) {
      try {
        await txChar.stopNotifications()
      } catch {
        /* ignore */
      }
      txChar.removeEventListener('characteristicvaluechanged', handleTxValue)
    }
    if (device?.gatt?.connected) {
      device.gatt.disconnect()
    }
  } finally {
    device = null
    server = null
    rxChar = null
    txChar = null
    rxBuffer = ''
    emit('disconnected', {})
  }
}

/** NUS default ATT MTU ~23 → max ~20 payload. Chunk writes so ESP32 receives them. */
const BLE_WRITE_CHUNK = 18

async function writeRxChunked(bytes) {
  for (let i = 0; i < bytes.length; i += BLE_WRITE_CHUNK) {
    const chunk = bytes.slice(i, i + BLE_WRITE_CHUNK)
    // Prefer write-with-response (more reliable on Chrome ↔ ESP32)
    if (rxChar.properties.write) {
      await rxChar.writeValue(chunk)
    } else if (rxChar.properties.writeWithoutResponse) {
      await rxChar.writeValueWithoutResponse(chunk)
    } else {
      throw new Error('BLE RX characteristic is not writable')
    }
    // Give ESP32 IRQ time between chunks
    if (i + BLE_WRITE_CHUNK < bytes.length) {
      await new Promise((r) => setTimeout(r, 12))
    }
  }
}

/** Send command; waits briefly for a matching JSON reply (best-effort). */
export async function sendBleCommand(command, data = {}, { timeoutMs = 2500 } = {}) {
  if (!isBleConnected()) {
    throw new Error('BLE가 연결되지 않았어요')
  }
  // Compact JSON keeps first chunk meaningful; still chunked for MTU safety
  const payload = JSON.stringify({ command, data }) + '\n'
  const waitMs = String(command).startsWith('LED_') ? Math.max(timeoutMs, 4000) : timeoutMs

    const waitReply = new Promise((resolve) => {
    const timer = setTimeout(() => {
      off()
      resolve(null)
    }, waitMs)
    const off = onBleStatus((obj) => {
      if (!obj || typeof obj !== 'object') return
      // 명령 응답만 매칭 (이벤트 푸시 ok:1 로 오인하지 않음)
      if (obj.c === command || obj.command === command) {
        clearTimeout(timer)
        off()
        resolve(obj)
      }
    })
  })

  const encoded = new TextEncoder().encode(payload)
  try {
    await writeRxChunked(encoded)
  } catch (err) {
    throw new Error(err?.message || 'BLE 전송 실패')
  }

  return waitReply
}

/** Map compact ESP snapshot `s` or command reply into MockState patch fields */
export function snapshotToPatch(s, replyData) {
  const src = s && typeof s === 'object' ? s : {}
  const patch = {}
  if (src.door != null) patch.door = src.door
  if (src.window != null) patch.window = src.window
  if (src.package != null) patch.package = src.package
  if (src.package_baseline != null) patch.packageBaseline = !!src.package_baseline
  if (src.pkg_base_cm != null) patch.packageBaselineCm = src.pkg_base_cm
  if (src.pkg_dist_cm != null) patch.packageDistanceCm = src.pkg_dist_cm
  if (src.led_on != null) patch.ledOn = !!src.led_on
  if (src.led_color != null) patch.ledColor = src.led_color
  if (src.led_level != null) patch.ledLevel = src.led_level
  if (src.alarm_on != null) patch.alarmOn = !!src.alarm_on
  if (src.alarm_armed != null) patch.alarmArmed = !!src.alarm_armed
  if (replyData && typeof replyData === 'object') {
    if (replyData.baseline_cm != null) {
      patch.packageBaselineCm = replyData.baseline_cm
      patch.packageBaseline = true
      patch.package = 'EMPTY'
    }
  }
  return patch
}
