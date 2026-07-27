"""RGB + 부저 테스트. 재조립 Step 5."""
import time
import pins
from drivers.rgb_led import RgbLed
from drivers.buzzer import Buzzer
from core.logger import Logger

print("=== STEP5 RGB+BUZZER ===")
print("R=%s G=%s B=%s buzzer=%s" % (
    pins.PIN_RGB_R, pins.PIN_RGB_G, pins.PIN_RGB_B, pins.PIN_BUZZER,
))

logger = Logger()
rgb = RgbLed(pins.PIN_RGB_R, pins.PIN_RGB_G, pins.PIN_RGB_B, logger=logger)
buzzer = Buzzer(pins.PIN_BUZZER, logger=logger)

ok = rgb.is_ok() and buzzer.is_ok()
if not ok:
    print("init fail rgb=%s buzzer=%s" % (rgb.is_ok(), buzzer.is_ok()))
    print("STEP5 FAIL")
else:
    print("RGB red")
    rgb.set_color(1, 0, 0)
    time.sleep_ms(400)
    print("RGB green")
    rgb.set_color(0, 1, 0)
    time.sleep_ms(400)
    print("RGB blue")
    rgb.set_color(0, 0, 1)
    time.sleep_ms(400)
    rgb.off()

    print("buzzer beep")
    now = time.ticks_ms()
    buzzer.beep(880, 200, now_ms=now)
    end = time.ticks_add(now, 500)
    while time.ticks_diff(time.ticks_ms(), end) < 0:
        buzzer.update(time.ticks_ms())
        time.sleep_ms(5)
    print("RGB/buzzer done")
    print("STEP5 PASS")
