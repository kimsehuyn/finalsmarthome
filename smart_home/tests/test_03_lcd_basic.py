"""LCD 기본 표시."""
import sys
sys.path.append("lib")
import pins
import config
from drivers.lcd_display import LcdDisplay
from core.logger import Logger

lcd = LcdDisplay(
    pins.PIN_I2C_SDA,
    pins.PIN_I2C_SCL,
    address=config.I2C.get("lcd_address") or 0x27,
    logger=Logger(),
)
if not lcd.is_ok():
    print("LCD not available:", lcd.get_last_error())
else:
    lcd.write_lines("LCD TEST", "HELLO HOME")
    print("LCD OK")
