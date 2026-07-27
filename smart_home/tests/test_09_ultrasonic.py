"""초음파 거리 출력. 재조립 Step 10."""
import time
import pins
import config
from drivers.ultrasonic import Ultrasonic
from core.logger import Logger

print(
    "=== STEP10a ULTRASONIC TRIG=%s ECHO=%s ==="
    % (pins.PIN_ULTRASONIC_TRIG, pins.PIN_ULTRASONIC_ECHO)
)
us = Ultrasonic(
    pins.PIN_ULTRASONIC_TRIG,
    pins.PIN_ULTRASONIC_ECHO,
    echo_timeout_us=config.PACKAGE["echo_timeout_us"],
    logger=Logger(),
)
if not us.is_ok():
    print("ultrasonic unavailable:", us.get_last_error())
    print("STEP10a FAIL")
else:
    for _ in range(40):
        now = time.ticks_ms()
        us.update(now)
        print(
            "cm=%s median=%s valid=%s err=%s"
            % (us.get_distance_cm(), us.get_median_cm(), us.is_valid(), us.get_last_error())
        )
        time.sleep_ms(200)
    print("STEP10a PASS")
