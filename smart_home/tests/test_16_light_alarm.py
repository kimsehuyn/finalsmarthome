"""조명·알람 컨트롤러 단독 시험 (보드에서 실행)."""
import time

import pins
from core.logger import Logger
from core.state_store import StateStore
from drivers.rgb_led import RgbLed
from drivers.buzzer import Buzzer
from features.light_controller import LightController
from features.alarm_controller import AlarmController

logger = Logger()
store = StateStore()
rgb = RgbLed(pins.PIN_RGB_R, pins.PIN_RGB_G, pins.PIN_RGB_B, logger=logger)
buzzer = Buzzer(pins.PIN_BUZZER, logger=logger)
light = LightController(rgb, store, logger=logger)
alarm = AlarmController(buzzer, store, logger=logger)


def _pump(ms):
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(time.ticks_ms(), end) < 0:
        now = time.ticks_ms()
        light.update(now)
        alarm.update(now)
        rgb.update(now)
        buzzer.update(now)
        time.sleep_ms(5)


print("LED_COLOR red")
print(light.set_color({"color": "red"}))
_pump(500)

print("LED_DIM")
print(light.dim())
_pump(400)

print("LED_TIMER arm (check state)")
print(light.timer({"minutes": 5}))
assert store.get_path("devices", "led_timer_until_ms") is not None
print("led_timer_until_ms ok")

print("LED_OFF")
print(light.off())
_pump(200)

print("ALARM_BEEP")
print(alarm.beep())
_pump(300)

print("ALARM_TIMER arm (check state)")
print(alarm.timer({"minutes": 3}))
assert store.get_path("devices", "alarm_timer_until_ms") is not None
print("alarm_timer_until_ms ok")
print(alarm.timer({"minutes": 0}))

print("ALARM_TRIGGER short")
print(alarm.trigger())
_pump(800)
print(alarm.mute())
_pump(200)

print("light/alarm test done")
