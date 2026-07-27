import time

import config

_EVENT_FRAME_MAP = None

_RGB_HOLD_TYPES = frozenset(("PACKAGE_ARRIVED",))
_RAIN_NOTIFY_TYPES = frozenset(("RAIN_DETECTED", "WINDOW_CLOSED_BY_RAIN"))
_PACKAGE_BUZZER_TYPES = frozenset(("PACKAGE_ARRIVED", "PACKAGE_PICKED_UP"))
_ALWAYS_BUZZER_TYPES = frozenset(("PACKAGE_ARRIVED", "PACKAGE_PICKED_UP", "RAIN_DETECTED", "WINDOW_CLOSED_BY_RAIN"))
_DOOR_OPEN_STICKY = frozenset(("DOOR_OPENED", "DOOR_MANUAL_OPEN", "DOOR_OPENING_FAST"))
_DOOR_CLOSE_CLEAR = frozenset(("DOOR_CLOSED", "DOOR_MANUAL_CLOSE", "DOOR_CLOSING_SLOW"))


def _get_event_frame_map():
    """OLED 비활성 시 oled_bitmaps(~50KB) 로드하지 않음 — MemoryError 방지."""
    global _EVENT_FRAME_MAP
    if _EVENT_FRAME_MAP is not None:
        return _EVENT_FRAME_MAP
    if config.FEATURES.get("oled"):
        try:
            from assets.oled_frames import EVENT_FRAME_MAP

            _EVENT_FRAME_MAP = EVENT_FRAME_MAP
        except Exception:
            _EVENT_FRAME_MAP = {}
    else:
        _EVENT_FRAME_MAP = {}
    return _EVENT_FRAME_MAP


