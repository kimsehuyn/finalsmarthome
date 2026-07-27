# 스마트홈 회로·펌웨어 단계별 재조립

웹(`smart_home_web`)은 수정하지 않습니다. **코드 업로드 + 배선만** 처음부터 다시 합니다.

## 공통 규칙

1. 한 단계 = 부품 추가 1회 + 테스트 1개(또는 명시된 교차 테스트)
2. 통과 전에 다음 단계로 가지 않음
3. 재조립 중 **`main.py` 실행 금지** → Thonny **Stop** 또는 **Ctrl+C**
4. 서보 3핀은 쉴드에서 **한 GPIO 칸의 S · V · G에 세로로**만 꽂기
5. 문 서보 = **RX2 (GPIO16)**, 창문 = **D13 (GPIO13)**

---

## Step 0 — 전부 분리

- [ ] USB 전원 분리
- [ ] 쉴드의 점퍼·서보·센서 **전부** 제거 (보드만 남김)
- [ ] 서보 케이블 끝에서 Signal이 서로 묶여 있지 않은지 확인

**Thonny:** 아직 업로드/테스트하지 않음.

---

## Step 1 — Thonny에 펌웨어 업로드

1. USB 연결 → 인터프리터: **MicroPython (ESP32)**
2. **Ctrl+C** / Stop 으로 실행 중지
3. PC의 `smart_home/` **안 내용**을 장치 **루트(`/`)** 에 Upload  
   (폴더째 `smart_home` 이름으로 넣지 말 것)

장치 루트에 있어야 할 것:

```
/config.py
/pins.py          ← PIN_DOOR_SERVO = 16 인지 확인
/main.py
/boot.py
/drivers/
/core/
/features/
/lib/
/tests/
```

4. **Ctrl+D** 리부트 → `main`이 돌면 다시 **Ctrl+C**

- [ ] 업로드 완료
- [ ] main 중지됨

---

## Step 2 — 핀 상수 (배선 없음)

장치에서 `tests/test_00_pins.py` 실행.

기대:

- `PIN_DOOR_SERVO = 16`
- `PIN_WINDOW_SERVO = 13`
- `OK no duplicate...`
- 마지막에 `STEP2 PASS`

- [ ] Step 2 통과

---

## Step 3 — 문 서보만

| 선 | 쉴드 |
|----|------|
| Signal | **RX2 (GPIO16)** |
| VCC | 5V |
| GND | GND |

이 단계에서는 **이 서보만** 연결.

실행: `tests/test_05_servo_door.py`

기대: `=== DOOR ONLY GPIO16 ===`, 문만 열림/닫힘, `STEP3 PASS`

**STEP3 PASS인데 웅웅만 나고 안 움직이면** (stall):

1. USB 분리 → 호른 **중앙 나사** 반시계 **1/4~1/2바퀴** 풀기 → `test_05` 재실행
2. 호른을 **메커니즘에서 분리** → `test_05` → 호른만 돌아가는지 확인
3. 여전히 stall이면 `tests/test_05b_servo_door_diag.py` 실행 (각도·duty 출력)
4. 아래 **「문 서보 stall 진단」** 절차 진행

- [ ] Step 3 통과

---

## 문 서보 stall 진단 (Step 3 실패 시)

`test_05`가 PASS인데 **웅웅(stall)만** 나면 소프트웨어가 아니라 **배선·호른·기계 부하·서보** 문제입니다.

### 1) 호른·부하 점검

| 순서 | 조치 | 기대 |
|------|------|------|
| A | 호른 나사 1/4~1/2바퀴 풀기 | 손으로 호른이 부드럽게 돌아감 |
| B | 호른만 분리 후 `test_05` | 호른이 0°↔90° 회전 |
| C | 메커니즘 연결 후 `test_05` | B와 비교 |

| B 결과 | 의미 |
|--------|------|
| 호른만 회전 | 서보·GPIO16 OK → **메커니즘/각도** 문제 |
| 호른도 웅웅 | **서보 고장** 또는 Signal/VCC/GND |

### 2) 핀 확인

장치에서 `tests/test_00_pins.py` 실행:

- `PIN_DOOR_SERVO = 16`, `STEP2 PASS` 필수
- 16이 아니면 `pins.py` 재업로드

문 Signal 배선: **RX2 (GPIO16)** — D13·GPIO4(구 버전) 아님.

### 3) Signal 교차 테스트 (원래 배선으로 복구할 것)

**테스트 A — 창문 서보 Signal → RX2(D16)**

1. 창문 서보 Signal만 GPIO16에 연결 (VCC/GND는 창문 쪽 그대로)
2. `tests/test_05_servo_door.py` 실행

| 결과 | 의미 |
|------|------|
| D16에서 창문 서보 움직임 | GPIO16·PWM 정상 → **문 서보 또는 문 메커니즘** |
| D16에서도 안 움직임 | **RX2 배선/쉴드 칸** 오배선 |

**테스트 B — 문 서보 Signal → D13**

1. 문 서보 Signal만 D13에 연결
2. `tests/test_06_servo_window.py` 실행

