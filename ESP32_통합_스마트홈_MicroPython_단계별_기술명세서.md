# ESP32 통합 스마트홈 MicroPython 단계별 기술명세서

> **프로젝트:** ESP32 기반 통합 스마트홈  
> **1차 개발 범위:** ESP32 로컬 펌웨어만 구현  
> **개발 언어:** MicroPython  
> **개발 도구:** Cursor  
> **대상 보드:** ESP32  
> **웹·앱:** 1차 펌웨어가 안정화된 뒤 별도 단계에서 구현  
> **포함 기능:** 스마트 자동문, 빗물 감지 자동창문, 택배 도착·수거 감지, OLED 픽셀 캐릭터 비서  
> **작성 목적:** 기능을 한꺼번에 구현하지 않고, 작은 단위로 제작·검증·통합하여 오류를 줄이기 위한 작업 기준서

---

## 0. 문서 사용 방법

이 문서는 Cursor에게 한 번에 전체 프로젝트를 만들어 달라고 요청하기 위한 문서가 아니다.

반드시 아래 원칙으로 진행한다.

1. 한 단계에서 지정한 파일만 작성하거나 수정한다.
2. 각 단계가 실제 ESP32에서 통과한 뒤 다음 단계로 이동한다.
3. 하드웨어 드라이버를 먼저 검증하고, 자동화 로직은 나중에 연결한다.
4. 서보모터 2개를 동시에 연결하기 전에 각각 단독 테스트한다.
5. 센서값은 실제 측정값을 확인한 뒤 임계값을 확정한다.
6. 긴 `time.sleep()`을 사용하지 않는다.
7. 오류가 발생해도 다른 기능이 계속 실행되도록 예외를 기능 단위로 격리한다.
8. 웹 서버, Wi-Fi, 앱, 클라우드, OpenAI API는 이번 1차 범위에 넣지 않는다.
9. 각 단계가 끝날 때 Git 커밋 또는 프로젝트 복사본을 남긴다.
10. Cursor가 기존 인터페이스를 임의로 바꾸지 못하도록 매 프롬프트에 수정 범위를 명시한다.

권장 진행 방식:

```text
기술명세서에서 현재 단계 확인
→ Cursor에 해당 단계 프롬프트만 입력
→ 생성된 코드 검토
→ ESP32에 필요한 파일만 업로드
→ 시리얼 로그와 실제 하드웨어 테스트
→ 완료 기준 체크
→ 실패하면 현재 단계만 수정
→ 통과 후 커밋
→ 다음 단계 진행
```

---

# 1. 1차 개발 범위

## 1.1 구현할 기능

### 스마트 자동문

- 4채널 터치패널을 숫자 `1`, `2`, `3`, `4`로 사용
- 기본 비밀번호 `1 → 3 → 2 → 4`
- 비밀번호 성공 시 문 빠르게 열기
- 일정 시간 열린 상태 유지
- 문 천천히 닫기
- 닫힘 중 PIR 움직임 감지 시 정지
- 움직임이 사라지고 안전 대기시간이 지나면 중단 위치에서 닫힘 재개
- 3회 연속 실패 시 10초 입력 잠금
- 수동 열기·닫기 명령 인터페이스 준비

### 빗물 감지 자동창문

- 빗물센서 ADC 값 측정
- 최근 정상값 5개 평균
- 젖은 상태가 2초 이상 유지될 때 비 확정
- 비 확정 시 창문을 `0°`로 닫기
- 창문 열림은 `90°`
- 비가 그쳐도 자동으로 다시 열지 않기
- 수동 열기·닫기 명령 인터페이스 준비

### 택배 감지

- 초음파 거리센서로 택배 공간 거리 측정
- 최근 정상 거리 5개의 중앙값 사용
- 빈 공간 기준 거리 수동 보정
- 기준 거리보다 10cm 이상 짧은 상태가 5초 유지되면 도착
- 기준 거리와 5cm 이내로 돌아온 상태가 5초 유지되면 수거
- Echo 타임아웃과 잘못된 거리값 처리

### OLED 픽셀 캐릭터 비서

- OLED가 AI 모델을 직접 실행하지 않음
- 각 기능의 이벤트를 픽셀 캐릭터 표정과 짧은 애니메이션으로 표시
- 비밀번호 성공 시에만 환영 애니메이션
- 일반 PIR 움직임만으로 환영 애니메이션을 실행하지 않음
- 자동문 정지, 비 감지, 택배 도착·수거, 오류 상태 표시
- OLED 오류가 나도 자동문·창문·택배 기능은 계속 실행

---

## 1.2 이번 단계에서 구현하지 않을 기능

다음 항목은 로컬 펌웨어가 안정화된 뒤 2차 개발에서 진행한다.

- Wi-Fi 연결
- HTTP 서버
- WebSocket
- MQTT
- 스마트폰 웹앱
- 외부 서버 배포
- 사용자 계정
- 원격 알림
- OpenAI API 연동
- 음성 인식
- 데이터베이스
- 클라우드 로그
- OTA 업데이트

단, 나중에 웹앱을 연결할 수 있도록 `command_manager`와 `state_store` 인터페이스는 미리 만든다. 이번 단계에서는 시리얼 명령이나 테스트 코드만으로 호출한다.

---

# 2. 통합 하드웨어 기준

## 2.1 권장 핀 맵

아래 핀 맵은 업로드된 기능별 명세를 통합한 초기 기준이다.

| 장치 | ESP32 GPIO | 방향 | 비고 |
|---|---:|---|---|
| 터치패널 1 | 17 | 입력 | 숫자 1 |
| 터치패널 2 | 5 | 입력 | 숫자 2, 부팅 영향 여부 확인 |
| 터치패널 3 | 18 | 입력 | 숫자 3 |
| 터치패널 4 | 19 | 입력 | 숫자 4 |
| 현관문 서보 | 4 | PWM 출력 | 부팅 영향 여부를 단독 시험 |
| 창문 서보 | 16 | PWM 출력 | 닫힘 0°, 열림 90° |
| 문 근처 PIR | 34 | 입력 전용 | 내부 풀업·풀다운에 의존하지 않음 |
| 빗물센서 AO | 35 | ADC 입력 전용 | 최대 전압 확인 |
| 초음파 TRIG | 32 | 출력 | 짧은 펄스 |
| 초음파 ECHO | 33 | 입력 | 5V Echo면 분압 필수 |
| 피에조 부저 | 23 | PWM 또는 디지털 출력 | 능동·수동 부저 확인 |
| RGB LED R | 25 | 출력 | LED 종류 확인 |
| RGB LED G | 26 | 출력 | LED 종류 확인 |
| RGB LED B | 27 | 출력 | LED 종류 확인 |
| LCD·OLED SDA | 21 | I2C | 주소가 다를 때 공유 |
| LCD·OLED SCL | 22 | I2C | 주소가 다를 때 공유 |

핀은 `pins.py` 한 곳에서만 정의한다. 각 드라이버 파일에 숫자를 직접 적지 않는다.

---

## 2.2 핀 충돌 점검

코드 작성 전 아래 항목을 확인한다.

```text
[ ] GPIO 번호가 중복되지 않는다.
[ ] GPIO34, GPIO35는 출력으로 사용하지 않는다.
[ ] GPIO4와 GPIO5에 연결한 장치가 부팅 시 비정상 신호를 만들지 않는다.
[ ] LCD와 OLED I2C 주소가 서로 다르다.
[ ] 초음파센서 Echo가 3.3V 범위로 낮춰져 있다.
[ ] 빗물센서 AO가 3.3V를 넘지 않는다.
[ ] 서보 전원과 ESP32 전원의 GND가 공통이다.
```

GPIO4 또는 GPIO5 때문에 부팅이 불안정한 경우 임의로 핀을 바꾸지 않는다. 먼저 현재 스마트홈 전체 핀 사용표를 작성한 뒤, 사용하지 않는 핀으로 이동하고 `pins.py`만 수정한다.

---

## 2.3 전원 구성

서보모터 2개의 전원을 ESP32 3.3V 핀에서 공급하지 않는다.

권장 연결:

```text
외부 5V 전원 (+) ─┬─ 현관문 서보 VCC
                  └─ 창문 서보 VCC

외부 5V 전원 (-) ─┬─ 현관문 서보 GND
                  ├─ 창문 서보 GND
                  └─ ESP32 GND

ESP32 GPIO4  ─────── 현관문 서보 Signal
ESP32 GPIO16 ─────── 창문 서보 Signal
```

필수 조건:

- ESP32 GND와 외부 5V GND 공통 연결
- 서보 전원선은 가능한 짧고 굵게 구성
- 서보가 움직일 때 OLED나 ESP32가 재부팅되면 전원 부족을 먼저 의심
- 서보 2개를 동시에 움직이는 기능은 초기 버전에서 피함
- 가능하면 외부 5V 전원 출력 근처에 전해콘덴서를 추가
- 전원을 끈 상태에서 배선을 변경

---

## 2.4 초음파 Echo 전압 보호

일반적인 5V 초음파센서를 사용할 경우 Echo 신호를 ESP32에 직접 연결하지 않는다.

예시 분압:

```text
초음파 ECHO ── 1kΩ ──┬── ESP32 GPIO33
                      │
                     2kΩ
                      │
                     GND
```

실제 저항값은 가지고 있는 부품에 맞게 구성하되, GPIO33에 들어가는 전압이 약 3.3V 이하가 되도록 한다.

---

## 2.5 I2C 공유 조건

LCD와 OLED는 다음 조건에서 GPIO21·22를 공유한다.

```text
ESP32 GPIO21 ─┬─ LCD SDA
              └─ OLED SDA

ESP32 GPIO22 ─┬─ LCD SCL
              └─ OLED SCL
```

먼저 I2C 스캔으로 실제 주소를 확인한다.

예상 예:

```text
OLED: 0x3C 또는 0x3D
LCD : 0x27 또는 0x3F
```

