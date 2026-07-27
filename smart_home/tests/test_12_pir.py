"""PIR 움직임 감지. 재조립 Step 8."""
import time
import pins
import config
from drivers.pir_sensor import PirSensor
from core.logger import Logger

print("=== STEP8 PIR GPIO%d ===" % pins.PIN_DOOR_PIR)
# 테스트용으로 warmup 짧게
pir = PirSensor(pins.PIN_DOOR_PIR, warmup_ms=2000, logger=Logger())
print("pir ok", pir.is_ok(), "warming up 2s...")
if not pir.is_ok():
    print("STEP8 FAIL")
else:
    end = time.ticks_add(time.ticks_ms(), 20000)
    while time.ticks_diff(time.ticks_ms(), end) < 0:
        now = time.ticks_ms()
        pir.update(now)
        print("ready=%s motion=%s" % (pir.is_ready(), pir.is_motion()))
        time.sleep_ms(300)
    print("STEP8 PASS")