| 결과 | 의미 |
|------|------|
| D13에서 문 서보 움직임 | 문 서보 정상 → **RX2 배선** 문제 |
| D13에서도 웅웅 | **문 서보 고장** 또는 호른/메커니즘 stall |

### 4) 원인별 해결

| Case | 조치 |
|------|------|
| 호른만 돌고 메커니즘에서 stall | 호른 각도 재캘리브레이션; `config.py`의 `door_closed_angle` / `door_open_angle` 실측 조정 (예: 10~80) |
| GPIO16 배선 | Signal을 **RX2** 칸 S에 재연결 → `test_00` → `test_05` |
| 문 서보 고장 | SG90 동일 규격으로 교체 → Step 3부터 재진행 |
| 2대 동시 구동 시 전원 부족 | 서보 VCC 외부 5V, GND ESP32와 공통 |

진단 스크립트: `tests/test_05b_servo_door_diag.py` (각도·duty_u16 단계 출력)

---

## Step 4 — 창문 서보 추가

| 선 | 쉴드 |
|----|------|
| Signal | **D13** |
| VCC | 5V |
| GND | GND |

1. `tests/test_06_servo_window.py` → 창문만, `STEP4a PASS`
2. `tests/test_05_servo_door.py` → **문만** (창문 따라 움직이면 Step 3으로 복귀)

D32 등에 서보 금지.

- [ ] Step 4 통과

---

## Step 5 — RGB + 부저

| 부품 | 핀 |
|------|-----|
| RGB R / G / B | D25 / D26 / D27 |
| 부저 Signal | D23 |

실행: `tests/test_04_rgb_buzzer.py` → `STEP5 PASS`

- [ ] Step 5 통과

---

## Step 6 — I2C (LCD / OLED)

| 선 | 핀 |
|----|-----|
| SDA | D21 |
| SCL | D22 |
| VCC/GND | 모듈 규격 (보통 3V3 또는 5V)

1. `tests/test_01_i2c_scan.py` — 주소 출력
2. `tests/test_03_lcd_basic.py`
3. OLED 있으면 `tests/test_02_oled_basic.py`

- [ ] Step 6 통과

---

## Step 7 — 터치패드

| 터치 | 핀 |
|------|-----|
| 1 | D17 |
| 2 | D5 |
| 3 | D18 |
| 4 | D19 |

실행: `tests/test_11_touchpad.py`

- [ ] Step 7 통과

---

## Step 8 — PIR

| 선 | 핀 |
|----|-----|
| OUT | D34 |
| VCC / GND | 모듈 규격 |

실행: `tests/test_12_pir.py` (워밍업 수 초~수십 초)

- [ ] Step 8 통과

---

## Step 9 — 빗물 센서

| 선 | 핀 |
|----|-----|
| AO 또는 S | **D35** |
| VCC | 3V3 권장 (5V면 분압) |
| GND | GND |

1. `tests/test_07_rain_sensor.py`
2. `tests/test_08_rain_window.py` (창문 서보와 함께)

- [ ] Step 9 통과

---

## Step 10 — 초음파

| 선 | 핀 |
|----|-----|
| TRIG | D32 |
| ECHO | D33 (**5V면 분압 필수**) |
| VCC / GND | 모듈 규격 |

1. `tests/test_09_ultrasonic.py`
2. 필요 시 `tests/test_10_package_detector.py`

- [ ] Step 10 통과

---

## Step 11 — 통합 + 웹 (여기서만 main)

1. `main.py` 실행 (또는 Ctrl+D 후 부팅)
2. 시리얼에 BLE / `ESP_hyun` / ready 확인
3. 기존 웹 앱 실행 → 설정에서 BLE 연결
4. 문·창문·조명·알람 등 **기존 UI**로 확인 (웹 코드 변경 없음)

- [ ] Step 11 통과

---

## Thonny 문제 해결

| 증상 | 조치 |
|------|------|
| `no module named 'config'` | `smart_home` 내용을 장치 **루트**에 업로드 |
| 테스트 중 다른 서보도 움직임 | Signal 공유/잘못된 칸 — 해당 Step 배선 재확인 |
| main이 계속 돔 | Ctrl+C 후 테스트만 Run |
| 문이 GPIO4를 씀 | 장치 `pins.py`가 최신(16)인지 다시 업로드 |
| STEP3 PASS + 웅웅만, 안 움직임 | 호른 나사 풀기 → 호른 분리 후 `test_05` → `test_05b` → **문 서보 stall 진단** 절 |

## 핀 요약 (`pins.py`)

| 기능 | GPIO | 쉴드 표기 |
|------|------|-----------|
| 문 서보 | 16 | RX2 |
| 창문 서보 | 13 | D13 |
| PIR | 34 | D34 |
| 빗물 | 35 | D35 |
| 초음파 TRIG/ECHO | 32 / 33 | D32 / D33 |
| 부저 | 23 | D23 |
| RGB | 25/26/27 | D25/D26/D27 |
| I2C | 21 / 22 | D21 / D22 |
| 터치 1~4 | 17/5/18/19 | D17/D5/D18/D19 |