주소가 같거나 장치가 스캔되지 않으면 통합 코드를 작성하기 전에 하드웨어 문제를 해결한다.

---

# 3. 소프트웨어 설계 원칙

## 3.1 계층 분리

```text
drivers
  └─ 센서 측정과 장치 제어만 담당

features
  └─ 측정값을 이용한 상태 판단과 자동화 담당

core
  └─ 로그, 이벤트, 상태 저장, 명령 전달 담당

assets
  └─ OLED 프레임 데이터 담당

main.py
  └─ 객체 생성, 스케줄 등록, 전체 업데이트 순서 담당
```

예시:

```text
rain_sensor.py는 ADC를 읽고 평균값을 제공한다.
rain_window.py가 비인지 판단하고 창문을 닫는다.

ultrasonic.py는 거리만 측정한다.
package_detector.py가 택배 도착·수거를 판단한다.

servo.py는 목표 각도로 이동한다.
smart_door.py가 빠른 열림, 느린 닫힘, 정지를 판단한다.
```

드라이버가 알림을 직접 표시하거나 다른 기능의 상태를 결정하지 않는다.

---

## 3.2 비차단 방식

금지:

```python
time.sleep(5)
while servo_is_moving:
    pass
```

허용:

```python
now_ms = time.ticks_ms()

if time.ticks_diff(now_ms, started_at) >= wait_ms:
    # 다음 상태로 전환
```

아주 짧은 하드웨어 펄스를 만들기 위한 `sleep_us()`는 사용할 수 있다.

메인 루프는 다음 기능을 계속 반복 실행해야 한다.

```text
터치 입력
PIR 확인
빗물센서 업데이트
초음파센서 업데이트
서보 2개 업데이트
기능 상태 머신 업데이트
이벤트 처리
OLED 애니메이션 업데이트
LCD·RGB·부저 업데이트
```

---

## 3.3 오류 격리

한 기능의 예외가 전체 시스템을 종료시키지 않게 한다.

```python
try:
    rain_sensor.update(now_ms)
except Exception as exc:
    logger.error("RAIN_SENSOR", exc)
```

단, 모든 오류를 무조건 숨기면 안 된다.

각 드라이버는 다음 정보를 제공한다.

```text
마지막 오류
연속 오류 횟수
정상 여부
마지막 정상값
```

기능은 연속 오류가 기준 횟수를 넘을 때만 `ERROR` 또는 `SENSOR_ERROR`로 전환한다.

---

## 3.4 상태 변경 시에만 이벤트 발생

잘못된 예:

```python
# 매 루프마다 같은 이벤트가 계속 쌓임
event_queue.push({"type": "RAIN_DETECTED"})
```

올바른 예:

```python
def _set_state(self, new_state, now_ms):
    if self.state == new_state:
        return

    previous = self.state
    self.state = new_state
    self.event_queue.push({
        "type": "STATE_CHANGED",
        "source": "rain_window",
        "timestamp": now_ms,
        "data": {
            "previous": previous,
            "current": new_state,
        },
    })
```

---

## 3.5 MicroPython 호환 규칙

ESP32 펌웨어 코드에서 사용하지 않는다.

```text
dataclasses
threading
pathlib
requests
asyncio 기반 구조를 한꺼번에 도입하는 것
대용량 JSON 로그
무제한 리스트
무제한 이벤트 큐
```

사용 가능 예:

```text
machine
time
gc
ujson
os
collections의 제한된 기능
```

프로젝트 초기 버전은 단순한 동기식 메인 루프와 `time.ticks_ms()` 기반 스케줄러를 사용한다.

---

# 4. 권장 프로젝트 구조

```text
smart_home/
├─ boot.py
├─ main.py
├─ config.py
├─ pins.py
│
├─ core/
│  ├─ __init__.py
│  ├─ logger.py
│  ├─ scheduler.py
│  ├─ event_queue.py
│  ├─ state_store.py
│  └─ command_manager.py
│
├─ drivers/
│  ├─ __init__.py
│  ├─ servo.py
│  ├─ touchpad.py
│  ├─ pir_sensor.py
│  ├─ rain_sensor.py
│  ├─ ultrasonic.py
│  ├─ oled_display.py
│  ├─ lcd_display.py
│  ├─ rgb_led.py
│  └─ buzzer.py
│
├─ features/
│  ├─ __init__.py
│  ├─ smart_door.py
│  ├─ rain_window.py
│  ├─ package_detector.py
│  ├─ notification_manager.py
│  └─ display_manager.py
│
├─ assets/
│  ├─ __init__.py
│  └─ oled_frames.py
│
├─ tests/
│  ├─ test_00_pins.py
│  ├─ test_01_i2c_scan.py
│  ├─ test_02_oled_basic.py
│  ├─ test_03_lcd_basic.py
│  ├─ test_04_rgb_buzzer.py
│  ├─ test_05_servo_door.py
│  ├─ test_06_servo_window.py
│  ├─ test_07_rain_sensor.py
│  ├─ test_08_rain_window.py
│  ├─ test_09_ultrasonic.py
│  ├─ test_10_package_detector.py
│  ├─ test_11_touchpad.py
│  ├─ test_12_pir.py
│  ├─ test_13_smart_door.py
│  ├─ test_14_oled_events.py
│  └─ test_15_integration.py
│
└─ tools/
   └─ convert_oled_sheet.py
```

`tools/convert_oled_sheet.py`는 PC에서만 실행하는 선택 도구다. ESP32에는 업로드하지 않는다.

---

# 5. 공통 설정 명세

## 5.1 `pins.py`

```python
PIN_TOUCH_1 = 17
PIN_TOUCH_2 = 5
PIN_TOUCH_3 = 18
PIN_TOUCH_4 = 19

PIN_DOOR_SERVO = 4
PIN_WINDOW_SERVO = 16

PIN_DOOR_PIR = 34
PIN_RAIN_SENSOR = 35

PIN_ULTRASONIC_TRIG = 32
PIN_ULTRASONIC_ECHO = 33

PIN_BUZZER = 23

PIN_RGB_R = 25
PIN_RGB_G = 26
PIN_RGB_B = 27

PIN_I2C_SDA = 21
PIN_I2C_SCL = 22
```

---

## 5.2 `config.py`

초기값:

```python
FEATURES = {
    "door": True,
    "rain_window": True,
    "package_detector": True,
    "oled": True,
    "lcd": True,
    "rgb_led": True,
    "buzzer": True,
}

SYSTEM = {
    "loop_sleep_ms": 3,
    "event_queue_max": 24,
    "gc_interval_ms": 30000,
    "status_log_interval_ms": 5000,
}

I2C = {
    "bus_id": 0,
    "freq": 400000,
    "oled_address": None,
    "lcd_address": None,
}

SERVO = {
    "frequency_hz": 50,
    "min_angle": 0,
    "max_angle": 180,
    "min_pulse_us": 500,
    "max_pulse_us": 2500,
}

DOOR = {
    "password": [1, 3, 2, 4],
    "input_timeout_ms": 8000,
    "open_duration_ms": 4000,
    "max_failures": 3,
    "lockout_ms": 10000,
    "touch_debounce_ms": 180,

    "door_closed_angle": 0,
    "door_open_angle": 90,

    "open_step": 5,
    "open_interval_ms": 10,
    "close_step": 1,
    "close_interval_ms": 30,

    "motion_clear_delay_ms": 1500,
    "pir_warmup_ms": 30000,
    "pause_on_motion": True,
}

RAIN_WINDOW = {
    "sample_interval_ms": 200,
    "sample_count": 5,
    "wet_threshold": 1800,
    "wet_when_lower": True,
    "rain_confirm_ms": 2000,
    "dry_confirm_ms": 10000,

    "window_closed_angle": 0,
    "window_open_angle": 90,

    "auto_reopen": False,
    "allow_manual_open_during_rain": True,
    "max_consecutive_errors": 5,
}

PACKAGE = {
    "sample_interval_ms": 500,
    "sample_count": 5,
    "arrival_difference_cm": 10,
    "pickup_difference_cm": 5,
    "arrival_confirm_ms": 5000,
    "pickup_confirm_ms": 5000,
    "min_valid_cm": 2,
    "max_valid_cm": 300,
    "max_consecutive_errors": 5,
}

OLED = {
    "enabled": True,
    "width": 128,
    "height": 64,
    "address": None,
    "default_frame": "IDLE",
    "boot_frame": "BOOT",
    "error_frame": "ERROR",
    "notification_hold_ms": 2500,
    "animation_interval_ms": 250,
    "welcome_frame_interval_ms": 250,
    "welcome_hold_ms": 2000,
    "blink_interval_ms": 5000,
    "contrast": 180,
    "sleep_timeout_ms": 60000,
}
```

`wet_threshold`는 임시값이다. 실제 센서의 마른 값·젖은 값을 측정한 뒤 변경한다.

서보 펄스 범위도 실제 서보에 따라 조정해야 한다. 끝 각도에서 떨리면 각도 또는 펄스 범위를 줄인다.

---

# 6. 공통 핵심 모듈 인터페이스

## 6.1 Logger

```python
class Logger:
    def debug(self, tag, message):
        pass

    def info(self, tag, message):
        pass

    def warning(self, tag, message):
        pass

    def error(self, tag, message):
        pass
```

로그 형식:

```text
[00125000][INFO][DOOR] LOCKED -> INPUT
[00127000][INFO][RAIN] RAIN_CHECKING -> RAIN_CONFIRMED
[00130000][ERROR][ULTRASONIC] echo timeout
```

반복 센서값은 매 루프 출력하지 않는다. 디버그 테스트 파일에서만 반복 출력한다.

---

## 6.2 EventQueue

```python
class EventQueue:
    def __init__(self, max_size=24):
        pass

    def push(self, event):
        pass

    def pop(self):
        pass

    def has_items(self):
        pass

    def clear(self):
        pass

    def size(self):
        pass
```

규칙:

