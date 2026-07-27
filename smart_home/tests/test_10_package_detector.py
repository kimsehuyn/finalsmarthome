"""택배 감지 상태머신 — 보정 후 거리 변화 관찰."""
import time
import pins
from core.logger import Logger
from core.event_queue import EventQueue
from core.state_store import StateStore
from drivers.ultrasonic import Ultrasonic
from features.package_detector import PackageDetector

logger = Logger()
eq = EventQueue(24, logger)
store = StateStore()
us = Ultrasonic(pins.PIN_ULTRASONIC_TRIG, pins.PIN_ULTRASONIC_ECHO, logger=logger)
pd = PackageDetector(us, eq, store, logger=logger)

print("warmup samples...")
for _ in range(10):
    now = time.ticks_ms()
    us.update(now)
    time.sleep_ms(200)

print(pd.calibrate())
for _ in range(120):
    now = time.ticks_ms()
    us.update(now)
    pd.update(now)
    while eq.has_items():
        ev = eq.pop()
        print("event", ev.get("type"), "state", pd.get_state(), "dist", us.get_median_cm())
    time.sleep_ms(100)
