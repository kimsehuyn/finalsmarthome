"""빗물 자동창문 — 센서+서보 (부품 필요)."""
import time
import pins
import config
from core.logger import Logger
from core.event_queue import EventQueue
from core.state_store import StateStore
from drivers.rain_sensor import RainSensor
from drivers.servo import Servo
from features.rain_window import RainWindow

logger = Logger()
eq = EventQueue(24, logger)
store = StateStore()
sensor = RainSensor(pins.PIN_RAIN_SENSOR, logger=logger)
servo = Servo(pins.PIN_WINDOW_SERVO, initial_angle=90, logger=logger)
rw = RainWindow(sensor, servo, eq, store, logger=logger)

print("state", rw.get_state())
for i in range(100):
    now = time.ticks_ms()
    if sensor.is_ok():
        sensor.update(now)
    if servo.is_ok():
        servo.update(now)
    rw.update(now)
    while eq.has_items():
        ev = eq.pop()
        print("event", ev.get("type"), "state", rw.get_state())
    time.sleep_ms(50)
print("final", rw.get_state())
