"""OLED 기본 표시 (미연결 시 오류만 출력하고 종료)."""
import sys
sys.path.append("lib")
import time
import pins
import config
from drivers.oled_display import OLEDDisplay
from core.logger import Logger

logger = Logger()
oled = OLEDDisplay(
    pins.PIN_I2C_SDA,
    pins.PIN_I2C_SCL,
    width=config.OLED["width"],
    height=config.OLED["height"],
    logger=logger,
)
if not oled.is_ok():
    print("OLED not available:", oled.get_last_error())
else:
    for name in ("BOOT", "IDLE", "HAPPY", "WARNING", "RAIN", "PACKAGE", "ERROR"):
        print("frame", name)
        oled.show_frame(name)
        time.sleep_ms(800)
    print("OLED test done")
