try:
    from machine import SoftI2C, Pin
except ImportError:
    SoftI2C = None
    Pin = None

import sys


class LcdDisplay:
    def __init__(self, sda, scl, address=0x27, rows=2, cols=16, freq=400000, logger=None):
        self._logger = logger
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._lcd = None
        self._address = address
        self._rows = rows
        self._cols = cols
        try:
            if SoftI2C is None:
                raise RuntimeError("machine.SoftI2C unavailable")
            if "/lib" not in sys.path and "lib" not in sys.path:
                try:
                    sys.path.append("lib")
                except Exception:
                    pass
            from i2c_lcd import I2cLcd

            i2c = SoftI2C(sda=Pin(sda), scl=Pin(scl), freq=freq)
            self._lcd = I2cLcd(i2c, address, rows, cols)
            self._lcd.clear()
            self._ok = True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("LCD", exc)

    def clear(self):
        if not self._ok:
            return False
        try:
            self._lcd.clear()
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            return False

    def write_lines(self, line1="", line2=""):
        if not self._ok:
            return False
        try:
            self._lcd.clear()
            self._lcd.move_to(0, 0)
            self._lcd.putstr(str(line1)[: self._cols])
            if self._rows > 1:
                self._lcd.move_to(0, 1)
                self._lcd.putstr(str(line2)[: self._cols])
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            self._ok = False
            return False

    def backlight_on(self):
        if self._ok:
            try:
                self._lcd.backlight_on()
            except Exception:
                pass

    def backlight_off(self):
        if self._ok:
            try:
                self._lcd.backlight_off()
            except Exception:
                pass

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
