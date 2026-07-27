import time

import config


class AlarmController:
    """앱 ALARM_* 명령과 동일한 부저 알람 제어."""

    def __init__(self, buzzer, state_store, logger=None, cfg=None):
        self._buzzer = buzzer
        self._store = state_store
        self._logger = logger
        self._cfg = cfg or config.ALARM
        self._on = False
        self._armed = True
        self._timer_until = None
        self._sync_store()

    def _pattern(self):
        return self._cfg.get("ring_pattern") or [(880, 200), (0, 100), (880, 200), (0, 400)]

    def _sync_store(self):
        self._store.set_path("devices", "alarm_on", self._on)
        self._store.set_path("devices", "alarm_armed", self._armed)
        self._store.set_path("devices", "alarm_timer_until_ms", self._timer_until)

    def _ok(self, command, message, data=None):
        return {
            "success": True,
            "command": command,
            "message": message,
            "data": data or {},
        }

    def _fail(self, command, message):
        return {
            "success": False,
            "command": command,
            "message": message,
            "data": {},
        }

    def _start_ring(self, now_ms=None):
        if self._buzzer is None or not self._buzzer.is_ok():
            return False
        if now_ms is None:
            now_ms = time.ticks_ms()
        self._buzzer.play_pattern(self._pattern(), now_ms=now_ms, loop=True)
        self._on = True
        self._armed = True
        self._timer_until = None
        self._sync_store()
        return True

    def _stop_ring(self):
        if self._buzzer is not None and self._buzzer.is_ok():
            self._buzzer.off()
        self._on = False
        self._sync_store()

    def arm(self, data=None):
        self._armed = True
        self._on = False
        if self._buzzer is not None and self._buzzer.is_ok():
            self._buzzer.off()
        self._sync_store()
        return self._ok("ALARM_ARM", "armed")

    def disarm(self, data=None):
        self._armed = False
        self._on = False
        self._timer_until = None
        if self._buzzer is not None and self._buzzer.is_ok():
            self._buzzer.off()
        self._sync_store()
        return self._ok("ALARM_DISARM", "disarmed")

    def trigger(self, data=None):
        if not self._start_ring():
            return self._fail("ALARM_TRIGGER", "buzzer unavailable")
        return self._ok("ALARM_TRIGGER", "ringing")

    def stop(self, data=None):
        self._stop_ring()
        return self._ok("ALARM_STOP", "stopped")

    def mute(self, data=None):
        self._timer_until = None
        self._stop_ring()
        return self._ok("ALARM_MUTE", "muted")

    def beep(self, data=None):
        if self._buzzer is None or not self._buzzer.is_ok():
            return self._fail("ALARM_BEEP", "buzzer unavailable")
        freq = int(self._cfg.get("beep_freq", 1000))
        dur = int(self._cfg.get("beep_ms", 120))
        self._buzzer.beep(freq, dur, now_ms=time.ticks_ms())
        return self._ok("ALARM_BEEP", "beep")

    def timer(self, data=None):
        data = data or {}
        minutes = int(data.get("minutes") or 0)
        if minutes <= 0:
            self._timer_until = None
            self._sync_store()
            return self._ok("ALARM_TIMER", "timer cancelled")
        now_ms = time.ticks_ms()
        self._timer_until = time.ticks_add(now_ms, minutes * 60 * 1000)
        self._on = False
        self._armed = True
        if self._buzzer is not None and self._buzzer.is_ok():
            self._buzzer.off()
        self._sync_store()
        return self._ok(
            "ALARM_TIMER",
            "%s min" % minutes,
            {"minutes": minutes, "until_ms": self._timer_until},
        )

    def update(self, now_ms):
        if self._timer_until is None:
            return
        if time.ticks_diff(now_ms, self._timer_until) >= 0:
            self._timer_until = None
            if self._start_ring(now_ms):
                if self._logger:
                    self._logger.info("ALARM", "timer ring")
            else:
                self._sync_store()
                if self._logger:
                    self._logger.error("ALARM", "timer fire failed")
