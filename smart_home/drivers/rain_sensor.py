import time

try:
    from machine import ADC, Pin
except ImportError:
    ADC = None
    Pin = None


class RainSensor:
    def __init__(
        self,
        pin,
        sample_interval_ms=200,
        sample_count=5,
        wet_threshold=1800,
        wet_when_lower=True,
        wet_detect_mode="average",
        logger=None,
    ):
        self._logger = logger
        self._interval = sample_interval_ms
        self._count = max(1, int(sample_count))
        self._threshold = wet_threshold
        self._wet_when_lower = wet_when_lower
        self._detect_mode = wet_detect_mode or "average"
        self._samples = []
        self._last_sample_ms = 0
        self._raw = None
        self._average = None
        self._wet = False
        self._valid = False
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._adc = None
        try:
            self._adc = ADC(Pin(pin))
            try:
                self._adc.atten(ADC.ATTN_11DB)
            except Exception:
                pass
            try:
                self._adc.width(ADC.WIDTH_12BIT)
            except Exception:
                pass
            self._ok = True
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("RAIN_SENSOR", exc)

    def update(self, now_ms):
        if not self._ok:
            return
        if time.ticks_diff(now_ms, self._last_sample_ms) < self._interval:
            return
        self._last_sample_ms = now_ms
        try:
            raw = self._adc.read()
            self._raw = raw
            self._samples.append(raw)
            if len(self._samples) > self._count:
                self._samples.pop(0)
            ref = self._wet_reference()
            if ref is not None:
                self._average = sum(self._samples) // len(self._samples)
                if self._wet_when_lower:
                    self._wet = ref < self._threshold
                else:
                    self._wet = ref > self._threshold
                self._valid = True
            self._error_count = 0
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            self._valid = False

    def _wet_reference(self):
        if not self._samples:
            return None
        mode = self._detect_mode
        # instant: 이번 샘플만 — 한 방울 스파이크 즉시 포착
        if mode == "instant":
            return self._raw
        # min: 최근 샘플 중 최솟값 (1개여도 OK)
        if mode == "min":
            return min(self._samples)
        # average: sample_count 채운 뒤
        if len(self._samples) >= self._count:
            return sum(self._samples) // len(self._samples)
        return None

    def get_raw(self):
        return self._raw

    def get_average(self):
        return self._average

    def is_wet(self):
        return self._wet

    def is_valid(self):
        return self._valid

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
