"""I2C 스캔. 재조립 Step 6."""
from machine import SoftI2C, Pin
import pins
import config

print("=== STEP6a I2C SCAN SDA=%s SCL=%s ===" % (pins.PIN_I2C_SDA, pins.PIN_I2C_SCL))
i2c = SoftI2C(sda=Pin(pins.PIN_I2C_SDA), scl=Pin(pins.PIN_I2C_SCL), freq=config.I2C["freq"])
found = i2c.scan()
print("I2C devices:", [hex(a) for a in found])
if 0x27 in found or 0x3F in found:
    print("LCD candidate found")
if 0x3C in found or 0x3D in found:
    print("OLED candidate found")
if not found:
    print("WARNING: no I2C devices — check wiring")
    print("STEP6a FAIL")
else:
    print("STEP6a PASS")
