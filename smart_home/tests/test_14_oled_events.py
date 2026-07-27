"""OLED 이벤트 프레임 순환."""
import sys
sys.path.append("lib")
import time
from drivers.oled_display import OLEDDisplay
from assets.oled_frames import EVENT_FRAME_MAP, WELCOME_FRAMES
import pins
import config
from core.logger import Logger

oled = OLEDDisplay(pins.PIN_I2C_SDA, pins.PIN_I2C_SCL, logger=Logger())
if not oled.is_ok():
    print("OLED unavailable:", oled.get_last_error())
else:
    for ev, frame in EVENT_FRAME_MAP.items():
        print(ev, "->", frame)
        if frame == "WELCOME":
            oled.start_animation("WELCOME", 250, loop=False)
            for _ in range(20):
                oled.update(time.ticks_ms())
                time.sleep_ms(50)
        else:
            oled.show_frame(frame)
            time.sleep_ms(700)
    print("welcome frames", WELCOME_FRAMES)
    print("oled events done")