- 최대 크기 제한
- 큐가 가득 차면 낮은 중요도의 오래된 이벤트를 제거하거나 새 이벤트를 거부하고 로그 기록
- 이벤트 데이터에 큰 문자열이나 비트맵을 넣지 않음
- 비밀번호 원문을 이벤트에 넣지 않음

---

## 6.3 StateStore

초기 구조:

```python
{
    "system": {
        "ready": False,
        "uptime_ms": 0,
        "last_error": None,
    },
    "sensors": {
        "rain_raw": None,
        "rain_average": None,
        "rain_detected": False,
        "rain_sensor_valid": False,

        "package_distance_cm": None,
        "package_baseline_cm": None,
        "package_sensor_valid": False,

        "door_motion": False,
        "door_motion_sensor_ready": False,
    },
    "devices": {
        "door": "UNKNOWN",
        "door_angle": None,
        "door_target_angle": None,

        "window": "UNKNOWN",
        "window_angle": None,

        "package": "UNCALIBRATED",

        "oled_frame": None,
    },
    "security": {
        "door_failed_attempts": 0,
        "door_lockout": False,
        "door_input_length": 0,
    },
    "automation": {
        "door": True,
        "rain_window": True,
        "package_detector": True,
    },
    "alerts": {
        "door_motion_pause": False,
        "door_lockout": False,
        "rain": False,
        "package": False,
    },
    "health": {
        "oled": {"ok": False, "error_count": 0},
        "rain_sensor": {"ok": False, "error_count": 0},
        "ultrasonic": {"ok": False, "error_count": 0},
        "door_servo": {"ok": False, "error_count": 0},
        "window_servo": {"ok": False, "error_count": 0},
        "door_pir": {"ok": False, "error_count": 0},
        "touchpad": {"ok": False, "error_count": 0},
    },
}
```

StateStore는 향후 웹앱이 읽을 데이터의 기준이 된다. 이번 단계에서는 네트워크로 보내지 않는다.

---

## 6.4 CommandManager

지원 명령:

```text
GET_STATUS

DOOR_OPEN
DOOR_CLOSE
DOOR_LOCK
DOOR_PAUSE
DOOR_RESUME

WINDOW_OPEN
WINDOW_CLOSE
RAIN_AUTO_ON
RAIN_AUTO_OFF

PACKAGE_CALIBRATE
PACKAGE_RESET

OLED_FRAME
SYSTEM_SELF_TEST
```

인터페이스:

```python
class CommandManager:
    def register(self, command_name, handler):
        pass

    def execute(self, command_name, data=None):
        pass
```

반환 형식:

```python
{
    "success": True,
    "command": "WINDOW_CLOSE",
    "message": "Window closing",
    "data": {},
}
```

---

# 7. 이벤트 표준

이벤트 공통 구조:

```python
{
    "type": "PACKAGE_ARRIVED",
    "source": "package_detector",
    "timestamp": 125000,
    "data": {
        "distance_cm": 18.5,
        "baseline_cm": 30.0,
    },
}
```

필수 필드:

```text
type
source
timestamp
data
```

`data`는 필요 없더라도 빈 딕셔너리로 둔다.

---

## 7.1 자동문 이벤트

```text
TOUCH_INPUT
PASSWORD_INPUT_STARTED
PASSWORD_INPUT_TIMEOUT
PASSWORD_ACCEPTED
PASSWORD_REJECTED
DOOR_OPENING_FAST
DOOR_OPENED
DOOR_CLOSING_SLOW
DOOR_PAUSED_BY_MOTION
DOOR_MOTION_CLEARED
DOOR_CLOSING_RESUMED
DOOR_CLOSED
DOOR_LOCKOUT
DOOR_LOCKOUT_CLEARED
DOOR_MANUAL_OPEN
DOOR_MANUAL_CLOSE
DOOR_ERROR
```

---

## 7.2 빗물·창문 이벤트

```text
RAIN_CHECKING
RAIN_CHECK_CANCELLED
RAIN_DETECTED
WINDOW_CLOSING
WINDOW_CLOSED_BY_RAIN
RAIN_CLEARED
WINDOW_MANUAL_OPEN
WINDOW_MANUAL_CLOSE
RAIN_SENSOR_ERROR
RAIN_SENSOR_RECOVERED
WINDOW_SERVO_ERROR
```

---

## 7.3 택배 이벤트

```text
PACKAGE_CALIBRATED
PACKAGE_ARRIVAL_CHECKING
PACKAGE_ARRIVED
PACKAGE_ARRIVAL_CANCELLED
PACKAGE_PICKUP_CHECKING
PACKAGE_PICKED_UP
PACKAGE_PICKUP_CANCELLED
PACKAGE_RESET
PACKAGE_SENSOR_ERROR
PACKAGE_SENSOR_RECOVERED
```

---

## 7.4 OLED·시스템 이벤트

```text
SYSTEM_BOOT
SYSTEM_READY
DEVICE_ERROR
OLED_ERROR
OLED_RECOVERED
```

---

# 8. 알림 우선순위

| 우선순위 | 상태 |
|---:|---|
| 100 | 시스템 또는 장치 오류 |
| 90 | 자동문 입력 잠금 |
| 80 | 자동문 닫힘 중 움직임 감지 |
| 70 | 비 감지 |
| 60 | 비밀번호 실패 |
| 50 | 택배 도착 |
| 40 | 비밀번호 성공 환영 |
| 30 | 택배 수거 |
| 20 | 일반 장치 성공 |
| 10 | 기본 IDLE |

예:

```text
WELCOME 애니메이션 중 DOOR_PAUSED_BY_MOTION 발생
→ WELCOME 중단
→ DOOR_WAIT 표시

PACKAGE 표시 중 DEVICE_ERROR 발생
→ PACKAGE 중단
→ ERROR 표시
```

알림이 끝나면 무조건 `IDLE`로 가기 전에 대기 중인 다음 알림을 확인한다.

---

# 9. 기능별 상태 머신

## 9.1 스마트 자동문

상태:

```text
DISABLED
LOCKED
INPUT
CHECKING
OPENING_FAST
OPEN
CLOSING_SLOW
PAUSED_BY_MOTION
LOCKOUT
ERROR
```

흐름:

```text
LOCKED
  │ 첫 숫자
  ▼
INPUT
  │ 4자리 입력
  ▼
CHECKING
  ├─ 실패 ──▶ LOCKED 또는 LOCKOUT
  └─ 성공
       ▼
OPENING_FAST
       ▼
OPEN
       │ 열린 시간 경과
       ▼
CLOSING_SLOW
       ├─ 움직임 ──▶ PAUSED_BY_MOTION
       │                 │ 움직임 해제 + 1.5초
       │                 └──────────────▶ CLOSING_SLOW
       ▼
LOCKED
```

안전 규칙:

- PIR가 준비되지 않았거나 오류면 자동 닫힘을 보류하는 안전 정책을 기본값으로 사용
- PIR은 실제 끼임 방지 장치가 아니라 교육용 보조 감지
- 수동 `DOOR_CLOSE`도 기본적으로 움직임 정지 기능 적용
- 비밀번호 원문을 로그나 상태 저장소에 남기지 않음

---

## 9.2 빗물 감지 자동창문

상태:

```text
DISABLED
DRY
RAIN_CHECKING
RAIN_CONFIRMED
CLOSING
CLOSED_BY_RAIN
RAIN_CLEARED
MANUAL
ERROR
```

흐름:

```text
DRY
  │ 젖은 평균값
  ▼
RAIN_CHECKING
  ├─ 2초 전에 마름 ──▶ DRY
  └─ 2초 유지
       ▼
RAIN_CONFIRMED
       ▼
CLOSING
       ▼
CLOSED_BY_RAIN
       │ 마른 상태 10초
       ▼
RAIN_CLEARED
       │ 자동 열림 없음
       └─ 수동 WINDOW_OPEN 대기
```

핵심 규칙:

```text
창문 닫힘 = 0°
창문 열림 = 90°
최근 정상 ADC 5개 평균
젖음 2초 유지 후 비 확정
비 해제 후 자동 재개방 금지
```

---

## 9.3 택배 감지

상태:

```text
DISABLED
UNCALIBRATED
EMPTY
ARRIVAL_CHECKING
ARRIVED
PICKUP_CHECKING
PICKED_UP
SENSOR_ERROR
```

흐름:

```text
UNCALIBRATED
  │ PACKAGE_CALIBRATE
  ▼
EMPTY
  │ 기준보다 10cm 이상 짧음
  ▼
ARRIVAL_CHECKING
  ├─ 5초 전에 복귀 ──▶ EMPTY
  └─ 5초 유지
       ▼
ARRIVED
  │ 기준 거리와 5cm 이내
  ▼
PICKUP_CHECKING
  ├─ 5초 전에 다시 짧아짐 ──▶ ARRIVED
  └─ 5초 유지
       ▼
PICKED_UP
       ▼
EMPTY
```

---

# 10. 공통 서보 드라이버 명세

자동문과 창문은 하나의 범용 `Servo` 클래스를 사용한다.

```python
class Servo:
    def __init__(
        self,
        pin,
        frequency_hz=50,
        min_angle=0,
        max_angle=180,
        min_pulse_us=500,
        max_pulse_us=2500,
        initial_angle=None,
        logger=None
    ):
        pass

    def set_angle(self, angle):
        pass

    def move_to(self, angle, step=1, interval_ms=20):
        pass

    def update(self, now_ms):
        pass

    def pause(self):
        pass

    def resume(self):
        pass

    def is_paused(self):
        pass

    def is_moving(self):
        pass

    def get_current_angle(self):
        pass

    def get_target_angle(self):
        pass

    def stop(self):
        pass

    def deinit(self):
        pass

    def get_last_error(self):
        pass
```

규칙:

