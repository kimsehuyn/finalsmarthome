"""문 서보만 — GPIO16(RX2)만 사용. 재조립 Step 3.

Thonny: Ctrl+C로 main 중지 → 이 파일만 Run.
이 단계에서는 문 서보만 연결할 것.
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
OPEN = 90
CLOSE = 0

print("=== DOOR ONLY GPIO%d (RX2) ===" % DOOR_PIN)
print("재조립 Step 3 — 이 코드는 핀 %d 만 제어합니다." % DOOR_PIN)
print("창문을 연결하지 마세요.")
print("stall(웅웅만): tests/test_05b_servo_door_diag.py → REBUILD_GUIDE stall 진단")

if DOOR_PIN != 16:
    print("STEP3 FAIL: pins.PIN_DOOR_SERVO=%s (expect 16)" % DOOR_PIN)
else:
    servo = None
    try:
        servo = Servo(
            DOOR_PIN,
            frequency_hz=50,
            min_pulse_us=500,
            max_pulse_us=2500,
            initial_angle=CLOSE,
            logger=Logger(),
        )
        if not servo.is_ok():
            print("오류:", servo.get_last_error())
            print("STEP3 FAIL")
        else:
            print("열기")
            servo.move_to(OPEN, step=5, interval_ms=15)
            while servo.is_moving():
                servo.update(time.ticks_ms())
                time.sleep_ms(5)
            time.sleep_ms(1000)

            print("닫기")
            servo.move_to(CLOSE, step=1, interval_ms=30)
            while servo.is_moving():
                servo.update(time.ticks_ms())
                time.sleep_ms(5)
            print("문 테스트 끝 — 문만 움직였으면 OK")
            print("STEP3 PASS")
    finally:
        if servo is not None:
            try:
                servo.deinit()
            except Exception:
                pass
        try:
            PWM(Pin(DOOR_PIN), freq=50).deinit()
        except Exception:
            pass
