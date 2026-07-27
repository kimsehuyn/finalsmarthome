import time

try:
    from machine import Pin
except ImportError:
    Pin = None


class PirSensor:
    def __init__(self, pin, warmup_ms=30000, active_high=True, logger=None):
        self._logger = logger
        self._warmup_ms = warmup_ms
        self._active_high = active_high
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._ready = False
        self._motion = False
        self._boot_ms = time.ticks_ms()
        self._pin = None
        try:
            self._pin = Pin(pin, Pin.IN)
            self._ok = True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("PIR", exc)

    def update(self, now_ms):
        if not self._ok:
            return
        try:
            if not self._ready:
                if time.ticks_diff(now_ms, self._boot_ms) >= self._warmup_ms:
                    self._ready = True
                    if self._logger:
                        self._logger.info("PIR", "warmup done")
                else:
                    return
            raw = self._pin.value()
            if self._active_high:
                self._motion = bool(raw)
            else:
                self._motion = not bool(raw)
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1

    def is_motion(self):
        return self._motion if self._ready else False

    def is_ready(self):
        return self._ready

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
