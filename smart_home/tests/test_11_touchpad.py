"""터치패널 1~4 입력 로그. 재조립 Step 7."""
import time
import pins
import config
from drivers.touchpad import Touchpad
from core.logger import Logger

print("=== STEP7 TOUCH 17/5/18/19 ===")
tp = Touchpad(
    [pins.PIN_TOUCH_1, pins.PIN_TOUCH_2, pins.PIN_TOUCH_3, pins.PIN_TOUCH_4],
    debounce_ms=config.DOOR["touch_debounce_ms"],
    active_high=config.DOOR.get("touch_active_high", True),
    pull_down=config.DOOR.get("touch_pull_down", True),
    cooldown_ms=config.DOOR.get("touch_cooldown_ms", 900),
    boot_ignore_ms=config.DOOR.get("touch_boot_ignore_ms", 2000),
    release_ms=config.DOOR.get("touch_release_ms", 200),
    global_cooldown_ms=config.DOOR.get("touch_global_cooldown_ms", 350),
    logger=Logger(),
)
print("touch ok", tp.is_ok(), "press 1 four times for password 1111 (30s)")
if not tp.is_ok():
    print("STEP7 FAIL")
else:
    end = time.ticks_add(time.ticks_ms(), 30000)
    while time.ticks_diff(time.ticks_ms(), end) < 0:
        now = time.ticks_ms()
        tp.update(now)
        while tp.has_digit():
            print("digit", tp.pop_digit())
        time.sleep_ms(10)
    print("touch test done")
    print("STEP7 PASS")
