import time

try:
    from machine import Pin, PWM
except ImportError:
    Pin = None
    PWM = None


class RgbLed:
    """ESP32 PWM RGB LED — GitHub 검증 버전(duty 0–1023) 기준.

    문/창문 서보 limp·wake 후 채널이 깨지면 reinit()으로 PWM 재생성.
    """

    PWM_FREQ = 1000
    DUTY_MAX = 1023

    def __init__(self, pin_r, pin_g, pin_b, active_high=True, logger=None):
        self._logger = logger
        self._active_high = active_high
        self._pin_r = pin_r
        self._pin_g = pin_g
        self._pin_b = pin_b
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._r = self._g = self._b = 0
        self._level = 100
        self._off_at = None
        self._user_owned = False
        self._pwm_r = self._pwm_g = self._pwm_b = None
        self.reinit()

    def _deinit(self):
        for pwm in (self._pwm_r, self._pwm_g, self._pwm_b):
            if pwm is not None:
                try:
                    pwm.deinit()
                except Exception:
                    pass
        self._pwm_r = self._pwm_g = self._pwm_b = None

    def reinit(self):
        """PWM 재생성 (레포와 동일: duty=0 생성자 → .duty() 제어)."""
        self._deinit()
        self._ok = False
        if Pin is None or PWM is None:
            self._last_error = "PWM unavailable"
            return False
        try:
            # 레포와 동일 생성 방식 (MicroPython ESP32에서 동작 확인됨)
            try:
                self._pwm_r = PWM(Pin(self._pin_r), freq=self.PWM_FREQ, duty=0)
                self._pwm_g = PWM(Pin(self._pin_g), freq=self.PWM_FREQ, duty=0)
                self._pwm_b = PWM(Pin(self._pin_b), freq=self.PWM_FREQ, duty=0)
            except TypeError:
                # 일부 포트는 duty= 키워드 미지원
                self._pwm_r = PWM(Pin(self._pin_r), freq=self.PWM_FREQ)
                self._pwm_g = PWM(Pin(self._pin_g), freq=self.PWM_FREQ)
                self._pwm_b = PWM(Pin(self._pin_b), freq=self.PWM_FREQ)
                self._set_duty(0, 0, 0)
            self.off()
            self._ok = True
            self._last_error = None
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            self._deinit()
            if self._logger:
                self._logger.error("RGB", exc)
            return False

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
        if duty < 0:
            duty = 0
        if duty > self.DUTY_MAX:
            duty = self.DUTY_MAX
        return duty

    def _set_one(self, pwm, duty):
        try:
            pwm.duty(duty)
        except AttributeError:
            # 일부 신규 포트: duty_u16만 있음
            pwm.duty_u16(int(duty * 64))
        except TypeError:
            pwm.duty_u16(int(duty * 64))

    def _set_duty(self, r, g, b, level=100):
        self._set_one(self._pwm_r, self._channel_duty(r, level))
        self._set_one(self._pwm_g, self._channel_duty(g, level))
        self._set_one(self._pwm_b, self._channel_duty(b, level))

    def _write(self, r, g, b, level=100):
        if not self._ok:
            return False
        try:
            self._set_duty(r, g, b, level)
            self._r, self._g, self._b = r, g, b
            self._level = level
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            self._ok = False
            return False

    def set_color(self, r, g, b):
        """호환 API: 0/1 → 최대 밝기 on/off. 사용자 조명 ON이면 무시."""
        if self._user_owned:
            return True
        try:
            rr = 1 if r else 0
            gg = 1 if g else 0
            bb = 1 if b else 0
            ok = self._write(rr, gg, bb, 100)
            if not ok and self.reinit():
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
            if not ok and self.reinit():
                ok = self._write(r, g, b, level)
            self._off_at = None
            if ok and (float(r or 0) > 0 or float(g or 0) > 0 or float(b or 0) > 0):
                self._user_owned = True
            return ok
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            try:
                if self.reinit():
                    ok = self._write(r, g, b, level)
                    self._off_at = None
                    if ok and (float(r or 0) > 0 or float(g or 0) > 0 or float(b or 0) > 0):
                        self._user_owned = True
                    return ok
            except Exception:
                pass
            return False

    def claim_user(self):
        self._user_owned = True
        self._off_at = None

    def release_user(self):
        self._user_owned = False
        self._off_at = None

    def off(self):
        try:
            ok = self._write(0, 0, 0, 100)
            if not ok and self.reinit():
                ok = self._write(0, 0, 0, 100)
            self._off_at = None
            return ok
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            return False

    def flash(self, r, g, b, duration_ms, now_ms=None):
        if self._user_owned:
            return True
        if now_ms is None:
            now_ms = time.ticks_ms()
        if not self.set_color(r, g, b):
            return False
        self._off_at = time.ticks_add(now_ms, duration_ms)
        return True

    def update(self, now_ms):
        if self._user_owned:
            self._off_at = None
            return
        if self._off_at is not None and time.ticks_diff(now_ms, self._off_at) >= 0:
            self.off()
            self._off_at = None

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
