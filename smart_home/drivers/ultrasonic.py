import time

try:
    import machine
    from machine import Pin
except ImportError:
    machine = None
    Pin = None


class Ultrasonic:
    def __init__(
        self,
        trig_pin,
        echo_pin,
        sample_interval_ms=500,
        sample_count=5,
        min_valid_cm=2,
        max_valid_cm=300,
        echo_timeout_us=30000,
        logger=None,
    ):
        self._logger = logger
        self._interval = sample_interval_ms
        self._count = sample_count
        self._min_cm = min_valid_cm
        self._max_cm = max_valid_cm
        self._timeout = echo_timeout_us
        self._samples = []
        self._last_sample_ms = 0
        self._distance = None
        self._median = None
        self._valid = False
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._trig = None
        self._echo = None
        try:
            self._trig = Pin(trig_pin, Pin.OUT)
            self._echo = Pin(echo_pin, Pin.IN)
            self._trig.value(0)
            self._ok = True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("ULTRASONIC", exc)

    def _measure_cm(self):
        self._trig.value(0)
        time.sleep_us(5)
        self._trig.value(1)
        time.sleep_us(10)
        self._trig.value(0)
        pulse = machine.time_pulse_us(self._echo, 1, self._timeout)
        if pulse < 0:
            raise OSError("echo timeout")
        # 음속 약 0.0343 cm/us, 왕복 → /2
        cm = (pulse * 0.0343) / 2.0
        return cm

    def update(self, now_ms):
        if not self._ok:
            return
        if time.ticks_diff(now_ms, self._last_sample_ms) < self._interval:
            return
        self._last_sample_ms = now_ms
        try:
            cm = self._measure_cm()
            if cm < self._min_cm or cm > self._max_cm:
                raise ValueError("out of range %.1f" % cm)
            self._distance = cm
            self._samples.append(cm)
            if len(self._samples) > self._count:
                self._samples.pop(0)
            if self._samples:
                ordered = sorted(self._samples)
                mid = len(ordered) // 2
                if len(ordered) % 2:
                    self._median = ordered[mid]
                else:
                    self._median = (ordered[mid - 1] + ordered[mid]) / 2.0
                self._valid = True
            self._error_count = 0
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            self._valid = False

    def force_sample(self):
        """보정 등 즉시 1회 측정 (interval 무시)."""
        if not self._ok:
            return False
        self._last_sample_ms = 0
        self.update(time.ticks_ms())
        return self._valid

    def get_distance_cm(self):
        return self._distance

    def get_median_cm(self):
        return self._median

    def is_valid(self):
        return self._valid

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
