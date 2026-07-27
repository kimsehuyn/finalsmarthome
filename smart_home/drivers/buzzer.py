import time

try:
    from machine import Pin, PWM
except ImportError:
    Pin = None
    PWM = None


class Buzzer:
    def __init__(self, pin, logger=None):
        self._logger = logger
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._pwm = None
        self._stop_at = None
        self._pattern = None
        self._pattern_i = 0
        self._pattern_next = None
        self._pattern_loop = False
        try:
            self._pwm = PWM(Pin(pin), freq=1000, duty=0)
            self._ok = True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("BUZZER", exc)

    def beep(self, freq=1000, duration_ms=100, duty=512, now_ms=None):
        if not self._ok or self._pwm is None:
            return False
        if now_ms is None:
            now_ms = time.ticks_ms()
        try:
            self._pattern = None
            self._pattern_loop = False
            self._pwm.freq(int(freq))
            self._pwm.duty(int(duty))
            self._stop_at = time.ticks_add(now_ms, duration_ms)
            return True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            return False

    def play_pattern(self, notes, now_ms=None, loop=False):
        """notes: list of (freq, duration_ms, duty) — duty optional default 512.
        loop=True이면 패턴 끝에서 다시 처음부터 반복.
        """
        if now_ms is None:
            now_ms = time.ticks_ms()
        self._pattern = notes
        self._pattern_i = 0
        self._pattern_loop = bool(loop)
        self._stop_at = None
        self._start_note(now_ms)

    def _start_note(self, now_ms):
        if self._pattern is None:
            self.off()
            return
        if self._pattern_i >= len(self._pattern):
            if self._pattern_loop and len(self._pattern) > 0:
                self._pattern_i = 0
            else:
                self.off()
                self._pattern = None
                self._pattern_loop = False
                return
        note = self._pattern[self._pattern_i]
        freq = note[0]
        dur = note[1]
        duty = note[2] if len(note) > 2 else 512
        try:
            if freq <= 0:
                self._pwm.duty(0)
            else:
                self._pwm.freq(int(freq))
                self._pwm.duty(int(duty))
            self._pattern_next = time.ticks_add(now_ms, dur)
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            self._pattern = None
            self._pattern_loop = False

    def off(self):
        if self._pwm is not None:
            try:
                self._pwm.duty(0)
            except Exception:
                pass
        self._stop_at = None
        self._pattern = None
        self._pattern_loop = False
        self._pattern_next = None

    def update(self, now_ms):
        if self._pattern is not None:
            if self._pattern_next is not None and time.ticks_diff(now_ms, self._pattern_next) >= 0:
                self._pattern_i += 1
                self._start_note(now_ms)
            return
        if self._stop_at is not None and time.ticks_diff(now_ms, self._stop_at) >= 0:
            self.off()

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
