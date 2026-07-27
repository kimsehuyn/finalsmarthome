# ESP32 OLED 픽셀 AI 비서 최종 기술명세서

> **프로젝트:** ESP32 기반 통합 스마트홈  
> **기능명:** OLED 픽셀 캐릭터 기반 AI 비서  
> **개발 언어:** MicroPython  
> **개발 도구:** Cursor AI  
> **대상 보드:** ESP32  
> **디스플레이:** I2C OLED  
> **작성일:** 2026년 7월 25일

---

## 1. 기능 개요

OLED 픽셀 AI 비서는 스마트홈의 상태를 픽셀 캐릭터의 표정, 아이콘, 짧은 애니메이션으로 보여 주는 시각 인터페이스다.

OLED 자체에서 인공지능 모델을 실행하는 것은 아니다. ESP32가 자동문, 빗물센서, 택배 감지센서와 장치 상태를 판단한 뒤 상황에 맞는 픽셀 캐릭터를 OLED에 표시한다.

현재 구현의 핵심 기능은 다음과 같다.

1. 자동문 비밀번호 입력 성공 시 환영 애니메이션 표시
2. 비밀번호 실패 및 입력 잠금 상태 표시
3. 자동문 닫힘 중 움직임 감지 상태 표시
4. 빗물 감지 및 창문 자동 닫힘 표시
5. 택배 도착 및 수거 상태 표시
6. 센서와 장치 오류 표시
7. 기본 대기 캐릭터 표시
8. 향후 AI 대화 상태 확장 준비

---

## 2. 최종 기능 변경사항

### 적용 기능

- 자동문 비밀번호 입력 성공 시 환영 캐릭터 표시
- 비밀번호 성공 시 웃거나 손을 흔드는 픽셀 애니메이션 표시
- 비밀번호 실패 시 경고 캐릭터 표시
- 비밀번호 3회 실패 시 잠금 캐릭터 표시
- 자동문 닫힘 중 움직임 감지 시 `DOOR_WAIT` 표시
- 움직임이 사라지고 다시 닫히면 `CLOSING` 표시
- 비 감지 확정 시 `RAIN` 표시
- 택배 도착 시 `PACKAGE` 표시
- 택배 수거 시 `PACKAGE_PICKED` 표시
- 센서 또는 장치 오류 시 `ERROR` 표시

### 제거 기능

- 일반 PIR 움직임만으로 환영 캐릭터를 표시하는 기능
- 비가 그친 상태를 별도의 OLED 화면으로 표시하는 기능
- `HOME` 모드 전용 화면
- `AWAY` 모드 전용 화면
- 일반 외출 보안 화면

PIR 센서는 OLED 환영 기능에 사용하지 않는다. PIR 센서는 자동문이 닫히는 동안 문 근처의 움직임을 감지하여 문을 일시정지하는 데 사용한다.

---

## 3. OLED와 LCD 역할

| 장치 | 역할 |
|---|---|
| OLED | 표정, 픽셀 캐릭터, 아이콘, 짧은 애니메이션 |
| LCD | 사용자가 읽어야 하는 구체적인 문자 안내 |

예시:

```text
OLED: 손을 흔드는 환영 캐릭터
LCD : ACCESS GRANTED
      WELCOME HOME
```

```text
OLED: 우산을 쓴 캐릭터
LCD : RAIN DETECTED
      WINDOW CLOSED
```

```text
OLED: 정지 손동작 캐릭터
LCD : MOTION DETECTED
      DOOR PAUSED
```

---

## 4. 하드웨어 연결

일반적인 4핀 I2C OLED를 기준으로 한다.

```text
OLED VCC → 3.3V 또는 모듈 지원 전압
OLED GND → ESP32 GND
OLED SDA → GPIO21
OLED SCL → GPIO22
```

LCD와 OLED는 I2C 주소가 다르면 같은 SDA와 SCL 선을 공유할 수 있다.

```text
ESP32 GPIO21 ─┬─ LCD SDA
              └─ OLED SDA

ESP32 GPIO22 ─┬─ LCD SCL
              └─ OLED SCL
```

대표적인 I2C 주소:

```text
OLED: 0x3C 또는 0x3D
LCD : 0x27 또는 0x3F
```

실제 주소는 I2C 스캔 코드로 확인한다.

---