- `move_to()`는 목표, step, interval만 저장
- 실제 각도 변경은 `update(now_ms)`에서 한 단계씩 수행
- `pause()`는 현재 각도를 유지하고 목표 각도는 보존
- `resume()`은 중단 위치에서 기존 목표로 계속 이동
- 범위를 벗어난 각도는 제한하거나 오류 반환
- 같은 목표각도에 이미 도착해 있으면 다시 움직이지 않음
- PWM 오류가 발생하면 해당 서보만 오류 처리
- 부팅 직후 갑자기 움직이는 문제를 줄이기 위해 `initial_angle` 정책을 설정 가능하게 구성

---

# 11. OLED 픽셀 캐릭터 명세

## 11.1 원본 이미지 처리

업로드한 캐릭터 이미지는 4열 × 2행의 픽셀 캐릭터 시트로 취급한다.

초기 셀 이름:

```text
R1C1  R1C2  R1C3  R1C4
R2C1  R2C2  R2C3  R2C4
```

캐릭터 의미를 코드에 바로 고정하지 않는다. 먼저 각 셀을 OLED에 표시해 보고 실제 표정과 사용 상황을 확인한 뒤 프레임 이름을 연결한다.

권장 작업:

1. 원본 PNG를 PC에서 연다.
2. 4×2 셀로 분할한다.
3. 각 셀에서 검은 여백을 자동 제거한다.
4. 비율을 유지하며 128×64 안에 맞춘다.
5. 흑백 1비트로 변환한다.
6. ESP32에서 읽을 수 있는 `bytearray` 또는 도형 데이터로 저장한다.
7. 각 프레임을 실제 OLED에서 확인한다.
8. 잘림, 두께, 반전 여부를 보정한다.

PC 변환 도구는 `tools/convert_oled_sheet.py`로 두고 ESP32에는 업로드하지 않는다.

---

## 11.2 필수 프레임

```text
BOOT
IDLE
WELCOME_1
WELCOME_2
WELCOME_3
WELCOME_4
HAPPY
WARNING
LOCKOUT
DOOR_WAIT
CLOSING
RAIN
PACKAGE
PACKAGE_PICKED
ERROR
LISTENING
THINKING
AI_OFFLINE
```

현재 1차 구현에서 실제로 사용하는 핵심 프레임:

```text
BOOT
IDLE
WELCOME_1~4
WARNING
LOCKOUT
DOOR_WAIT
CLOSING
RAIN
PACKAGE
PACKAGE_PICKED
ERROR
```

`LISTENING`, `THINKING`, `AI_OFFLINE`은 향후 AI 기능 확장용으로 데이터와 이름만 준비할 수 있다. 네트워크나 AI API는 구현하지 않는다.

사용하지 않는 프레임:

```text
RAIN_CLEARED
HOME
AWAY
MOTION_ALERT
```

---

## 11.3 이벤트와 프레임 연결

```python
EVENT_FRAME_MAP = {
    "SYSTEM_READY": "IDLE",

    "PASSWORD_ACCEPTED": "WELCOME",
    "PASSWORD_REJECTED": "WARNING",
    "DOOR_LOCKOUT": "LOCKOUT",

    "DOOR_PAUSED_BY_MOTION": "DOOR_WAIT",
    "DOOR_CLOSING_RESUMED": "CLOSING",
    "DOOR_CLOSED": "IDLE",

    "RAIN_DETECTED": "RAIN",
    "WINDOW_CLOSED_BY_RAIN": "RAIN",

    "PACKAGE_ARRIVED": "PACKAGE",
    "PACKAGE_PICKED_UP": "PACKAGE_PICKED",

    "DEVICE_ERROR": "ERROR",
    "DOOR_ERROR": "ERROR",
    "RAIN_SENSOR_ERROR": "ERROR",
    "PACKAGE_SENSOR_ERROR": "ERROR",
}
```

연결하지 않는 이벤트:

```python
"MOTION_DETECTED": "WELCOME"
"RAIN_CLEARED": "RAIN_CLEARED"
"HOME_MODE_STARTED": "HOME"
"AWAY_MODE_STARTED": "AWAY"
```

---

## 11.4 OLED 드라이버 인터페이스

```python
class OLEDDisplay:
    def clear(self):
        pass

    def show_frame(self, frame_name):
        pass

    def show_frame_if_changed(self, frame_name):
        pass

    def start_animation(
        self,
        animation_name,
        frame_interval_ms,
        loop=False
    ):
        pass

    def stop_animation(self):
        pass

    def update(self, now_ms):
        pass

    def show_text(self, text, x=0, y=0):
        pass

    def set_contrast(self, value):
        pass

    def power_on(self):
        pass

    def power_off(self):
        pass

    def get_last_error(self):
        pass
```

OLED 컨트롤러가 SSD1306인지 SH1106인지 먼저 확인한다. I2C 주소만 보고 드라이버를 확정하지 않는다.

---

# 12. `main.py` 실행 순서

초기화 순서:

```text
1. Logger
2. StateStore
3. EventQueue
4. pins.py와 config.py 로드
5. I2C 초기화와 주소 스캔
6. LCD·OLED 초기화
7. RGB LED·부저 초기화
8. 서보 드라이버 초기화
9. 센서 드라이버 초기화
10. 기능 컨트롤러 초기화
11. CommandManager 핸들러 등록
12. SYSTEM_READY 이벤트
13. 메인 루프 시작
```

루프 권장 순서:

```python
while True:
    now_ms = time.ticks_ms()

    door_servo.update(now_ms)
    window_servo.update(now_ms)

    touchpad.update(now_ms)
    door_pir.update(now_ms)
    rain_sensor.update(now_ms)
    ultrasonic.update(now_ms)

    smart_door.update(now_ms)
    rain_window.update(now_ms)
    package_detector.update(now_ms)

    notification_manager.update(now_ms)
    display_manager.update(now_ms)
    oled.update(now_ms)
    buzzer.update(now_ms)
    rgb_led.update(now_ms)

    event_queue_process(now_ms)
    state_store_update(now_ms)

    periodic_gc(now_ms)

    time.sleep_ms(SYSTEM["loop_sleep_ms"])
```

센서별 샘플링 주기는 각 드라이버 내부 또는 `scheduler.py`에서 제한한다. 루프가 빠르게 돈다고 매번 ADC·초음파를 측정하면 안 된다.

---

# 13. 단계별 개발 계획

아래 순서를 바꾸지 않는 것을 권장한다.

---

## 단계 0. 프로젝트 백업과 하드웨어 목록 확정

### 목표

코드를 작성하기 전에 현재 장치와 핀을 확정한다.

### 할 일

```text
[ ] 현재 ESP32 보드 모델 확인
[ ] MicroPython 펌웨어 버전 기록
[ ] OLED 컨트롤러와 해상도 확인
[ ] LCD I2C 주소 확인
[ ] OLED I2C 주소 확인
[ ] RGB LED 공통 애노드/캐소드 확인
[ ] 부저 능동/수동 확인
[ ] 초음파센서 모델 확인
[ ] 빗물센서 젖을 때 ADC가 낮아지는지 확인
[ ] 외부 5V 전원 용량 확인
[ ] 현재 스마트홈 전체 GPIO 표 작성
[ ] 기존 코드와 파일 전체 백업
```

### 완료 기준

- 모든 부품 이름과 연결 핀이 한 장의 표에 정리됨
- 기존 프로젝트 백업이 있음
- 서보 전원이 별도 5V로 준비됨

### Git 체크포인트

```text
checkpoint-00-hardware-plan
```

---

## 단계 1. 최소 프로젝트 뼈대

### 목표

하드웨어 없이도 import 오류가 없는 기본 구조를 만든다.

### 작성 파일

```text
config.py
pins.py
core/logger.py
core/event_queue.py
core/state_store.py
core/command_manager.py
core/scheduler.py
main.py
```

### 구현 순서

1. 폴더와 `__init__.py` 생성
2. `pins.py` 작성
3. `config.py` 작성
4. Logger 작성
5. 크기 제한 EventQueue 작성
6. StateStore 작성
7. CommandManager 작성
8. 간단한 Scheduler 작성
9. `main.py`에서 부팅 로그만 출력

### 테스트

예상 출력:

```text
[00000000][INFO][SYSTEM] boot
[00000005][INFO][SYSTEM] core modules ready
```

### 완료 기준

- ESP32 재부팅 없이 10분 이상 루프 실행
- import 오류 없음
- 이벤트 큐 최대 크기 제한 동작
- `gc.mem_free()`를 주기적으로 확인했을 때 지속적으로 급감하지 않음

### Cursor 프롬프트

```text
ESP32 MicroPython 스마트홈 프로젝트의 1단계 공통 뼈대만 작성해라.

이번 단계에서 작성할 파일:
- config.py
- pins.py
- core/logger.py
- core/event_queue.py
- core/state_store.py
- core/command_manager.py
- core/scheduler.py
- main.py

규칙:
- 하드웨어 드라이버와 기능 로직은 아직 작성하지 마라.
- dataclasses, threading, pathlib, requests를 사용하지 마라.
- time.ticks_ms()와 time.ticks_diff()를 사용해라.
- EventQueue는 최대 크기를 가져야 한다.
- main.py는 공통 모듈을 초기화하고 부팅 로그를 출력한 뒤
  짧은 sleep_ms를 사용하는 빈 메인 루프만 실행해라.
- 각 파일의 전체 코드를 제시해라.
- 지정하지 않은 파일은 수정하지 마라.
```

---

## 단계 2. 핀·I2C·기본 출력장치 테스트

### 목표

LCD, OLED, RGB LED, 부저를 기능 로직 없이 단독 검증한다.

### 작성 파일

```text
tests/test_00_pins.py
tests/test_01_i2c_scan.py
drivers/oled_display.py의 최소 버전
drivers/lcd_display.py의 최소 버전
drivers/rgb_led.py
drivers/buzzer.py
tests/test_02_oled_basic.py
tests/test_03_lcd_basic.py
tests/test_04_rgb_buzzer.py
```

