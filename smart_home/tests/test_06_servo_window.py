"""창문 서보만 — GPIO13(D13)만 사용. 재조립 Step 4.

Thonny: Ctrl+C로 main 중지 → 이 파일만 Run.
통과 후 test_05_servo_door.py로 교차 확인(문만 움직여야 함).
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

WINDOW_PIN = pins.PIN_WINDOW_SERVO
OPEN = 90
CLOSE = 0

print("=== WINDOW ONLY GPIO%d (D13) ===" % WINDOW_PIN)
print("재조립 Step 4 — 이 코드는 핀 %d 만 제어합니다." % WINDOW_PIN)

if WINDOW_PIN != 13:
    print("STEP4a FAIL: pins.PIN_WINDOW_SERVO=%s (expect 13)" % WINDOW_PIN)
else:
    servo = None
    try:
        servo = Servo(
            WINDOW_PIN,
            frequency_hz=50,
            min_pulse_us=500,
            max_pulse_us=2500,
            initial_angle=OPEN,
            logger=Logger(),
        )
        if not servo.is_ok():
            print("오류:", servo.get_last_error())
            print("STEP4a FAIL")
        else:
            print("닫기")
            servo.move_to(CLOSE, step=2, interval_ms=20)
            while servo.is_moving():
                servo.update(time.ticks_ms())
                time.sleep_ms(5)
            time.sleep_ms(1000)

            print("열기")
            servo.move_to(OPEN, step=2, interval_ms=20)
            while servo.is_moving():
                servo.update(time.ticks_ms())
                time.sleep_ms(5)
            print("창문 테스트 끝 — 창문만 움직였으면 OK")
            print("다음: test_05_servo_door.py 실행 → 문만 움직여야 함")
            print("STEP4a PASS")
    finally:
        if servo is not None:
            try:
                servo.deinit()
            except Exception:
                pass
        try:
            PWM(Pin(WINDOW_PIN), freq=50).deinit()
        except Exception:
            pass