## 5. OLED 프레임 목록

| 프레임 | 표시 상황 |
|---|---|
| `BOOT` | ESP32 부팅 중 |
| `IDLE` | 기본 대기 상태 |
| `WELCOME_1` | 환영 애니메이션 1 |
| `WELCOME_2` | 환영 애니메이션 2 |
| `WELCOME_3` | 환영 애니메이션 3 |
| `WELCOME_4` | 환영 애니메이션 4 |
| `HAPPY` | 장치 명령 성공 |
| `WARNING` | 비밀번호 실패 |
| `LOCKOUT` | 비밀번호 3회 실패 잠금 |
| `DOOR_WAIT` | 문 닫힘 중 움직임 감지 |
| `CLOSING` | 움직임 해제 후 문 다시 닫는 중 |
| `RAIN` | 비 감지 및 창문 자동 닫힘 |
| `PACKAGE` | 택배 도착 |
| `PACKAGE_PICKED` | 택배 수거 |
| `ERROR` | 센서 또는 장치 오류 |
| `LISTENING` | 향후 AI 명령 입력 대기 |
| `THINKING` | 향후 AI 응답 처리 중 |
| `AI_OFFLINE` | 향후 AI 연결 실패 |

제거할 프레임:

```text
RAIN_CLEARED
HOME
AWAY
MOTION_ALERT
```

---

## 6. 기본 대기 화면

특별한 알림이 없으면 `IDLE` 캐릭터를 표시한다.

```text
OLED: IDLE
LCD : SYSTEM READY
```

기본 캐릭터에는 다음과 같은 가벼운 애니메이션을 적용할 수 있다.

- 눈 깜빡임
- 눈동자 좌우 이동
- 짧게 웃는 표정
- 일정 시간 뒤 화면 절전

권장 눈 깜빡임 간격:

```python
"blink_interval_ms": 5000
```

---

## 7. 비밀번호 성공 환영 기능

기본 비밀번호:

```text
1 → 3 → 2 → 4
```

동작 순서:

```text
터치패널 비밀번호 입력
→ 비밀번호 확인
→ PASSWORD_ACCEPTED 이벤트
→ OLED 환영 애니메이션
→ LCD 출입 성공 안내
→ RGB LED 초록색
→ 부저 성공음
→ 자동문 빠르게 열기
```

LCD:

```text
ACCESS GRANTED
WELCOME HOME
```

OLED 애니메이션:

```text
WELCOME_1
→ WELCOME_2
→ WELCOME_3
→ WELCOME_4
```

프레임 예시:

- `WELCOME_1`: 눈을 크게 뜬 캐릭터
- `WELCOME_2`: 웃는 캐릭터
- `WELCOME_3`: 손을 흔드는 캐릭터
- `WELCOME_4`: 하트 또는 반짝임 표시

일반 PIR 움직임 감지로는 환영 애니메이션을 실행하지 않는다.

---

## 8. 환영 애니메이션 처리

```python
ANIMATIONS = {
    "WELCOME": [
        "WELCOME_1",
        "WELCOME_2",
        "WELCOME_3",
        "WELCOME_4",
    ]
}
```

설정 예시:

```python
"welcome_frame_interval_ms": 250,
"welcome_hold_ms": 2000,
```

긴 `time.sleep()`을 사용하지 않는다.

```python
if time.ticks_diff(now_ms, self.last_frame_at) >= self.frame_interval_ms:
    self.frame_index += 1
    self.last_frame_at = now_ms
```

애니메이션 중에도 자동문, 빗물센서, 초음파센서와 다른 출력장치가 계속 작동해야 한다.

---

## 9. 비밀번호 실패 표시

```text
비밀번호 실패
→ PASSWORD_REJECTED 이벤트
→ OLED WARNING
→ LCD ACCESS DENIED
→ RGB LED 빨간색
→ 부저 실패음
```

LCD:

```text
ACCESS DENIED
TRY AGAIN
```

권장 캐릭터:

- 찡그린 표정
- X 표시
- 느낌표
- 고개를 젓는 애니메이션

---

## 10. 비밀번호 입력 잠금

비밀번호를 연속 3회 틀리면 10초 동안 입력을 잠근다.

```text
비밀번호 3회 실패
→ DOOR_LOCKOUT 이벤트
→ OLED LOCKOUT
→ LCD DOOR LOCKOUT
→ RGB LED 빨강 점멸
→ 부저 경고음
```