### 진행 순서

1. I2C 스캔만 실행
2. OLED만 연결하고 스캔
3. LCD만 연결하고 스캔
4. 둘 다 연결하고 스캔
5. OLED 문자 출력
6. LCD 두 줄 문자 출력
7. RGB 순서대로 R, G, B 출력
8. 부저 짧은 음 테스트
9. 모든 출력장치를 함께 초기화

### 완료 기준

- LCD와 OLED 주소를 정확히 기록
- 둘을 함께 연결해도 화면이 정상
- OLED 오류가 발생해도 LCD 테스트는 계속됨
- RGB 색 순서가 실제 배선과 일치
- 부저가 과도하게 계속 울리지 않음

### Cursor 프롬프트

```text
ESP32 MicroPython 스마트홈 프로젝트의 2단계 하드웨어 기본 출력 테스트를 작성해라.

작성 파일:
- tests/test_00_pins.py
- tests/test_01_i2c_scan.py
- drivers/oled_display.py
- drivers/lcd_display.py
- drivers/rgb_led.py
- drivers/buzzer.py
- tests/test_02_oled_basic.py
- tests/test_03_lcd_basic.py
- tests/test_04_rgb_buzzer.py

요구사항:
- I2C 주소를 하드코딩하기 전에 scan 결과를 출력해라.
- OLED 드라이버는 최소 기능 clear(), show_text(), get_last_error()만 먼저 구현해라.
- LCD도 최소 문자 출력만 구현해라.
- OLED 또는 LCD 하나의 초기화 실패가 테스트 프로그램 전체를 종료시키지 않게 해라.
- RGB LED의 common_anode 설정을 config에서 읽을 수 있게 해라.
- 부저가 능동형인지 수동형인지 설정으로 구분할 수 있게 해라.
- 긴 sleep을 사용하지 말고 테스트에서만 짧은 sleep_ms를 허용해라.
- 지정된 파일만 작성하거나 수정해라.
```

---

## 단계 3. 범용 서보 드라이버 단독 검증

### 목표

자동문과 창문 기능을 만들기 전에 서보 드라이버 하나를 안정화한다.

### 작성 파일

```text
drivers/servo.py
tests/test_05_servo_door.py
tests/test_06_servo_window.py
```

### 진행 순서

1. 서보 혼을 문·창문에서 분리
2. 현관문 서보만 연결
3. 0°, 45°, 90° 이동
4. 빠른 이동 테스트
5. 느린 이동 테스트
6. 이동 중 pause/resume 테스트
7. 현관문 서보 분리
8. 창문 서보만 연결해 동일 테스트
9. 두 서보를 연결하되 한 번에 하나만 움직임
10. 30회 반복 테스트

### 완료 기준

- 0°와 90° 이동 정상
- `move_to()`가 비차단 방식
- `pause()` 후 각도 유지
- `resume()` 후 중단 위치에서 재개
- 서보 동작 중 ESP32 재부팅 없음
- OLED·LCD 깨짐 없음
- 끝 각도에서 떨리면 설정값 보정 완료

### Cursor 프롬프트

```text
ESP32 MicroPython용 범용 비차단 Servo 드라이버를 작성해라.

작성 파일:
- drivers/servo.py
- tests/test_05_servo_door.py
- tests/test_06_servo_window.py

필수 인터페이스:
- set_angle()
- move_to(angle, step=1, interval_ms=20)
- update(now_ms)
- pause()
- resume()
- is_paused()
- is_moving()
- get_current_angle()
- get_target_angle()
- stop()
- deinit()
- get_last_error()

규칙:
- move_to() 안에서 반복문으로 끝까지 이동하지 마라.
- update(now_ms) 호출 때 필요한 경우 한 단계만 이동해라.
- 각도 범위를 검사해라.
- PWM 오류가 전체 프로그램을 종료시키지 않게 해라.
- 현관문과 창문이 같은 클래스를 사용하게 해라.
- 테스트 파일은 0, 45, 90도와 빠른 이동, 느린 이동,
  pause/resume, 30회 반복을 각각 확인하게 해라.
```

---

## 단계 4. 빗물센서 드라이버

### 목표

창문을 움직이지 않고 빗물센서의 실제 값을 안정적으로 측정한다.

### 작성 파일

```text
drivers/rain_sensor.py
tests/test_07_rain_sensor.py
```

### 진행 순서

1. 센서판 완전 건조 상태 20회 측정
2. 물방울 소량 상태 20회 측정
3. 절반 젖은 상태 20회 측정
4. 전체 젖은 상태 20회 측정
5. `wet_when_lower` 방향 확인
6. 마른 값과 젖은 값 사이에 임계값 설정
7. 최근 정상값 5개 평균 확인
8. 신호선 분리 후 오류 처리 확인
9. 다시 연결 후 복구 확인

### 기록표

| 조건 | 최소 | 평균 | 최대 |
|---|---:|---:|---:|
| 완전 건조 |  |  |  |
| 물방울 소량 |  |  |  |
| 절반 젖음 |  |  |  |
| 전체 젖음 |  |  |  |

### 완료 기준

- ADC 원시값 출력 정상
- 최근 정상 5개 평균 정상
- 젖음 방향 확인
- 실제 임계값 확정
- 오류 시 마지막 정상 평균 유지
- 센서 복구 가능

### Cursor 프롬프트

```text
ESP32 MicroPython 빗물센서 드라이버와 단독 테스트를 작성해라.

작성 파일:
- drivers/rain_sensor.py
- tests/test_07_rain_sensor.py

필수 인터페이스:
- read_raw()
- update(now_ms)
- get_average()
- is_wet()
- get_state()
- get_last_error()
- get_consecutive_error_count()

요구사항:
- GPIO는 pins.py에서 읽어라.
- 최근 정상값 5개만 고정 크기로 저장해라.
- wet_when_lower와 wet_threshold를 config에서 읽어라.
- ADC 오류 시 이전 정상 평균을 즉시 삭제하지 마라.
- 반복 출력 테스트에는 raw, average, wet, error를 표시해라.
- 창문 서보와 자동화 로직은 아직 연결하지 마라.
```

---

## 단계 5. 빗물 자동창문 상태 머신

### 목표

검증된 빗물센서와 창문 서보를 연결한다.

### 작성 파일

```text
features/rain_window.py
tests/test_08_rain_window.py
```

### 테스트 순서

1. 센서 마른 상태에서 `DRY`
2. 물방울을 2초 전에 제거하면 `RAIN_CHECKING → DRY`
3. 2초 이상 젖게 하면 `RAIN_CONFIRMED`
4. 창문이 0°로 닫힘
5. `CLOSED_BY_RAIN`
6. 센서를 말리고 10초 유지
7. `RAIN_CLEARED`
8. 창문이 자동으로 90°로 열리지 않음
9. `WINDOW_OPEN` 명령으로 수동 열기
10. 센서 오류 시 자동화만 오류 처리

### 완료 기준

- 비 확정 전에는 창문이 움직이지 않음
- 비 확정 시 한 번만 닫기 명령
- 닫힘 0°, 열림 90°
- 비 해제 후 자동 열림 없음
- 다른 기능 루프가 계속 실행

### Cursor 프롬프트

```text
ESP32 MicroPython 빗물 감지 자동창문 상태 머신을 작성해라.

작성 파일:
- features/rain_window.py
- tests/test_08_rain_window.py

연동:
- drivers/rain_sensor.py
- drivers/servo.py
- core/state_store.py
- core/event_queue.py
- config.py

상태:
DISABLED, DRY, RAIN_CHECKING, RAIN_CONFIRMED, CLOSING,
CLOSED_BY_RAIN, RAIN_CLEARED, MANUAL, ERROR

핵심:
- 최근 센서 평균의 젖음 상태가 2초 유지되어야 비로 확정해라.
- 2초 전에 마르면 확인을 취소해라.
- 비 확정 시 창문을 0도로 닫아라.
- 비가 그쳐도 자동으로 90도로 열지 마라.
- open_manual(), close_manual(), enable(), disable(), get_state()를 구현해라.
- 상태가 바뀔 때만 이벤트를 발생시켜라.
- 긴 sleep을 사용하지 마라.
```

### Git 체크포인트

```text
checkpoint-05-rain-window-working
```

---

## 단계 6. 초음파센서 드라이버

### 목표

택배 로직 없이 거리 측정만 안정화한다.

### 작성 파일

```text
drivers/ultrasonic.py
tests/test_09_ultrasonic.py
```

### 진행 순서

1. Echo 분압 회로 확인
2. 빈 공간 거리 30회 측정
3. 상자를 놓고 30회 측정
4. 손을 잠깐 지나가게 함
5. Echo 선 분리 타임아웃 테스트
6. 잘못된 거리값 필터 확인
7. 최근 정상값 5개 중앙값 확인

### 완료 기준

- cm 단위 측정
- 2cm 미만, 300cm 초과 무효
- Echo 타임아웃 처리
- 중앙값 필터 정상
- 오류 후 자동 복구

### Cursor 프롬프트

```text
ESP32 MicroPython 초음파 거리센서 드라이버와 단독 테스트를 작성해라.

작성 파일:
- drivers/ultrasonic.py
- tests/test_09_ultrasonic.py

필수 인터페이스:
- measure_cm()
- update(now_ms)
- get_median_distance()
- get_last_distance()
- is_valid()
- get_last_error()
- get_consecutive_error_count()

요구사항:
- machine.time_pulse_us()를 우선 사용해라.
- Echo 타임아웃을 반드시 처리해라.
- 2cm 미만, 300cm 초과, 0, 음수를 무효 처리해라.
- 최근 정상 거리 5개만 저장하고 중앙값을 반환해라.
- 측정 실패 시 이전 정상 중앙값을 즉시 삭제하지 마라.
- 택배 판단 로직은 아직 작성하지 마라.
```

---

## 단계 7. 택배 감지 상태 머신

### 목표

