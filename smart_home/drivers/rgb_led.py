import time

try:
    from machine import Pin, PWM
except ImportError:
    Pin = None
    PWM = None


class RgbLed:
    """ESP32 PWM RGB LED. duty 0–1023, level 0–100으로 밝기 조절."""

    PWM_FREQ = 1000
    DUTY_MAX = 1023

    def __init__(self, pin_r, pin_g, pin_b, active_high=True, logger=None):
        self._logger = logger
        self._active_high = active_high
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._r = self._g = self._b = 0
        self._level = 100
        self._off_at = None
        self._pwm_r = self._pwm_g = self._pwm_b = None
        try:
            self._pwm_r = PWM(Pin(pin_r), freq=self.PWM_FREQ, duty=0)
            self._pwm_g = PWM(Pin(pin_g), freq=self.PWM_FREQ, duty=0)
            self._pwm_b = PWM(Pin(pin_b), freq=self.PWM_FREQ, duty=0)
            self.off()
            self._ok = True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("RGB", exc)

    def _channel_duty(self, value, level):
        """value: 0–1 또는 0–255. level: 0–100 → duty 0–1023."""
        if value is None:
            value = 0
        v = float(value)
        if v > 1.0:
            v = v / 255.0
        if v < 0:
            v = 0.0
        if v > 1.0:
            v = 1.0
        lv = int(level) if level is not None else 100
        if lv < 0:
            lv = 0
        if lv > 100:
            lv = 100
        duty = int(self.DUTY_MAX * v * (lv / 100.0))
        if not self._active_high:
            duty = self.DUTY_MAX - duty
        return duty

    def _write(self, r, g, b, level=100):
        if not self._ok:
            return False
        try:
            self._pwm_r.duty(self._channel_duty(r, level))
            self._pwm_g.duty(self._channel_duty(g, level))
            self._pwm_b.duty(self._channel_duty(b, level))
            self._r, self._g, self._b = r, g, b
            self._level = level
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            return False

    def set_color(self, r, g, b):
        """호환 API: 0/1 (또는 truthy) → 최대 밝기 on/off."""
        try:
            rr = 1 if r else 0
            gg = 1 if g else 0
            bb = 1 if b else 0
            ok = self._write(rr, gg, bb, 100)
            self._off_at = None
            return ok
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            return False

    def set_rgb(self, r, g, b, level=100):
        """색(0–1 또는 0–255) + 밝기 level(0–100)."""
        try:
            ok = self._write(r, g, b, level)
            self._off_at = None
            return ok
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            return False

    def off(self):
        return self.set_color(0, 0, 0)

    def flash(self, r, g, b, duration_ms, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        if not self.set_color(r, g, b):
            return False
        self._off_at = time.ticks_add(now_ms, duration_ms)
        return True

    def update(self, now_ms):
        if self._off_at is not None and time.ticks_diff(now_ms, self._off_at) >= 0:
            self.off()
            self._off_at = None

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