class NotificationManager:
    """이벤트 → 우선순위 알림 큐. OLED/LCD/RGB/부저에 전달."""

    LCD_LINES = {
        "PASSWORD_ACCEPTED": ("ACCESS GRANTED", "WELCOME HOME"),
        "PASSWORD_REJECTED": ("ACCESS DENIED", "TRY AGAIN"),
        "DOOR_LOCKOUT": ("LOCKED OUT", "WAIT 10 SEC"),
        "DOOR_PAUSED_BY_MOTION": ("MOTION DETECTED", "DOOR PAUSED"),
        "DOOR_CLOSING_RESUMED": ("DOOR CLOSING", ""),
        "DOOR_OPENED": ("DOOR OPEN", "WELCOME"),
        "DOOR_MANUAL_OPEN": ("DOOR OPEN", ""),
        "DOOR_OPENING_FAST": ("DOOR OPENING", ""),
        "DOOR_CLOSING_SLOW": ("DOOR CLOSING", ""),
        "DOOR_MANUAL_CLOSE": ("DOOR CLOSING", ""),
        "DOOR_CLOSED": ("DOOR CLOSED", ""),
        "RAIN_DETECTED": ("RAIN DETECTED", "CLOSING WINDOW"),
        "WINDOW_CLOSED_BY_RAIN": ("RAIN DETECTED", "WINDOW CLOSED"),
        "WINDOW_MANUAL_OPEN": ("WINDOW OPEN", ""),
        "WINDOW_MANUAL_CLOSE": ("WINDOW CLOSED", ""),
        "PACKAGE_ARRIVED": ("PACKAGE ARRIVED", "PLEASE CHECK"),
        "PACKAGE_PICKED_UP": ("PICKED UP", "ALL CLEAR"),
        "DEVICE_ERROR": ("DEVICE ERROR", "CHECK LOG"),
        "DOOR_ERROR": ("DOOR ERROR", "CHECK SERVO"),
        "RAIN_SENSOR_ERROR": ("RAIN ERROR", "CHECK SENSOR"),
        "PACKAGE_SENSOR_ERROR": ("PACKAGE ERROR", "CHECK SONAR"),
        "SYSTEM_READY": ("SMART HOME", "READY"),
    }

    def __init__(
        self,
        event_queue,
        state_store,
        oled=None,
        lcd=None,
        rgb=None,
        buzzer=None,
        logger=None,
    ):
        self._eq = event_queue
        self._store = state_store
        self._oled = oled
        self._lcd = lcd
        self._rgb = rgb
        self._buzzer = buzzer
        self._logger = logger
        self._pending = []
        self._active = None
        self._active_until = None
        self._hold_ms = config.OLED["notification_hold_ms"]
        self._rgb_hold = False
        self._rgb_hold_color = (0, 1, 0)
        self._oled_sticky = None

    def is_active(self):
        return self._active is not None

    def clear_rgb_hold(self):
        """앱 LED 명령이 알림 RGB(파란/초록 hold)를 덮어쓸 때 사용."""
        self._rgb_hold = False
        if self._rgb is not None and self._rgb.is_ok():
            try:
                self._rgb._off_at = None
            except Exception:
                pass

    def push_from_event(self, event):
        etype = event.get("type")
        frame_map = _get_event_frame_map() if self._oled else {}
        if etype not in frame_map and etype not in self.LCD_LINES:
            return
        priority = event.get("priority", config.EVENT_PRIORITY.get(etype, 0))
        note = {
            "type": etype,
            "priority": priority,
            "frame": frame_map.get(etype),
            "lcd": self.LCD_LINES.get(etype),
            "timestamp": event.get("timestamp"),
        }
        if self._active and priority > self._active["priority"]:
            self._pending.insert(0, self._active)
            self._activate(note, event.get("timestamp") or time.ticks_ms())
            return
        self._pending.append(note)
        self._pending.sort(key=lambda n: -n["priority"])

    def _should_override_led(self, etype):
        return (
            etype in _RGB_HOLD_TYPES
            or etype in _RAIN_NOTIFY_TYPES
            or etype == "PACKAGE_PICKED_UP"
        )

    def _show_sticky_or_idle(self):
        if self._oled is None or not self._oled.is_ok():
            return
        self._oled.stop_animation()
        if self._oled_sticky:
            self._oled.show_frame_if_changed(self._oled_sticky)
            self._store.set_path("devices", "oled_frame", self._oled_sticky)
        else:
            frame = config.OLED["default_frame"]
            self._oled.show_frame_if_changed(frame)
            self._store.set_path("devices", "oled_frame", frame)

    def _activate(self, note, now_ms):
        self._active = note
        hold = self._hold_ms
        etype = note["type"]
        if etype == "PASSWORD_ACCEPTED":
            hold = config.OLED["welcome_hold_ms"] + 4 * config.OLED["welcome_frame_interval_ms"]
        elif etype in ("PACKAGE_ARRIVED", "PACKAGE_PICKED_UP"):
            hold = config.OLED.get("package_notification_hold_ms", 4000)
        elif etype in _RAIN_NOTIFY_TYPES:
            hold = config.OLED.get("rain_notification_hold_ms", 3000)
        self._active_until = time.ticks_add(now_ms, hold)

        if etype in _DOOR_OPEN_STICKY:
            self._oled_sticky = "HAPPY"
        elif etype in _DOOR_CLOSE_CLEAR:
            self._oled_sticky = None

        frame = note.get("frame")
        if self._oled and self._oled.is_ok() and frame:
            if frame == "WELCOME":
                self._oled.start_animation(
                    "WELCOME",
                    config.OLED["welcome_frame_interval_ms"],
                    loop=False,
                )
            else:
                self._oled.show_frame_if_changed(frame)
            self._store.set_path("devices", "oled_frame", frame)

        if self._lcd and self._lcd.is_ok() and note.get("lcd"):
            self._lcd.write_lines(note["lcd"][0], note["lcd"][1])

        if self._rgb and self._rgb.is_ok():
            led_on = self._store.get_path("devices", "led_on")
            if self._should_override_led(etype) or not led_on:
                self._apply_rgb(etype, now_ms)

        if self._buzzer and self._buzzer.is_ok():
            # 택배·비 알림은 알람 ON 중이어도 항상 재생
            if etype in _ALWAYS_BUZZER_TYPES or not self._store.get_path("devices", "alarm_on"):
                self._apply_buzzer(etype, now_ms)

    def _apply_rgb(self, etype, now_ms):
        if etype in ("DEVICE_ERROR", "DOOR_ERROR", "RAIN_SENSOR_ERROR", "PACKAGE_SENSOR_ERROR"):
            self._rgb.flash(1, 0, 0, 500, now_ms)
            self._rgb_hold = False
        elif etype == "DOOR_LOCKOUT":
            self._rgb.set_color(1, 0, 0)
            self._rgb_hold = False
        elif etype in _RAIN_NOTIFY_TYPES:
            self._rgb.set_color(0, 0, 1)
            self._rgb._off_at = None
            self._rgb_hold = True
            self._rgb_hold_color = (0, 0, 1)
        elif etype == "PASSWORD_ACCEPTED":
            self._rgb.flash(0, 1, 0, 400, now_ms)
            self._rgb_hold = False
        elif etype in _RGB_HOLD_TYPES:
            self._rgb.set_color(0, 1, 0)
            self._rgb._off_at = None
            self._rgb_hold = True
            self._rgb_hold_color = (0, 1, 0)
        elif etype == "PACKAGE_PICKED_UP":
            self._rgb.off()
            self._rgb_hold = False
        elif etype == "DOOR_PAUSED_BY_MOTION":
            self._rgb.set_color(1, 1, 0)
            self._rgb_hold = False

    def _apply_buzzer(self, etype, now_ms):
        if etype == "PASSWORD_ACCEPTED":
            self._buzzer.play_pattern([(784, 80), (988, 120)], now_ms)
        elif etype == "PASSWORD_REJECTED":
            self._buzzer.beep(200, 200, now_ms=now_ms)
        elif etype == "DOOR_LOCKOUT":
            self._buzzer.play_pattern([(200, 150), (0, 80), (200, 150)], now_ms)
        elif etype in _RAIN_NOTIFY_TYPES:
            self._buzzer.beep(800, 50, now_ms=now_ms)
        elif etype == "PACKAGE_ARRIVED":
            self._buzzer.play_pattern([(523, 80), (659, 80), (784, 120)], now_ms)
        elif etype == "PACKAGE_PICKED_UP":
            self._buzzer.beep(880, 100, now_ms=now_ms)

    def _restore_rgb(self):
        self._rgb_hold = False
        if self._rgb is None or not self._rgb.is_ok():
            return
        if self._store.get_path("devices", "led_on"):
            self._store.set_path("devices", "led_restore_pending", True)
            self._rgb._off_at = None
        else:
            self._rgb.off()

    def update(self, now_ms):
        if self._active is None:
            if self._pending:
                self._activate(self._pending.pop(0), now_ms)
            return

        if self._rgb_hold and self._rgb and self._rgb.is_ok():
            r, g, b = self._rgb_hold_color
            self._rgb.set_color(r, g, b)
            self._rgb._off_at = None

        if time.ticks_diff(now_ms, self._active_until) >= 0:
            self._active = None
            if self._pending:
                self._activate(self._pending.pop(0), now_ms)
            else:
                self._show_sticky_or_idle()
                self._restore_rgb()