LCD:

```text
DOOR LOCKOUT
WAIT 10 SEC
```

잠금 해제 후 활성 알림이 없으면 `IDLE`로 돌아간다.

---

## 11. 자동문 닫힘 중 움직임 감지

자동문이 천천히 닫히는 동안 PIR 센서가 문 근처의 움직임을 감지하면 문을 일시정지한다.

```text
문 천천히 닫는 중
→ 움직임 감지
→ 서보모터 일시정지
→ DOOR_PAUSED_BY_MOTION 이벤트
→ OLED DOOR_WAIT
```

LCD:

```text
MOTION DETECTED
DOOR PAUSED
```

권장 캐릭터:

- 손바닥을 내미는 정지 표정
- 문 옆에서 기다리는 캐릭터
- 느낌표와 정지 아이콘
- 눈을 크게 뜬 주의 표정

---

## 12. 움직임 해제 후 다시 닫기

움직임이 사라졌다고 즉시 문을 닫지 않는다. 안전 대기시간 동안 추가 움직임이 없을 때만 닫힘을 재개한다.

```text
DOOR_WAIT
→ 움직임 사라짐
→ 안전 대기시간 시작
→ 추가 움직임 없음
→ DOOR_CLOSING_RESUMED 이벤트
→ OLED CLOSING
→ 자동문 천천히 닫기 재개
```

LCD:

```text
DOOR CLOSING
PLEASE WAIT
```

움직임이 다시 감지되면 `DOOR_WAIT`으로 돌아간다.

문이 완전히 닫히면 `IDLE`로 복귀한다.

---

## 13. 빗물 감지 표시

비가 확정되어 창문을 닫을 때만 `RAIN` 캐릭터를 표시한다.

```text
빗물 감지
→ 일정 시간 확인
→ RAIN_DETECTED 이벤트
→ 창문 0°로 닫기
→ OLED RAIN
```

LCD:

```text
RAIN DETECTED
WINDOW CLOSED
```

권장 캐릭터:

- 우산을 쓴 캐릭터
- 머리 위로 빗방울이 떨어지는 캐릭터
- 창문을 닫는 캐릭터
- 구름과 빗방울 아이콘

비가 그친 뒤에는 별도의 `RAIN_CLEARED` 화면을 표시하지 않는다.

```text
비가 그침
→ 창문 닫힘 유지
→ 별도 화면 없음
→ 활성 알림 종료 후 IDLE
```

---

## 14. 택배 도착 표시

```text
택배 도착 확정
→ PACKAGE_ARRIVED 이벤트
→ OLED PACKAGE
→ LCD 택배 도착 안내
→ RGB LED 알림색
→ 부저 택배 알림음
```

LCD:

```text
PACKAGE ARRIVED
CHECK THE DOOR
```

권장 캐릭터:

- 상자를 들고 있는 캐릭터
- 문 앞의 택배 상자
- 상자 위 느낌표
- 작은 상자가 커지는 애니메이션

---

## 15. 택배 수거 표시

```text
택배 수거 확정
→ PACKAGE_PICKED_UP 이벤트
→ OLED PACKAGE_PICKED
→ LCD PACKAGE PICKED
→ 짧은 완료음
→ 일정 시간 후 IDLE
```

권장 캐릭터:

- 체크 표시
- 빈 현관 아이콘
- 웃는 캐릭터와 체크 아이콘

---

## 16. 오류 표시

센서, 서보모터 또는 통신 오류가 발생하면 `ERROR`를 표시한다.

```text
장치 오류
→ DEVICE_ERROR 이벤트
→ OLED ERROR
→ LCD 오류 내용 표시
```

LCD 예시:

```text
RAIN SENSOR ERR
```

```text
DOOR SERVO ERR
```

권장 캐릭터:

- X 모양 눈
- 깨진 표정
- 느낌표
- 공구 아이콘
- 끊어진 플러그

OLED 자체에 오류가 발생하면 OLED 기능만 비활성화하고 LCD와 자동화 기능은 계속 실행한다.

---

## 17. 향후 AI 비서 상태

향후 OpenAI 기반 생활비서를 연결할 때 다음 상태를 추가로 사용할 수 있다.

