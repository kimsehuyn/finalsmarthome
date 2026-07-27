"""문 서보 stall 진단 — GPIO16(RX2). Step 3 보조 테스트.

Thonny: Ctrl+C로 main 중지 → 이 파일만 Run.

실행 전 확인 (순서대로):
  1) 호른 중앙 나사를 1/4~1/2바퀴 풀었는지
  2) (1차) 호른을 메커니즘에서 분리한 상태에서 실행
  3) (2차) 메커니즘에 연결한 상태에서 다시 실행해 비교

기대:
  - 각도·duty_u16 값이 단계마다 출력됨
  - 호른 분리 시 호른이 0→30→60→90→… 회전
  - 웅웅만 나고 각도는 바뀌는데 호른이 안 돌면 → stall (나사/부하/고장)
"""
import time
import sys

for _p in ("", "."):
    if _p not in sys.path:
        try:
            sys.path.append(_p)
        except Exception:
            pass

import pins
from machine import Pin, PWM
from drivers.servo import Servo
from core.logger import Logger

DOOR_PIN = pins.PIN_DOOR_SERVO
FREQ_HZ = 50
MIN_PULSE_US = 500
MAX_PULSE_US = 2500
MIN_ANGLE = 0
MAX_ANGLE = 180
STEPS = (0, 30, 60, 90, 60, 30, 0)
HOLD_MS = 800


def angle_to_duty_u16(angle):
    span = MAX_ANGLE - MIN_ANGLE
    if span <= 0:
        pulse = MIN_PULSE_US
    else:
        ratio = (angle - MIN_ANGLE) / float(span)
        pulse = MIN_PULSE_US + ratio * (MAX_PULSE_US - MIN_PULSE_US)
    period_us = 1000000.0 / FREQ_HZ
    duty16 = int(pulse / period_us * 65535)
    if duty16 < 0:
        duty16 = 0
    if duty16 > 65535:
        duty16 = 65535
    return duty16


print("=== DOOR DIAG GPIO%d (RX2) ===" % DOOR_PIN)
print("")
print("[사전 점검]")
print("  - 호른 나사: 너무 조이면 웅웅만 나고 안 움직임")
print("  - 1차: 호른을 메커니즘에서 분리한 뒤 실행")
print("  - 2차: 메커니즘 연결 후 같은 테스트로 비교")
print("")

if DOOR_PIN != 16:
    print("DIAG FAIL: pins.PIN_DOOR_SERVO=%s (expect 16)" % DOOR_PIN)
    print("→ pins.py 재업로드 후 tests/test_00_pins.py 로 확인")
else:
    servo = None
    stall_hint = False
    try:
        servo = Servo(
            DOOR_PIN,
            frequency_hz=FREQ_HZ,
            min_pulse_us=MIN_PULSE_US,
            max_pulse_us=MAX_PULSE_US,
            initial_angle=0,
            logger=Logger(),
        )
        if not servo.is_ok():
            print("오류:", servo.get_last_error())
            print("DIAG FAIL")
        else:
            print("핀=%d  freq=%dHz  pulse=%d~%dus" % (
                DOOR_PIN, FREQ_HZ, MIN_PULSE_US, MAX_PULSE_US,
            ))
            print("각도 순서:", STEPS)
            print("")

            for angle in STEPS:
                servo.set_angle(angle)
                time.sleep_ms(HOLD_MS)
                cur = servo.get_current_angle()
                calc_duty = angle_to_duty_u16(angle)
                print(
                    "  target=%3d  current=%5.1f  calc_duty_u16=%5d"
                    % (angle, cur, calc_duty)
                )
                if abs(cur - angle) > 1.0:
                    stall_hint = True

            print("")
            if stall_hint:
                print("[힌트] set_angle 값과 current 불일치 — 드라이버 확인")
            print("[stall 판별]")
            print("  - 호른 분리 후에도 웅웅 + 호른 안 돎 → 서보 고장 또는 Signal/VCC/GND")
            print("  - 호른만 돌고 메커니즘 연결 시 stall → 각도/메커니즘 걸림")
            print("  - test_06 + 문 Signal을 D13에 → D13에서 움직이면 RX2 배선 의심")
            print("")
            print("DIAG DONE — Thonny 출력을 저장해 두세요")
    finally:
        if servo is not None:
            try:
                servo.deinit()
            except Exception:
                pass
        try:
            PWM(Pin(DOOR_PIN), freq=FREQ_HZ).deinit()
        except Exception:
            pass
