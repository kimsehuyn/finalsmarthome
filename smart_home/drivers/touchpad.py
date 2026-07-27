import time

try:
    from machine import Pin
except ImportError:
    Pin = None


class Touchpad:
    """4채널 터치패널 → 숫자 1~4. 상승 에지 + 디바운스 + 릴리즈 + 쿨다운."""

    def __init__(
        self,
        pins,
        debounce_ms=600,
        active_high=True,
        pull_down=True,
        cooldown_ms=900,
        boot_ignore_ms=2000,
        release_ms=200,
        global_cooldown_ms=350,
        logger=None,
    ):
        self._logger = logger
        self._debounce_ms = debounce_ms
        self._active_high = active_high
        self._cooldown_ms = cooldown_ms
        self._boot_ignore_ms = boot_ignore_ms
        self._release_ms = release_ms
        self._global_cooldown_ms = global_cooldown_ms
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._pins = []
        self._last = []
        self._stable = []
        self._changed_at = []
        self._cool_until = []
        self._low_since = []
        self._pending = []
        self._started_at = time.ticks_ms()
        self._global_cool_until = 0
        try:
            for p in pins:
                if pull_down and active_high:
                    # 미눌림=LOW 안정화 (ESP32 내부 pull-down)
                    pin = Pin(p, Pin.IN, Pin.PULL_DOWN)
                elif (not active_high) and (not pull_down):
                    pin = Pin(p, Pin.IN, Pin.PULL_UP)
                else:
                    pin = Pin(p, Pin.IN)
                val = self._read(pin)
                now = time.ticks_ms()
                self._pins.append(pin)
                self._last.append(val)
                self._stable.append(val)
                self._changed_at.append(now)
                self._cool_until.append(0)
                # 이미 LOW면 릴리즈 타이머 시작, HIGH면 미충족
                self._low_since.append(now if val == 0 else None)
            self._ok = True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("TOUCH", exc)

    def _read(self, pin):
        v = pin.value()
        if self._active_high:
            return 1 if v else 0
        return 0 if v else 1

    def _boot_ignoring(self, now_ms):
        return time.ticks_diff(now_ms, self._started_at) < self._boot_ignore_ms

    def update(self, now_ms):
        if not self._ok:
            return
        try:
            boot_ignore = self._boot_ignoring(now_ms)
            for i, pin in enumerate(self._pins):
                val = self._read(pin)
                if val != self._last[i]:
                    self._last[i] = val
                    self._changed_at[i] = now_ms
                elif val != self._stable[i]:
                    if time.ticks_diff(now_ms, self._changed_at[i]) >= self._debounce_ms:
                        prev = self._stable[i]
                        self._stable[i] = val
                        if val == 0:
                            self._low_since[i] = now_ms
                        elif prev == 0 and val == 1:
                            # 눌림(0→1): 부팅 무시 / 릴리즈 / 쿨다운 검사
                            if boot_ignore:
                                self._low_since[i] = None
                                continue
                            low_at = self._low_since[i]
                            released = (
                                low_at is not None
                                and time.ticks_diff(now_ms, low_at) >= self._release_ms
                            )
                            key_ok = time.ticks_diff(now_ms, self._cool_until[i]) >= 0
                            global_ok = time.ticks_diff(now_ms, self._global_cool_until) >= 0
                            if released and key_ok and global_ok:
                                self._pending.append(i + 1)
                                self._cool_until[i] = time.ticks_add(
                                    now_ms, self._cooldown_ms
                                )
                                self._global_cool_until = time.ticks_add(
                                    now_ms, self._global_cooldown_ms
                                )
                            self._low_since[i] = None
                else:
                    # 안정 LOW면 릴리즈 시각 유지/갱신
                    if val == 0 and self._low_since[i] is None:
                        self._low_since[i] = now_ms
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1

    def pop_digit(self):
        if not self._pending:
            return None
        return self._pending.pop(0)

    def has_digit(self):
        return len(self._pending) > 0

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