| 프레임 | 의미 |
|---|---|
| `LISTENING` | 사용자 입력을 받는 중 |
| `THINKING` | AI 응답 처리 중 |
| `HAPPY` | AI 명령 성공 |
| `AI_OFFLINE` | AI 서버 또는 인터넷 연결 실패 |
| `ERROR` | 처리 오류 |

예시:

```text
사용자 명령
→ LISTENING
→ THINKING
→ HAPPY
→ IDLE
```

AI 연결 실패:

```text
OLED: AI_OFFLINE
LCD : AI OFFLINE
      LOCAL MODE
```

AI 기능이 끊겨도 자동문, 빗물 감지, 택배 감지 기능은 계속 작동해야 한다.

---

## 18. 표시 우선순위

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

예시:

```text
WELCOME 애니메이션 표시 중
→ 자동문 안전정지 발생
→ WELCOME 중단
→ DOOR_WAIT 표시
```

```text
PACKAGE 표시 중
→ 장치 심각 오류 발생
→ PACKAGE 중단
→ ERROR 표시
```

---

## 19. 이벤트와 프레임 연결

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

    "AI_LISTENING": "LISTENING",
    "AI_THINKING": "THINKING",
    "AI_OFFLINE": "AI_OFFLINE",
}
```

사용하지 않을 연결:

```python
"MOTION_DETECTED": "WELCOME"
"RAIN_CLEARED": "RAIN_CLEARED"
"HOME_MODE_STARTED": "HOME"
"AWAY_MODE_STARTED": "AWAY"
```

---

## 20. OLED 상태 머신

```text
BOOTING
→ IDLE
→ 이벤트 발생
→ 우선순위 확인
→ 프레임 또는 애니메이션 표시
→ 표시 시간 종료
→ 다음 알림 또는 IDLE
```

권장 상태:

```text
BOOTING
IDLE
SHOWING_NOTIFICATION
ANIMATING
SLEEPING
ERROR
```

OLED 드라이버는 택배, 비 또는 자동문 상태를 직접 판단하지 않는다.

```python
oled.show_frame("PACKAGE")
oled.start_animation("WELCOME", 250)
oled.show_frame("RAIN")
```

프레임 선택은 `notification_manager.py`와 `display_manager.py`가 담당한다.

---

## 21. 프로젝트 파일 구조

```text
smart_home/
├─ config.py
├─ main.py
│
├─ assets/
│  ├─ __init__.py
│  └─ oled_frames.py
│
├─ drivers/
│  ├─ __init__.py
│  └─ oled_display.py
│
└─ features/
   ├─ notification_manager.py
   └─ display_manager.py
```

---

## 22. 픽셀 프레임 데이터

`assets/oled_frames.py`:

```python
FRAMES = {
    "BOOT": (...),
    "IDLE": (...),

    "WELCOME_1": (...),
    "WELCOME_2": (...),
    "WELCOME_3": (...),
    "WELCOME_4": (...),

    "HAPPY": (...),
    "WARNING": (...),
    "LOCKOUT": (...),

    "DOOR_WAIT": (...),
    "CLOSING": (...),

    "RAIN": (...),

    "PACKAGE": (...),
    "PACKAGE_PICKED": (...),

    "ERROR": (...),
    "LISTENING": (...),
    "THINKING": (...),
    "AI_OFFLINE": (...),
}
```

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

---

## 23. OLED 드라이버 인터페이스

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

    def show_frame_with_text(self, frame_name, text):
        pass

    def set_contrast(self, value):
        pass

    def power_on(self):
        pass

    def power_off(self):
        pass

    def scan_address(self):
        pass

    def get_last_error(self):
        pass
```

동일한 프레임은 반복해서 다시 그리지 않는다.

```python
def show_frame_if_changed(self, frame_name):
    if frame_name == self.current_frame:
        return

    self.show_frame(frame_name)
```

---

## 24. 애니메이션 업데이트

```python
def update(self, now_ms):
    if not self.animation_active:
        return

    elapsed = time.ticks_diff(
        now_ms,
        self.last_frame_at
    )

    if elapsed < self.frame_interval_ms:
        return

    self.frame_index += 1
    self.last_frame_at = now_ms
```

애니메이션 중에도 센서 측정과 서보모터 제어가 계속 실행되어야 한다.

---

## 25. OLED 화면 구성

