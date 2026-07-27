import time

import config


class LightController:
    """앱 LED_* 명령과 동일한 조명 제어 (색·밝기·예약·타이머).

    GitHub smart_home 검증 로직 + 서보 PWM 충돌 시 reinit 재시도.
    """

    LEVEL_DIM = 30
    LEVEL_MID = 70
    LEVEL_BRIGHT = 100

    def __init__(self, rgb, state_store, logger=None, cfg=None, notification_manager=None, lcd=None):
        self._rgb = rgb
        self._store = state_store
        self._logger = logger
        self._cfg = cfg or config.LIGHT
        self._notify = notification_manager
        self._lcd = lcd
        self._on = False
        self._color = self._cfg.get("default_color", "warm")
        self._level = int(self._cfg.get("default_level", 70))
        self._on_at = ""
        self._off_at = ""
        self._timer_until = None
        self._schedule_stamp = ""
        self._pending_lcd = None
        self._sync_store()

    def _colors(self):
        return self._cfg.get("colors") or {}

    def _rgb_tuple(self, color_id):
        c = self._colors().get(color_id)
        if c is None:
            c = self._colors().get(self._cfg.get("default_color", "warm"), (1, 0.7, 0.2))
        return c

    def _sync_store(self):
        self._store.set_path("devices", "led_on", self._on)
        self._store.set_path("devices", "led_color", self._color)
        self._store.set_path("devices", "led_level", self._level)
        self._store.set_path("devices", "led_on_at", self._on_at)
        self._store.set_path("devices", "led_off_at", self._off_at)
        self._store.set_path("devices", "led_timer_until_ms", self._timer_until)

    def _ensure_rgb(self):
        if self._rgb is None:
            return False
        if self._rgb.is_ok():
            return True
        try:
            if hasattr(self._rgb, "reinit"):
                return bool(self._rgb.reinit())
        except Exception:
            pass
        return False

    def _apply(self, force=False):
        if not self._ensure_rgb():
            return False
        if not force and self._notify is not None and self._notify.is_active():
            return True
        if force and self._notify is not None:
            try:
                self._notify.clear_rgb_hold()
            except Exception:
                pass

        if not self._on:
            try:
                if hasattr(self._rgb, "release_user"):
                    self._rgb.release_user()
            except Exception:
                pass
            ok = self._rgb.off()
            if not ok and self._ensure_rgb():
                ok = self._rgb.off()
            return ok

        r, g, b = self._rgb_tuple(self._color)
        ok = self._rgb.set_rgb(r, g, b, self._level)
        if not ok and self._ensure_rgb():
            ok = self._rgb.set_rgb(r, g, b, self._level)
        return ok

    def _queue_lcd(self, line1, line2=""):
        """BLE 응답이 I2C에 막히지 않도록 LCD는 다음 update에서 표시."""
        self._pending_lcd = (str(line1)[:16], str(line2)[:16])

    def _flush_lcd(self):
        msg = self._pending_lcd
        if not msg:
            return
        self._pending_lcd = None
        line1, line2 = msg
        if self._notify is not None:
            try:
                if self._notify.show_lcd(line1, line2):
                    return
            except Exception:
                pass
        if self._lcd is not None and self._lcd.is_ok():
            try:
                self._lcd.write_lines(line1, line2)
            except Exception:
                pass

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

    def on(self, data=None):
        self._on = True
        ok = self._apply(force=True)
        self._sync_store()
        if not ok:
            return self._fail("LED_ON", "RGB unavailable")
        self._queue_lcd("LIGHT ON")
        return self._ok("LED_ON", "on", {"color": self._color, "level": self._level})

    def off(self, data=None):
        self._on = False
        self._timer_until = None
        ok = self._apply(force=True)
        self._sync_store()
        if not ok:
            return self._fail("LED_OFF", "RGB unavailable")
        self._queue_lcd("LIGHT OFF")
        return self._ok("LED_OFF", "off")

    def toggle(self, data=None):
        if self._on:
            return self.off()
        return self.on()

    def set_level(self, level, command="LED_MID"):
        self._level = int(level)
        if self._level < 0:
            self._level = 0
        if self._level > 100:
            self._level = 100
        self._on = True
        ok = self._apply(force=True)
        self._sync_store()
        if not ok:
            return self._fail(command, "RGB unavailable")
        label = {
            "LED_DIM": "LIGHT DIM",
            "LED_MID": "LIGHT MID",
            "LED_BRIGHT": "LIGHT BRIGHT",
        }.get(command, "LIGHT ON")
        self._queue_lcd(label)
        return self._ok(command, "level %s" % self._level, {"level": self._level})

    def dim(self, data=None):
        return self.set_level(self.LEVEL_DIM, "LED_DIM")

    def mid(self, data=None):
        return self.set_level(self.LEVEL_MID, "LED_MID")

    def bright(self, data=None):
        return self.set_level(self.LEVEL_BRIGHT, "LED_BRIGHT")

    def set_color(self, data=None):
        data = data or {}
        color = data.get("color") or self._cfg.get("default_color", "warm")
        if color not in self._colors():
            return self._fail("LED_COLOR", "unknown color")
        self._color = color
        self._on = True
        ok = self._apply(force=True)
        self._sync_store()
        if not ok:
            return self._fail("LED_COLOR", "RGB unavailable")
        self._queue_lcd("LIGHT COLOR", str(color).upper()[:16])
        return self._ok("LED_COLOR", color, {"color": color})

    def schedule_on(self, data=None):
        data = data or {}
        t = str(data.get("time") or "").strip()
        self._on_at = t
        self._sync_store()
        msg = "schedule on %s" % t if t else "schedule on cleared"
        return self._ok("LED_SCHEDULE_ON", msg, {"time": t})

    def schedule_off(self, data=None):
        data = data or {}
        t = str(data.get("time") or "").strip()
        self._off_at = t
        self._sync_store()
        msg = "schedule off %s" % t if t else "schedule off cleared"
        return self._ok("LED_SCHEDULE_OFF", msg, {"time": t})

    def timer(self, data=None):
        data = data or {}
        minutes = int(data.get("minutes") or 0)
        if minutes <= 0:
            self._timer_until = None
            self._sync_store()
            return self._ok("LED_TIMER", "timer cancelled")
        now_ms = time.ticks_ms()
        self._timer_until = time.ticks_add(now_ms, minutes * 60 * 1000)
        self._on = True
        ok = self._apply(force=True)
        self._sync_store()
        if not ok:
            return self._fail("LED_TIMER", "RGB unavailable")
        self._queue_lcd("LIGHT TIMER")
        return self._ok(
            "LED_TIMER",
            "%s min" % minutes,
            {"minutes": minutes, "until_ms": self._timer_until},
        )

    def _now_hm(self):
        try:
            lt = time.localtime()
            return "%02d:%02d" % (lt[3], lt[4])
        except Exception:
            return None

    def _stamp_minute(self):
        try:
            lt = time.localtime()
            return "%d-%d-%d-%d-%d" % (lt[0], lt[1], lt[2], lt[3], lt[4])
        except Exception:
            return None

    def update(self, now_ms):
        self._flush_lcd()
        if self._store.get_path("devices", "led_restore_pending"):
            self._store.set_path("devices", "led_restore_pending", False)
            self._apply(force=True)
            return
        if self._notify is not None and self._notify.is_active():
            return
        if self._timer_until is not None:
            if time.ticks_diff(now_ms, self._timer_until) >= 0:
                self._on = False
                self._timer_until = None
                self._apply()
                self._sync_store()
                if self._logger:
                    self._logger.info("LIGHT", "timer off")
                return

        hm = self._now_hm()
        stamp = self._stamp_minute()
        if hm is None or stamp is None:
            return
        if self._schedule_stamp == stamp:
            return
        if self._on_at and self._on_at == hm and not self._on:
            self._on = True
            self._schedule_stamp = stamp
            self._apply()
            self._sync_store()
            if self._logger:
                self._logger.info("LIGHT", "schedule on %s" % hm)
            return
        if self._off_at and self._off_at == hm and self._on:
            self._on = False
            self._timer_until = None
            self._schedule_stamp = stamp
            self._apply()
            self._sync_store()
            if self._logger:
                self._logger.info("LIGHT", "schedule off %s" % hm)