거리센서에 도착·수거 판단을 추가한다.

### 작성 파일

```text
features/package_detector.py
tests/test_10_package_detector.py
```

### 테스트 순서

1. 택배 공간을 비움
2. `PACKAGE_CALIBRATE`
3. 기준 거리 확인
4. 손을 1초 넣었다 빼기
5. 도착 확정되지 않는지 확인
6. 상자를 놓고 5초 유지
7. `ARRIVED`
8. 상자를 3초 제거 후 다시 놓기
9. 수거 확정되지 않는지 확인
10. 상자를 5초 이상 제거
11. `PICKED_UP`
12. `EMPTY`로 복귀
13. Echo 오류와 복구

### 완료 기준

- 기준 거리 없으면 판단하지 않음
- 수동 보정 성공·실패 반환
- 도착·수거 히스테리시스 정상
- 순간 물체 오감지 방지
- 다음 택배를 다시 감지 가능

### Cursor 프롬프트

```text
ESP32 MicroPython 택배 도착·수거 상태 머신을 작성해라.

작성 파일:
- features/package_detector.py
- tests/test_10_package_detector.py

상태:
DISABLED, UNCALIBRATED, EMPTY, ARRIVAL_CHECKING,
ARRIVED, PICKUP_CHECKING, PICKED_UP, SENSOR_ERROR

핵심:
- calibrate()는 현재 정상 중앙값을 기준 거리로 저장해라.
- 기준 거리보다 10cm 이상 짧은 상태가 5초 유지되면 ARRIVED.
- ARRIVED 상태에서 기준 거리와 5cm 이내로 돌아온 상태가
  5초 유지되면 PICKED_UP.
- 확인 시간 전에 조건이 깨지면 이전 상태로 돌아가라.
- 긴 sleep을 사용하지 마라.
- 상태가 바뀔 때만 이벤트를 발생시켜라.
- 센서 오류 후 복구 가능하게 해라.
```

### Git 체크포인트

```text
checkpoint-07-package-working
```

---

## 단계 8. 터치패널 드라이버

### 목표

비밀번호 로직 없이 숫자 입력만 정확히 받는다.

### 작성 파일

```text
drivers/touchpad.py
tests/test_11_touchpad.py
```

### 진행 순서

1. 각 패드 1~4 단독 입력
2. 길게 누르기
3. 손을 떼고 다시 누르기
4. 빠르게 연속 누르기
5. 두 개 동시 누르기
6. 노이즈 상태 확인

### 완료 기준

- 1회 터치에 1회 입력
- 누르고 있는 동안 반복 입력 없음
- 떼었다 다시 누르면 새 입력
- 동시 입력 무시
- 디바운스 180ms 적용

### Cursor 프롬프트

```text
ESP32 MicroPython 4채널 디지털 터치패널 드라이버를 작성해라.

작성 파일:
- drivers/touchpad.py
- tests/test_11_touchpad.py

필수:
- 4개 GPIO를 숫자 1,2,3,4로 변환
- update(now_ms)
- get_pressed_key()
- clear()
- 길게 누르는 동안 추가 입력 방지
- 손을 뗀 뒤 다시 입력 허용
- 동시 입력 무시
- debounce_ms 설정 지원
- active_high 설정 지원
- 오류가 전체 루프를 종료시키지 않게 처리
```

---

## 단계 9. PIR 센서 드라이버

### 목표

자동문과 연결하기 전에 PIR 상태를 확인한다.

### 작성 파일

```text
drivers/pir_sensor.py
tests/test_12_pir.py
```

### 상태

```text
WARMING_UP
NO_MOTION
MOTION
ERROR
```

### 테스트 순서

1. 부팅 직후 30초 안정화
2. 안정화 중 상태 확인
3. 문 근처에서 움직임
4. 움직임이 없을 때 복귀
5. 센서선 분리 시 오류 정책 확인

### 완료 기준

- 안정화 전 `is_ready()`가 False
- 안정화 후 움직임 감지
- 값이 바뀔 때만 로그
- 자동문 로직 없이 단독 동작

### Cursor 프롬프트

```text
ESP32 MicroPython PIR 센서 드라이버와 단독 테스트를 작성해라.

작성 파일:
- drivers/pir_sensor.py
- tests/test_12_pir.py

상태:
WARMING_UP, NO_MOTION, MOTION, ERROR

필수 인터페이스:
- update(now_ms)
- is_ready()
- motion_detected()
- get_state()
- get_last_error()

요구사항:
- pir_warmup_ms 설정을 지원해라.
- 안정화 전에는 motion_detected()를 안전하게 False로 처리해라.
- 상태가 바뀔 때만 로그를 출력해라.
- 자동문 로직은 아직 연결하지 마라.
```

---

## 단계 10. 스마트 자동문 상태 머신

### 목표

터치패널, PIR, 현관문 서보를 통합한다.

### 작성 파일

```text
features/smart_door.py
tests/test_13_smart_door.py
```

### 테스트 순서

1. `1-3-2-4` 성공
2. 빠른 열림
3. 4초 열린 상태
4. 느린 닫힘
5. 닫힘 중 움직임
6. 즉시 정지
7. 움직임 계속 시 정지 유지
8. 움직임 해제
9. 1.5초 후 중단 위치에서 닫힘 재개
10. 닫힘 중 다시 움직임
11. 다시 정지 및 타이머 초기화
12. 완전히 닫힘
13. 틀린 비밀번호
14. 3회 실패 후 10초 잠금
15. 입력 중 8초 시간 초과
16. PIR 준비 전 자동 닫힘 안전 정책
17. 수동 열기·닫기

### 완료 기준

- 비밀번호 성공 시 실패 횟수 초기화
- 시간 초과는 실패 횟수 증가 없음
- 빠른 열림·느린 닫힘 구분
- 움직임 정지·재개 반복 가능
- 잠금 중 터치 입력 무시
- 문이 닫히면 `LOCKED`

### Cursor 프롬프트

```text
ESP32 MicroPython 스마트 자동문 상태 머신을 작성해라.

작성 파일:
- features/smart_door.py
- tests/test_13_smart_door.py

연동:
- drivers/touchpad.py
- drivers/pir_sensor.py
- drivers/servo.py
- core/state_store.py
- core/event_queue.py
- config.py

상태:
DISABLED, LOCKED, INPUT, CHECKING, OPENING_FAST, OPEN,
CLOSING_SLOW, PAUSED_BY_MOTION, LOCKOUT, ERROR

핵심:
- 기본 비밀번호 [1,3,2,4]
- 입력 중 8초 초과 시 초기화, 실패 횟수 증가 없음
- 성공 시 step 5, interval 10ms로 빠른 열림
- 4초 유지 후 step 1, interval 30ms로 느린 닫힘
- 닫힘 중 PIR 움직임 감지 시 servo.pause()
- 움직임이 사라진 뒤 1.5초 추가 움직임이 없으면 resume()
- 다시 움직이면 안전 대기시간 초기화
- 3회 실패 시 10초 LOCKOUT
- 비밀번호 원문을 state_store와 로그에 저장하지 마라
- PIR 준비 안 됨 또는 오류 시 자동 닫힘을 안전하게 보류해라
- 긴 sleep을 사용하지 마라
```

### Git 체크포인트

```text
checkpoint-10-smart-door-working
```

---

## 단계 11. OLED 프레임과 애니메이션

### 목표

원본 캐릭터 시트를 OLED 프레임으로 변환하고 단독 표시한다.

### 작성 파일

```text
tools/convert_oled_sheet.py
assets/oled_frames.py
drivers/oled_display.py 확장
tests/test_14_oled_events.py의 프레임 순회 부분
```

### 진행 순서

1. 4×2 셀을 각각 변환
2. 셀 이름 `R1C1`부터 `R2C4`로 임시 저장
3. 모든 셀을 OLED에서 순서대로 표시
4. 화면 반전 여부 확인
5. 잘림 확인
6. 표정별 이름 지정
7. 부족한 상태는 기존 캐릭터에 아이콘을 추가하거나 도형으로 제작
8. `WELCOME_1~4` 애니메이션 확인
9. `show_frame_if_changed()` 확인
10. OLED 분리 후 오류 격리 확인

### 프레임 데이터 형식

```python
FRAMES = {
    "IDLE": bytearray(...),
    "WARNING": bytearray(...),
    "LOCKOUT": bytearray(...),
    "DOOR_WAIT": bytearray(...),
    "CLOSING": bytearray(...),
    "RAIN": bytearray(...),
    "PACKAGE": bytearray(...),
    "PACKAGE_PICKED": bytearray(...),
    "ERROR": bytearray(...),
}
```

애니메이션:

```python
ANIMATIONS = {
    "WELCOME": [
        "WELCOME_1",
        "WELCOME_2",
        "WELCOME_3",
        "WELCOME_4",
    ],
}
```

### 완료 기준

- 모든 프레임이 128×64 안에 표시
- 이미지가 좌우·상하 반전되지 않음
- 애니메이션 중 센서 루프가 멈추지 않음
- 같은 프레임 반복 렌더링 방지
- OLED 분리 시 다른 기능 지속

### Cursor 프롬프트

```text
ESP32 MicroPython OLED 픽셀 캐릭터 프레임 시스템을 작성해라.

작성 또는 수정:
- tools/convert_oled_sheet.py
- assets/oled_frames.py
- drivers/oled_display.py
- tests/test_14_oled_events.py

원본은 4열 2행 캐릭터 시트다.
PC 도구는 각 셀 분리, 검은 여백 제거, 비율 유지,
128x64 맞춤, 1비트 변환, MicroPython bytearray 출력 기능을 가져야 한다.

ESP32 드라이버 필수:
- clear()
- show_frame()
- show_frame_if_changed()
- start_animation()
- stop_animation()
- update(now_ms)
- show_text()
- set_contrast()
- power_on()
- power_off()
- get_last_error()

규칙:
- 애니메이션에서 긴 sleep을 사용하지 마라.
- WELCOME_1~4를 250ms 간격으로 표시해라.
- OLED 오류가 전체 프로그램을 종료시키지 않게 해라.
- SSD1306/SH1106 드라이버 선택은 설정으로 분리해라.
```