128×64 OLED 기준:

```text
┌────────────────────────────┐
│                            │
│       픽셀 캐릭터 영역      │
│                            │
│                            │
├────────────────────────────┤
│      짧은 상태 문구         │
└────────────────────────────┘
```

권장 구성:

- 상단 48픽셀: 픽셀 캐릭터와 아이콘
- 하단 16픽셀: 짧은 상태명
- 자세한 안내: LCD 사용

---

## 26. 프레임 제작 방식

### 도형 함수

```python
oled.rect(20, 10, 88, 40, 1)
oled.fill_rect(40, 24, 8, 8, 1)
oled.fill_rect(80, 24, 8, 8, 1)
oled.line(48, 42, 72, 42, 1)
```

### 비트맵 데이터

```python
WELCOME_1 = bytearray([
    # 픽셀 데이터
])
```

권장 방식:

- 단순 얼굴: 도형 함수
- 손, 우산, 택배 상자: 비트맵
- 애니메이션: 2~4개 프레임
- 같은 이미지: 공통 프레임으로 재사용

---

## 27. 설정값

`config.py`:

```python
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
    "blink_interval_ms": 5000,

    "welcome_frame_interval_ms": 250,
    "welcome_hold_ms": 2000,

    "contrast": 180,
    "sleep_timeout_ms": 60000,
    "enable_animation": True,
}
```

---

## 28. 상태 저장소 구조

```python
{
    "display": {
        "oled_enabled": True,
        "oled_frame": "WELCOME_3",
        "oled_animation": "WELCOME",
        "oled_priority": 40,
        "oled_last_update_ms": 125000
    },
    "health": {
        "oled": {
            "ok": True,
            "error_count": 0,
            "last_error": None
        }
    }
}
```

---

## 29. 알림 구조 예시

비밀번호 성공:

```python
{
    "priority": 40,
    "type": "PASSWORD_ACCEPTED",
    "lcd_line1": "ACCESS GRANTED",
    "lcd_line2": "WELCOME HOME",
    "oled_animation": "WELCOME",
    "oled_frame": None,
    "rgb_state": "SUCCESS",
    "buzzer_pattern": "SUCCESS",
    "hold_ms": 2000
}
```

자동문 안전정지:

```python
{
    "priority": 80,
    "type": "DOOR_PAUSED_BY_MOTION",
    "lcd_line1": "MOTION DETECTED",
    "lcd_line2": "DOOR PAUSED",
    "oled_frame": "DOOR_WAIT",
    "oled_animation": None,
    "rgb_state": "WARNING",
    "buzzer_pattern": "NOTICE",
    "hold_ms": 1500
}
```

---

## 30. 오류 처리

```text
OLED 오류
→ 오류 로그 기록
→ OLED 오류 횟수 증가
→ OLED 기능만 비활성화
→ LCD와 자동화 기능 계속 실행
→ 일정 시간 후 재초기화 시도
```

LCD와 OLED가 같은 I2C 버스를 사용해도 오류 상태는 별도로 관리한다.

OLED 오류가 자동문, 빗물 감지, 택배 감지 기능을 중단시키면 안 된다.

---

## 31. 메모리 관리

- 같은 프레임을 반복해서 다시 그리지 않는다.
- 애니메이션당 2~4개 프레임을 권장한다.
- 복잡한 이미지보다 단순한 픽셀 캐릭터를 사용한다.
- 반복 실행 중 새로운 리스트와 바이트 배열 생성을 줄인다.
- 알림 큐 최대 크기를 제한한다.
- 일정 주기로 `gc.collect()`를 실행한다.
- 상태가 변경되었을 때만 OLED를 갱신한다.

---

## 32. 테스트 순서

### 기본 OLED 테스트

1. I2C 스캔으로 OLED 주소를 확인한다.
2. 화면 켜기·끄기를 테스트한다.
3. 문자 출력을 테스트한다.
4. `BOOT`, `IDLE`, `ERROR`를 표시한다.

### 환영 애니메이션 테스트

1. 비밀번호 `1-3-2-4`를 입력한다.
2. `PASSWORD_ACCEPTED` 이벤트를 확인한다.
3. `WELCOME_1`부터 `WELCOME_4`까지 표시되는지 확인한다.
4. 자동문이 빠르게 열리는 동안 애니메이션이 계속 실행되는지 확인한다.
5. 알림 종료 후 `IDLE`로 돌아가는지 확인한다.
6. 일반 PIR 움직임만으로 환영 화면이 나타나지 않는지 확인한다.

