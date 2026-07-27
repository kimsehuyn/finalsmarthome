import time

try:
    from machine import Pin, PWM
except ImportError:
    Pin = None
    PWM = None


class Servo:
    def __init__(
        self,
        pin,
        frequency_hz=50,
        min_angle=0,
        max_angle=180,
        min_pulse_us=500,
        max_pulse_us=2500,
        initial_angle=None,
        logger=None,
    ):
        self._logger = logger
        self._pin = pin
        self._min_angle = min_angle
        self._max_angle = max_angle
        self._min_pulse_us = min_pulse_us
        self._max_pulse_us = max_pulse_us
        self._freq = frequency_hz
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._pwm = None
        self._limp = False
        self._paused = False
        self._moving = False
        self._step = 1
        self._interval_ms = 20
        self._last_step_ms = 0
        self._current = min_angle if initial_angle is None else self._clamp(initial_angle)
        self._target = self._current
        try:
            self._pwm = PWM(Pin(pin), freq=frequency_hz)
            self._apply_angle(self._current)
            self._ok = True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("SERVO", exc)

    def _clamp(self, angle):
        if angle < self._min_angle:
            return self._min_angle
        if angle > self._max_angle:
            return self._max_angle
        return angle

    def _angle_to_duty(self, angle):
        # ESP32 MicroPython duty_ns or duty_u16
        span = self._max_angle - self._min_angle
        if span <= 0:
            pulse = self._min_pulse_us
        else:
            ratio = (angle - self._min_angle) / float(span)
            pulse = self._min_pulse_us + ratio * (self._max_pulse_us - self._min_pulse_us)
        period_us = 1000000.0 / self._freq
        duty16 = int(pulse / period_us * 65535)
        if duty16 < 0:
            duty16 = 0
        if duty16 > 65535:
            duty16 = 65535
        return duty16

    def _apply_angle(self, angle):
        if self._pwm is None:
            return
        duty = self._angle_to_duty(angle)
        try:
            self._pwm.duty_u16(duty)
        except AttributeError:
            # fallback 10-bit duty
            duty10 = int(duty / 64)
            self._pwm.duty(duty10)

    def set_angle(self, angle):
        angle = self._clamp(angle)
        try:
            self._current = angle
            self._target = angle
            self._moving = False
            if self._limp:
                self.wake()
            else:
                self._apply_angle(angle)
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            return False

    def move_to(self, angle, step=1, interval_ms=20):
        if self._limp:
            self.wake()
        angle = self._clamp(angle)
        self._target = angle
        self._step = abs(step) if step else 1
        self._interval_ms = interval_ms if interval_ms > 0 else 1
        self._paused = False
        if abs(self._target - self._current) < 0.01:
            self._moving = False
            return True
        self._moving = True
        self._last_step_ms = time.ticks_ms()
        return True

    def go_limp(self):
        """PWM off — 기계 결합 시 상대 서보가 움직일 수 있도록 힘 빼기."""
        self._moving = False
        self._paused = False
        self._target = self._current
        if self._pwm is not None:
            try:
                self._pwm.deinit()
            except Exception:
                pass
            self._pwm = None
        self._limp = True
        return True

    def wake(self):
        """go_limp() 후 PWM 재개, 저장된 각도로 복원."""
        if not self._limp and self._pwm is not None:
            return True
        if Pin is None or PWM is None:
            return False
        try:
            self._pwm = PWM(Pin(self._pin), freq=self._freq)
            self._apply_angle(self._current)
            self._limp = False
            self._ok = True
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("SERVO", exc)
            return False

    def is_limp(self):
        return self._limp

    def update(self, now_ms):
        if not self._ok or self._limp or self._paused or not self._moving:
            return
        if time.ticks_diff(now_ms, self._last_step_ms) < self._interval_ms:
            return
        self._last_step_ms = now_ms
        diff = self._target - self._current
        if abs(diff) <= self._step:
            self._current = self._target
            self._moving = False
        elif diff > 0:
            self._current += self._step
        else:
            self._current -= self._step
        try:
            self._apply_angle(self._current)
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            self._moving = False

    def pause(self):
        self._paused = True

    def resume(self):
        self._paused = False
        if abs(self._target - self._current) >= 0.01:
            self._moving = True
            self._last_step_ms = time.ticks_ms()

    def is_paused(self):
        return self._paused

    def is_moving(self):
        return self._moving and not self._paused

    def get_current_angle(self):
        return self._current

    def get_target_angle(self):
        return self._target

    def stop(self):
        self._moving = False
        self._target = self._current

    def deinit(self):
        if self._pwm is not None:
            try:
                self._pwm.deinit()
            except Exception:
                pass
            self._pwm = None
        self._limp = False
        self._ok = False

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