---

## 단계 12. 알림·표시 관리자

### 목표

기능 이벤트를 OLED, LCD, RGB, 부저에 우선순위대로 연결한다.

### 작성 파일

```text
features/notification_manager.py
features/display_manager.py
tests/test_14_oled_events.py 완성
```

### 필수 알림

| 이벤트 | OLED | LCD | 우선순위 |
|---|---|---|---:|
| PASSWORD_ACCEPTED | WELCOME | ACCESS GRANTED / WELCOME HOME | 40 |
| PASSWORD_REJECTED | WARNING | ACCESS DENIED / TRY AGAIN | 60 |
| DOOR_LOCKOUT | LOCKOUT | DOOR LOCKOUT / WAIT 10 SEC | 90 |
| DOOR_PAUSED_BY_MOTION | DOOR_WAIT | MOTION DETECTED / DOOR PAUSED | 80 |
| DOOR_CLOSING_RESUMED | CLOSING | DOOR CLOSING / PLEASE WAIT | 80 |
| RAIN_DETECTED | RAIN | RAIN DETECTED / WINDOW CLOSED | 70 |
| PACKAGE_ARRIVED | PACKAGE | PACKAGE ARRIVED / CHECK THE DOOR | 50 |
| PACKAGE_PICKED_UP | PACKAGE_PICKED | PACKAGE PICKED | 30 |
| DEVICE_ERROR | ERROR | 오류명 | 100 |

### 완료 기준

- 높은 우선순위가 낮은 알림을 덮어씀
- 알림 종료 후 대기 큐 확인
- 일반 PIR 움직임은 WELCOME과 연결되지 않음
- `RAIN_CLEARED`는 OLED 전용 화면을 만들지 않음
- OLED 오류가 LCD 알림을 막지 않음

### Cursor 프롬프트

```text
ESP32 MicroPython 이벤트 기반 알림 관리자와 표시 관리자를 작성해라.

작성 파일:
- features/notification_manager.py
- features/display_manager.py
- tests/test_14_oled_events.py

우선순위:
ERROR 100
DOOR_LOCKOUT 90
DOOR_PAUSED_BY_MOTION 80
RAIN 70
PASSWORD_REJECTED 60
PACKAGE_ARRIVED 50
PASSWORD_ACCEPTED 40
PACKAGE_PICKED_UP 30
GENERAL_SUCCESS 20
IDLE 10

중요 규칙:
- MOTION_DETECTED를 WELCOME에 연결하지 마라.
- PASSWORD_ACCEPTED에서만 WELCOME 애니메이션을 실행해라.
- RAIN_CLEARED 전용 OLED 화면을 만들지 마라.
- HOME, AWAY 화면을 만들지 마라.
- 높은 알림이 낮은 알림을 선점할 수 있게 해라.
- OLED 오류가 나도 LCD, RGB, 부저는 계속 작동하게 해라.
- 긴 sleep을 사용하지 마라.
```

---

## 단계 13. CommandManager와 전체 통합

### 목표

모든 기능을 `main.py`에 연결하고 시리얼 또는 테스트 코드로 명령을 실행한다.

### 수정 파일

```text
main.py
core/command_manager.py
tests/test_15_integration.py
```

### 등록 명령

```text
GET_STATUS
DOOR_OPEN
DOOR_CLOSE
DOOR_LOCK
WINDOW_OPEN
WINDOW_CLOSE
RAIN_AUTO_ON
RAIN_AUTO_OFF
PACKAGE_CALIBRATE
PACKAGE_RESET
OLED_FRAME
SYSTEM_SELF_TEST
```

### 초기 전체 테스트 순서

1. 출력장치만 켜고 부팅
2. 센서 연결 후 부팅
3. 서보 신호선 연결 후 부팅
4. 서보 외부 5V 연결
5. `PACKAGE_CALIBRATE`
6. 자동문 비밀번호 성공
7. 자동문 움직임 정지
8. 비 감지 창문 닫힘
9. 택배 도착
10. 두 이벤트가 겹칠 때 우선순위 확인
11. 한 장치씩 신호선 분리해 오류 격리 확인

### 완료 기준

- 모든 모듈 import 성공
- 기능 간 GPIO 충돌 없음
- 서보 이동 중 센서 업데이트 계속
- 알림 우선순위 정상
- 명령 반환 형식 통일
- `GET_STATUS`에 현재 상태가 포함됨
- 네트워크 코드 없음

### Cursor 프롬프트

```text
지금까지 작성한 ESP32 MicroPython 스마트홈 모듈을 main.py에 통합해라.

수정 파일:
- main.py
- core/command_manager.py
- tests/test_15_integration.py

규칙:
- 기존 각 클래스의 공개 인터페이스를 변경하지 마라.
- 초기화 실패를 기능 단위로 격리해라.
- 서보 update는 매 메인 루프에서 실행해라.
- 센서 측정 주기는 config 값을 지켜라.
- 이벤트를 notification_manager로 전달해라.
- GET_STATUS, DOOR_OPEN, DOOR_CLOSE, WINDOW_OPEN,
  WINDOW_CLOSE, RAIN_AUTO_ON, RAIN_AUTO_OFF,
  PACKAGE_CALIBRATE, PACKAGE_RESET을 등록해라.
- Wi-Fi, 웹서버, MQTT, OpenAI API 코드를 추가하지 마라.
- 통합 테스트에서 각 기능을 순차적으로 검증하게 해라.
```

### Git 체크포인트

```text
checkpoint-13-full-local-firmware
```

---

## 단계 14. 오류 복구 시험

### 목표

고장 하나가 전체 시스템을 멈추지 않는지 확인한다.

### 시험 항목

| 고장 상황 | 기대 동작 |
|---|---|
| OLED 분리 | OLED 오류 기록, LCD와 자동화 계속 |
| LCD 분리 | LCD 오류 기록, OLED와 자동화 계속 |
| 빗물센서 분리 | 자동창문 오류, 자동문·택배 계속 |
| 초음파 Echo 분리 | 택배 SENSOR_ERROR, 다른 기능 계속 |
| PIR 분리 | 자동문 자동 닫힘 보류, 나머지 계속 |
| 현관문 서보 오류 | 자동문 ERROR, 창문·택배 계속 |
| 창문 서보 오류 | 창문 ERROR, 자동문·택배 계속 |
| 이벤트 큐 가득 참 | 로그 기록, 메모리 폭주 없음 |
| 잘못된 명령 | 실패 응답, 메인 루프 계속 |

### 완료 기준

- 어떤 단일 고장에서도 ESP32 메인 루프가 종료되지 않음
- 오류 이벤트가 한 번만 발생
- 정상 연결 복구 시 복구 이벤트 발생
- 이전 정상 센서값을 즉시 삭제하지 않음
- 안전 관련 오류에서 위험한 자동 동작을 하지 않음

---

## 단계 15. 장시간 안정성 시험

### 목표

최종 로컬 펌웨어를 최소 1시간, 가능하면 4시간 이상 실행한다.

### 시험 시나리오

```text
0~10분: 대기
10분: 자동문 성공
15분: 자동문 실패 3회와 잠금
20분: 자동문 움직임 정지
30분: 비 감지와 창문 닫힘
40분: 택배 도착
50분: 택배 수거
60분: OLED 분리·재연결
이후 반복
```

### 기록 항목

```text
재부팅 횟수
최소 free memory
이벤트 큐 최대 크기
센서 오류 횟수
복구 성공 횟수
서보 떨림
I2C 화면 깨짐
오감지 횟수
```

### 최종 완료 기준

- 1시간 이상 재부팅 없음
- 메모리가 계속 감소하지 않음
- 같은 상태의 이벤트가 무한 반복되지 않음
- 자동문과 창문 서보가 30회 이상 반복 동작
- 센서 오류 후 복구
- 네트워크 없이 모든 로컬 기능 독립 작동

### Git 체크포인트

```text
release-local-firmware-v1
```

---

# 14. 통합 테스트 매트릭스

| 번호 | 테스트 | 입력 | 기대 결과 |
|---:|---|---|---|
| 1 | 부팅 | 전원 켜기 | BOOT → IDLE |
| 2 | 정상 비밀번호 | 1-3-2-4 | WELCOME, 문 빠르게 열림 |
| 3 | 잘못된 비밀번호 | 잘못된 4자리 | WARNING, 실패 횟수 +1 |
| 4 | 잠금 | 3회 실패 | LOCKOUT 10초 |
| 5 | 입력 시간 초과 | 첫 입력 후 8초 | 입력 초기화, 실패 증가 없음 |
| 6 | 느린 닫힘 | 문 열린 후 4초 | CLOSING_SLOW |
| 7 | 움직임 정지 | 닫힘 중 PIR | 즉시 pause, DOOR_WAIT |
| 8 | 움직임 재개 | PIR 해제 1.5초 | 중단 각도부터 닫힘 |
| 9 | 순간 물방울 | 2초 미만 젖음 | 창문 움직이지 않음 |
| 10 | 비 확정 | 2초 이상 젖음 | 창문 0°, RAIN |
| 11 | 비 해제 | 10초 건조 | 닫힘 유지, 자동 열림 없음 |
| 12 | 수동 창문 열기 | WINDOW_OPEN | 창문 90° |
| 13 | 택배 미보정 | 상자 놓기 | 도착 판단 안 함 |
| 14 | 기준 보정 | 빈 공간 calibrate | baseline 저장 |
| 15 | 순간 물체 | 손 1초 | ARRIVED 안 됨 |
| 16 | 택배 도착 | 상자 5초 | PACKAGE |
| 17 | 순간 수거 | 3초 제거 후 복귀 | ARRIVED 유지 |
| 18 | 택배 수거 | 5초 제거 | PACKAGE_PICKED |
| 19 | 우선순위 | PACKAGE 중 ERROR | ERROR가 표시 |
| 20 | OLED 장애 | OLED 분리 | 다른 기능 계속 |