### 비밀번호 실패 테스트

1. 틀린 비밀번호를 입력한다.
2. `WARNING`을 확인한다.
3. 3회 연속 실패한다.
4. `LOCKOUT`을 확인한다.

### 자동문 움직임 정지 테스트

1. 자동문을 천천히 닫는다.
2. 문 근처에서 움직인다.
3. 문이 멈추고 `DOOR_WAIT`이 표시되는지 확인한다.
4. 움직임을 멈춘다.
5. 안전 대기시간 후 `CLOSING`이 표시되는지 확인한다.
6. 문이 닫히면 `IDLE`로 돌아가는지 확인한다.

### 빗물 감지 테스트

1. 빗물센서를 설정 시간 이상 젖게 한다.
2. 창문이 자동으로 닫히는지 확인한다.
3. `RAIN`이 표시되는지 확인한다.
4. 비가 그친 뒤 별도의 비 해제 화면이 나타나지 않는지 확인한다.

### 택배 테스트

1. 택배를 놓는다.
2. `PACKAGE`가 표시되는지 확인한다.
3. 택배를 제거한다.
4. `PACKAGE_PICKED`가 표시되는지 확인한다.
5. 이후 `IDLE`로 돌아가는지 확인한다.

### 오류 테스트

1. OLED 연결선을 분리한다.
2. 오류 로그가 기록되는지 확인한다.
3. 자동문, 빗물 감지, 택배 감지가 계속 작동하는지 확인한다.
4. OLED를 다시 연결하고 재초기화를 확인한다.

---

## 33. 완료 기준

- OLED가 정상적으로 초기화된다.
- `BOOT`와 `IDLE`이 표시된다.
- 일반 PIR 움직임만으로 환영 캐릭터가 나타나지 않는다.
- 비밀번호 성공 시에만 환영 애니메이션이 표시된다.
- 비밀번호 실패 시 `WARNING`이 표시된다.
- 3회 실패 시 `LOCKOUT`이 표시된다.
- 자동문 닫힘 중 움직임 감지 시 `DOOR_WAIT`이 표시된다.
- 움직임 해제 후 `CLOSING`이 표시된다.
- 비 감지 시 `RAIN`이 표시된다.
- 비 해제 전용 화면은 표시하지 않는다.
- 택배 도착과 수거 상태가 표시된다.
- 알림 우선순위가 정상 적용된다.
- OLED 오류가 전체 스마트홈을 중단시키지 않는다.
- AI 서버가 없어도 로컬 픽셀 캐릭터가 작동한다.

---

## 34. Cursor AI 최종 구현 프롬프트

