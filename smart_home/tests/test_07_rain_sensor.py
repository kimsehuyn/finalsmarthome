"""빗물센서 ADC 출력. 재조립 Step 9."""
import time
import pins
import config
from drivers.rain_sensor import RainSensor
from core.logger import Logger

print("=== STEP9a RAIN GPIO%d ===" % pins.PIN_RAIN_SENSOR)
sensor = RainSensor(
    pins.PIN_RAIN_SENSOR,
    sample_interval_ms=config.RAIN_WINDOW["sample_interval_ms"],
    sample_count=config.RAIN_WINDOW["sample_count"],
    wet_threshold=config.RAIN_WINDOW["wet_threshold"],
    wet_when_lower=config.RAIN_WINDOW["wet_when_lower"],
    wet_detect_mode=config.RAIN_WINDOW.get("wet_detect_mode", "average"),
    logger=Logger(),
)
if not sensor.is_ok():
    print("rain sensor unavailable:", sensor.get_last_error())
    print("STEP9a FAIL")
else:
    for _ in range(30):
        now = time.ticks_ms()
        sensor.update(now)
        print(
            "raw=%s avg=%s wet=%s valid=%s"
            % (sensor.get_raw(), sensor.get_average(), sensor.is_wet(), sensor.is_valid())
        )
        time.sleep_ms(200)
    print("STEP9a PASS — next: test_08_rain_window.py")