---

# 15. Cursor 사용 규칙

## 15.1 매 단계 공통 프롬프트 머리말

```text
이 프로젝트는 ESP32 MicroPython 기반 통합 스마트홈이다.

공통 규칙:
- CPython 전용 기능을 사용하지 마라.
- dataclasses, threading, pathlib, requests를 사용하지 마라.
- 긴 time.sleep()을 사용하지 마라.
- time.ticks_ms()와 time.ticks_diff()를 사용해라.
- 하드웨어 오류 하나가 전체 프로그램을 종료시키면 안 된다.
- GPIO는 pins.py에서 읽어라.
- 설정은 config.py에서 읽어라.
- 상태가 실제로 바뀔 때만 로그와 이벤트를 발생시켜라.
- 기존 공개 메서드 이름과 인자를 임의로 변경하지 마라.
- 이번 요청에서 지정한 파일만 작성하거나 수정해라.
- 각 파일의 전체 코드를 보여 준 뒤 테스트 순서를 설명해라.
```

---

## 15.2 Cursor가 한 번에 너무 많이 수정하지 못하게 하는 문장

```text
전체 프로젝트를 다시 작성하지 마라.
현재 단계와 직접 관련 없는 파일은 건드리지 마라.
리팩터링이 필요하다고 판단해도 먼저 이유와 변경 대상만 설명하고,
승인 없이 인터페이스를 변경하지 마라.
```

---

## 15.3 코드 생성 후 Cursor에 시킬 검토

```text
방금 작성한 코드만 검토해라.

검토 항목:
1. MicroPython에서 import 가능한가
2. 긴 sleep 또는 blocking while이 있는가
3. time.ticks_diff를 올바르게 사용하는가
4. 리스트나 이벤트 큐가 무제한 증가하는가
5. 동일 이벤트가 매 루프 반복되는가
6. 예외 하나가 main loop를 종료시킬 수 있는가
7. 핀 번호를 파일 안에 하드코딩했는가
8. 비밀번호 원문을 로그에 남기는가
9. 서보가 목표각도에서 계속 PWM 값을 반복 변경하는가
10. 테스트 파일에서 실제 기대 출력이 명확한가

문제가 있으면 파일별로 문제와 최소 수정안을 먼저 설명하고,
그다음 수정된 전체 파일을 제시해라.
```

---

# 16. 디버깅 순서

오류가 발생했을 때 무조건 전체 코드를 수정하지 않는다.

## 16.1 ESP32가 부팅되지 않음

```text
1. 서보 외부전원 분리
2. 모든 센서 신호선 분리
3. USB만 연결
4. 최소 main.py 실행
5. GPIO4·5 연결 장치 점검
6. 한 장치씩 다시 연결
```

## 16.2 서보가 떨리거나 ESP32가 재부팅됨

```text
1. 외부 5V 사용 여부
2. GND 공통 연결
3. 전원 용량
4. 서보 기구부 걸림
5. 끝 각도 과도 여부
6. 두 서보 동시 이동 여부
7. OLED·LCD 전원 흔들림
```

## 16.3 OLED와 LCD가 동시에 안 됨

```text
1. I2C scan
2. 주소 충돌
3. SDA/SCL 반대 연결
4. 전원 전압
5. 드라이버 종류
6. I2C 속도를 100kHz로 낮춰 시험
7. 케이블 길이 축소
```

## 16.4 빗물 오감지

```text
1. 마른 값 재측정
2. 젖은 값 재측정
3. wet_when_lower 확인
4. threshold 조정
5. sample_count 확인
6. rain_confirm_ms 증가
7. 센서판 물 고임 제거
```

## 16.5 택배 오감지

```text
1. 센서가 바닥을 수직으로 보는지 확인
2. 기준 거리 재보정
3. 주변 벽 반사 확인
4. arrival_difference_cm 증가
5. arrival_confirm_ms 증가
6. 센서 흔들림 고정
7. 중앙값 원시 샘플 확인
```

## 16.6 자동문이 사람을 감지하지 못함

PIR은 움직임 변화만 감지하므로 사람이 가만히 있으면 감지하지 못할 수 있다.

초기 모형에서는 보조 안전 기능으로만 사용한다. 실제 안전성이 더 필요하면 나중에 IR 장애물센서, 적외선 빔, ToF, 초음파센서 등을 추가한다.

---

# 17. 웹앱 2차 개발을 위한 경계

1차 펌웨어에서 외부에 제공해야 할 논리 인터페이스는 다음과 같다.

## 상태 조회

```python
state_store.snapshot()
```

예상 데이터:

```python
{
    "devices": {
        "door": "LOCKED",
        "door_angle": 0,
        "window": "CLOSED_BY_RAIN",
        "window_angle": 0,
        "package": "ARRIVED",
    },
    "sensors": {
        "rain_average": 1350,
        "rain_detected": True,
        "package_distance_cm": 18.5,
        "package_baseline_cm": 30.0,
        "door_motion": False,
    },
    "alerts": {
        "rain": True,
        "package": True,
        "door_lockout": False,
    },
}
```

## 명령 실행

```python
command_manager.execute("DOOR_OPEN")
command_manager.execute("WINDOW_CLOSE")
command_manager.execute("PACKAGE_CALIBRATE")
```

2차 웹앱에서는 위 인터페이스를 HTTP 또는 WebSocket에 연결한다. 기능 클래스가 직접 웹 요청을 처리하게 만들지 않는다.

---

# 18. 최종 인수 기준

## 하드웨어

```text
[ ] 서보 2개가 외부 5V 사용
[ ] GND 공통
[ ] Echo 전압 분압
[ ] 빗물 AO 전압 안전
[ ] I2C 주소 충돌 없음
[ ] GPIO 중복 없음
```

## 자동문

```text
[ ] 1-3-2-4 성공
[ ] 빠른 열림
[ ] 4초 유지
[ ] 느린 닫힘
[ ] 닫힘 중 움직임 정지
[ ] 1.5초 후 재개
[ ] 반복 움직임에서 다시 정지
[ ] 3회 실패 10초 잠금
[ ] 입력 시간 초과는 실패 처리 안 함
```

## 빗물 자동창문

```text
[ ] 최근 정상값 5개 평균
[ ] 실제 임계값 보정
[ ] 2초 비 확인
[ ] 창문 0° 닫힘
[ ] 비 해제 후 자동 열림 없음
[ ] 수동 열기 90°
```

## 택배 감지

```text
[ ] 기준 거리 수동 보정
[ ] 최근 정상 5개 중앙값
[ ] 순간 물체 오감지 방지
[ ] 5초 도착 확정
[ ] 5초 수거 확정
[ ] 센서 오류와 복구
```

## OLED

```text
[ ] BOOT와 IDLE
[ ] 비밀번호 성공에서만 WELCOME
[ ] WARNING과 LOCKOUT
[ ] DOOR_WAIT과 CLOSING
[ ] RAIN
[ ] PACKAGE와 PACKAGE_PICKED
[ ] ERROR
[ ] 긴 sleep 없는 애니메이션
[ ] OLED 오류 시 다른 기능 계속
```

## 통합 안정성

```text
[ ] 한 기능 오류가 전체 루프를 종료시키지 않음
[ ] 상태 변경 시에만 이벤트 발생
[ ] 이벤트 큐 크기 제한
[ ] 1시간 이상 재부팅 없음
[ ] 메모리 지속 감소 없음
[ ] UI 없이 로컬 자동화 독립 작동
[ ] Wi-Fi와 웹 코드가 1차 펌웨어에 없음
```

---

# 19. 최종 개발 순서 요약

```text
0. 하드웨어와 핀 확정
1. 공통 프로젝트 뼈대
2. I2C·LCD·OLED·RGB·부저
3. 범용 서보 드라이버
4. 빗물센서
5. 빗물 자동창문
6. 초음파센서
7. 택배 감지
8. 터치패널
9. PIR 센서
10. 스마트 자동문
11. OLED 캐릭터 프레임
12. 알림 우선순위와 표시
13. CommandManager와 main.py 통합
14. 고장 격리 시험
15. 장시간 안정성 시험
16. 로컬 펌웨어 v1 확정
17. 이후 웹앱 별도 개발
```

---

# 20. 최종 핵심 규칙

```text
기능을 한꺼번에 만들지 않는다.
드라이버를 단독 시험한 뒤 상태 머신을 연결한다.
각 단계가 실제 ESP32에서 통과한 뒤 다음 단계로 이동한다.

현관문 비밀번호는 1-3-2-4다.
문은 빠르게 열리고 천천히 닫힌다.
닫힘 중 움직임이 감지되면 정지한다.
움직임 해제 후 1.5초 안전시간 뒤 중단 위치에서 재개한다.

창문 닫힘은 0°, 열림은 90°다.
빗물 최근 정상값 5개의 평균을 사용한다.
젖은 상태가 2초 유지될 때만 비로 확정한다.
비가 그쳐도 창문은 자동으로 열리지 않는다.

택배는 최근 정상 거리 5개의 중앙값을 사용한다.
도착과 수거는 각각 5초 확인한다.
기준 거리 보정 없이 도착을 판단하지 않는다.

일반 PIR 움직임만으로 환영 OLED를 표시하지 않는다.
올바른 비밀번호 성공 시에만 WELCOME을 표시한다.
OLED 오류가 자동문·창문·택배 기능을 멈추면 안 된다.

긴 sleep을 사용하지 않는다.
time.ticks_ms()와 time.ticks_diff()를 사용한다.
센서 또는 장치 하나의 오류가 전체 메인 루프를 종료시키면 안 된다.
웹앱은 로컬 펌웨어가 안정화된 뒤 별도 단계에서 연결한다.
```