```text
ESP32 MicroPython 기반 스마트홈 프로젝트에서
OLED 픽셀 캐릭터 AI 비서 기능을 구현해라.

핵심 요구사항:
- 일반 PIR 움직임 감지만으로 환영 캐릭터를 표시하지 마라.
- 자동문 비밀번호 입력 성공 시에만 환영 애니메이션을 표시해라.
- 비가 그친 상태를 별도의 OLED 화면으로 표시하지 마라.
- HOME과 AWAY 관련 OLED 기능을 구현하지 마라.
- 자동문, 빗물 감지, 택배 감지, 오류 상태를 OLED로 표현해라.

작성할 파일:
1. assets/oled_frames.py
2. drivers/oled_display.py
3. features/notification_manager.py
4. features/display_manager.py
5. tests/test_oled.py
6. tests/test_oled_events.py

필수 프레임:
- BOOT
- IDLE
- WELCOME_1
- WELCOME_2
- WELCOME_3
- WELCOME_4
- HAPPY
- WARNING
- LOCKOUT
- DOOR_WAIT
- CLOSING
- RAIN
- PACKAGE
- PACKAGE_PICKED
- ERROR
- LISTENING
- THINKING
- AI_OFFLINE

제거할 프레임:
- RAIN_CLEARED
- HOME
- AWAY
- MOTION_ALERT

필수 동작:

1. OLED 드라이버
- I2C OLED를 초기화해라.
- 주소가 없으면 I2C 스캔을 지원해라.
- show_frame(), show_frame_if_changed(), start_animation(),
  stop_animation(), update(now_ms), clear(), power_on(),
  power_off(), set_contrast(), get_last_error()를 구현해라.
- 같은 프레임이 이미 표시 중이면 다시 그리지 마라.
- 긴 sleep을 사용하지 마라.

2. 환영 애니메이션
- PASSWORD_ACCEPTED 이벤트에서만 WELCOME 애니메이션을 실행해라.
- WELCOME_1부터 WELCOME_4까지 순서대로 표시해라.
- MOTION_DETECTED 이벤트는 WELCOME과 연결하지 마라.

3. 비밀번호 실패와 잠금
- PASSWORD_REJECTED는 WARNING으로 연결해라.
- DOOR_LOCKOUT은 LOCKOUT으로 연결해라.

4. 자동문 안전정지
- DOOR_PAUSED_BY_MOTION은 DOOR_WAIT으로 연결해라.
- DOOR_CLOSING_RESUMED는 CLOSING으로 연결해라.
- DOOR_CLOSED 후 활성 알림이 없으면 IDLE로 돌아가라.

5. 빗물 감지
- RAIN_DETECTED와 WINDOW_CLOSED_BY_RAIN은 RAIN으로 연결해라.
- RAIN_CLEARED에는 별도의 OLED 알림을 표시하지 마라.

6. 택배 감지
- PACKAGE_ARRIVED는 PACKAGE로 연결해라.
- PACKAGE_PICKED_UP은 PACKAGE_PICKED로 연결해라.

7. 오류
- DEVICE_ERROR는 ERROR로 연결해라.
- OLED 오류가 전체 프로그램을 종료시키면 안 된다.

8. 알림 우선순위
- 오류: 100
- 자동문 잠금: 90
- 자동문 움직임 감지: 80
- 비 감지: 70
- 비밀번호 실패: 60
- 택배 도착: 50
- 비밀번호 성공: 40
- 택배 수거: 30
- 일반 성공: 20
- IDLE: 10

9. 테스트
- I2C 주소 테스트
- 환영 애니메이션 테스트
- 일반 PIR 움직임에서 환영 화면이 나오지 않는 테스트
- 비밀번호 실패와 잠금 테스트
- 자동문 움직임 정지 테스트
- 빗물 감지 테스트
- 비가 그친 뒤 별도 화면이 나오지 않는 테스트
- 택배 도착과 수거 테스트
- OLED 연결 해제 오류 테스트
- 알림 우선순위 테스트를 작성해라.
```

---

## 35. 최종 동작 요약

```text
부팅
→ BOOT
→ IDLE

비밀번호 성공
→ WELCOME 애니메이션
→ 자동문 빠르게 열기
→ IDLE

비밀번호 실패
→ WARNING

비밀번호 3회 실패
→ LOCKOUT

자동문 닫힘 중 움직임 감지
→ DOOR_WAIT
→ 움직임 해제
→ CLOSING
→ 문 닫힘
→ IDLE

비 감지
→ RAIN
→ 창문 자동 닫힘
→ IDLE

비가 그침
→ 별도 OLED 화면 없음
→ 창문 닫힘 유지
→ IDLE

택배 도착
→ PACKAGE

택배 수거
→ PACKAGE_PICKED
→ IDLE

장치 오류
→ ERROR
```

---

## 36. 최종 핵심 규칙

```text
OLED 픽셀 AI는 스마트홈 상태를 캐릭터로 표현한다.
일반 PIR 움직임만으로 환영 캐릭터를 표시하지 않는다.
올바른 비밀번호 입력 성공 시에만 환영 애니메이션을 표시한다.
자동문 닫힘 중 움직임 감지 시 DOOR_WAIT을 표시한다.
비 감지 시 RAIN을 표시하지만 비 해제 전용 화면은 사용하지 않는다.
HOME과 AWAY 전용 화면은 사용하지 않는다.
택배 도착과 수거 상태를 OLED로 표시한다.
상태가 변경될 때만 화면을 갱신한다.
애니메이션은 긴 sleep 없이 비차단 방식으로 실행한다.
OLED 오류가 전체 스마트홈 기능을 중단시키면 안 된다.
향후 AI 기능은 LISTENING, THINKING, AI_OFFLINE으로 확장한다.
```
