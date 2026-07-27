"""스마트 자동문 — 비밀번호 1-1-1-1 (문 서보·PIR·터치 필요)."""
import time
import pins
import config
from core.logger import Logger
from core.event_queue import EventQueue
from core.state_store import StateStore
from drivers.servo import Servo
from drivers.touchpad import Touchpad
from drivers.pir_sensor import PirSensor
from features.smart_door import SmartDoor

logger = Logger()
eq = EventQueue(24, logger)
store = StateStore()
servo = Servo(pins.PIN_DOOR_SERVO, initial_angle=0, logger=logger)
touch = Touchpad(
    [pins.PIN_TOUCH_1, pins.PIN_TOUCH_2, pins.PIN_TOUCH_3, pins.PIN_TOUCH_4],
    debounce_ms=config.DOOR["touch_debounce_ms"],
    active_high=config.DOOR.get("touch_active_high", True),
    pull_down=config.DOOR.get("touch_pull_down", True),
    cooldown_ms=config.DOOR.get("touch_cooldown_ms", 900),
    boot_ignore_ms=config.DOOR.get("touch_boot_ignore_ms", 2000),
    release_ms=config.DOOR.get("touch_release_ms", 200),
    global_cooldown_ms=config.DOOR.get("touch_global_cooldown_ms", 350),
    logger=logger,
)
pir = PirSensor(pins.PIN_DOOR_PIR, warmup_ms=2000, logger=logger)
door = SmartDoor(servo, touch, pir, eq, store, logger=logger)

print("enter password 1-1-1-1")
end = time.ticks_add(time.ticks_ms(), 120000)
while time.ticks_diff(time.ticks_ms(), end) < 0:
    now = time.ticks_ms()
    if servo.is_ok():
        servo.update(now)
    touch.update(now)
    pir.update(now)
    door.update(now)
    while eq.has_items():
        ev = eq.pop()
        if ev.get("type") != "STATE_CHANGED":
            print("event", ev.get("type"), "door", door.get_state())
    time.sleep_ms(5)
