import time

import config


class SmartDoor:
    STATES = (
        "DISABLED",
        "LOCKED",
        "INPUT",
        "CHECKING",
        "OPENING_FAST",
        "OPEN",
        "CLOSING_SLOW",
        "PAUSED_BY_MOTION",
        "LOCKOUT",
        "ERROR",
    )

    def __init__(
        self,
        servo,
        touchpad,
        pir,
        event_queue,
        state_store,
        logger=None,
        cfg=None,
        lcd=None,
    ):
        self._servo = servo
        self._touchpad = touchpad
        self._pir = pir
        self._eq = event_queue
        self._store = state_store
        self._logger = logger
        self._lcd = lcd
        self._cfg = cfg or config.DOOR
        self._password = list(self._cfg["password"])
        self._buffer = []
        self._failures = 0
        self._state = "LOCKED"
        self._input_started = None
        self._open_since = None
        self._lockout_until = None
        self._motion_clear_since = None
        self._enabled = True
        # 문↔창문 기계 결합 시 상대 서보 limp hold
        self._window_partner = None
        self._hold_count = 0
        self._window_held = False
        # 웹/수동 열기: True → 자동 닫힘 안 함 / 비밀번호: False → 4초 후 닫힘
        self._stay_open = False

        if servo is not None and servo.is_ok():
            servo.set_angle(self._cfg["door_closed_angle"])
        self._set_state("LOCKED", time.ticks_ms())

    def bind_rain_window(self, window_partner):
        """RainWindow 또는 WindowServoController 연결."""
        self._window_partner = window_partner

    def bind_window_partner(self, window_partner):
        self._window_partner = window_partner

    def hold_current(self):
        """창문이 움직일 때 문 서보 PWM off (힘 빼기)."""
        if self._servo is None or not self._servo.is_ok():
            return
        self._hold_count += 1
        if self._hold_count == 1:
            self._servo.go_limp()

    def release_hold(self):
        if self._hold_count <= 0:
            return
        self._hold_count -= 1
        if self._hold_count > 0:
            return
        if self._servo is not None:
            self._servo.wake()

    def _force_door_wake(self):
        """창문 hold로 남은 limp를 무시하고 문 서보 PWM 재개."""
        self._hold_count = 0
        if self._servo is not None:
            self._servo.wake()

    def _ensure_window_limp(self):
        """문 이동 시작부터 LOCKED까지 창문을 limp로 유지 (중복 hold 방지)."""
        if self._window_held:
            return
        if self._window_partner is not None:
            self._window_partner.hold_current()
            self._window_held = True
            if self._logger:
                self._logger.info("DOOR", "window limp ON")

    def _ensure_window_wake(self):
        if not self._window_held:
            return
        if self._window_partner is not None:
            self._window_partner.release_hold()
        self._window_held = False
        if self._logger:
            self._logger.info("DOOR", "window limp OFF")

    def _hold_window(self):
        self._ensure_window_limp()

    def _release_window(self):
        self._ensure_window_wake()

    def _prio(self, event_type):
        return config.EVENT_PRIORITY.get(event_type, 0)

    def _push(self, event_type, now_ms, data=None):
        self._eq.push(
            {
                "type": event_type,
                "source": "smart_door",
                "timestamp": now_ms,
                "data": data or {},
                "priority": self._prio(event_type),
            }
        )
        self._lcd_for_event(event_type)

    def _lcd_for_event(self, event_type):
        if self._lcd is None or not self._lcd.is_ok():
            return
        msg = {
            "DOOR_OPENED": ("DOOR OPEN", ""),
            "DOOR_MANUAL_OPEN": ("DOOR OPEN", ""),
            "DOOR_OPENING_FAST": ("DOOR OPEN", ""),
            "DOOR_CLOSED": ("DOOR CLOSE", ""),
            "DOOR_MANUAL_CLOSE": ("DOOR CLOSE", ""),
            "DOOR_CLOSING_SLOW": ("DOOR CLOSE", ""),
            "DOOR_CLOSING_RESUMED": ("DOOR CLOSE", ""),
            "PASSWORD_ACCEPTED": ("DOOR OPEN", "ACCESS OK"),
            "PASSWORD_REJECTED": ("WRONG CODE", "TRY AGAIN"),
            "PASSWORD_INPUT_STARTED": ("ENTER CODE", ""),
            "DOOR_LOCKOUT": ("LOCKED OUT", "WAIT"),
        }.get(event_type)
        if not msg:
            return
        try:
            self._lcd.write_lines(msg[0], msg[1])
        except Exception:
            pass

    def _set_state(self, new_state, now_ms):
        if self._state == new_state:
            return
        prev = self._state
        self._state = new_state
        if self._logger:
            self._logger.info("DOOR", "%s -> %s" % (prev, new_state))
        self._store.set_path("devices", "door", new_state)
        self._push(
            "STATE_CHANGED",
            now_ms,
            {"previous": prev, "current": new_state},
        )

    def enable(self):
        self._enabled = True
        if self._state == "DISABLED":
            self._set_state("LOCKED", time.ticks_ms())

    def disable(self):
        self._enabled = False
        self._set_state("DISABLED", time.ticks_ms())

    def update(self, now_ms):
        if not self._enabled:
            return
        try:
            self._update_inner(now_ms)
        except Exception as exc:
            if self._logger:
                self._logger.error("DOOR", exc)
            self._ensure_window_wake()
            self._set_state("ERROR", now_ms)
            self._push("DOOR_ERROR", now_ms, {"error": str(exc)})

        if self._servo is not None:
            self._store.set_path("devices", "door_angle", self._servo.get_current_angle())
            self._store.set_path("devices", "door_target_angle", self._servo.get_target_angle())
        self._store.set_path("security", "door_failed_attempts", self._failures)
        self._store.set_path("security", "door_lockout", self._state == "LOCKOUT")
        self._store.set_path("security", "door_input_length", len(self._buffer))
        if self._pir is not None:
            self._store.set_path("sensors", "door_motion", self._pir.is_motion())
            self._store.set_path("sensors", "door_motion_sensor_ready", self._pir.is_ready())

    def _update_inner(self, now_ms):
        if self._state == "ERROR":
            if self._servo is not None and self._servo.is_ok():
                self._buffer = []
                self._force_door_wake()
                if self._logger:
                    self._logger.info("DOOR", "ERROR recovered -> LOCKED")
                self._set_state("LOCKED", now_ms)
            return

        if self._state == "LOCKOUT":
            if self._lockout_until is not None and time.ticks_diff(now_ms, self._lockout_until) >= 0:
                self._failures = 0
                self._lockout_until = None
                self._push("DOOR_LOCKOUT_CLEARED", now_ms)
                self._set_state("LOCKED", now_ms)
            return

        if self._state in ("LOCKED", "INPUT"):
            self._handle_input(now_ms)

        if self._state == "OPENING_FAST":
            if self._servo and not self._servo.is_moving():
                self._open_since = now_ms
                self._push("DOOR_OPENED", now_ms)
                self._set_state("OPEN", now_ms)
                # 창문 limp는 LOCKED까지 유지 (조기 wake → 힘겨루기 방지)

        elif self._state == "OPEN":
            # 웹/수동 stay_open: 자동 닫힘 없음 / 비밀번호: open_duration_ms 후 닫힘
            if not self._stay_open:
                if time.ticks_diff(now_ms, self._open_since) >= self._cfg["open_duration_ms"]:
                    self._start_close(now_ms)

        elif self._state == "CLOSING_SLOW":
            self._handle_closing(now_ms)

        elif self._state == "PAUSED_BY_MOTION":
            self._handle_paused(now_ms)

    def _handle_input(self, now_ms):
        if self._touchpad is None:
            return
        # 자릿수 먼저 모두 수집 — LCD I2C 중에 터치 유실 방지
        got = False
        while self._touchpad.has_digit():
            digit = self._touchpad.pop_digit()
            self._push("TOUCH_INPUT", now_ms, {"digit": digit})
            got = True
            if self._state == "LOCKED":
                self._buffer = [digit]
                self._input_started = now_ms
                self._set_state("INPUT", now_ms)
            elif self._state == "INPUT":
                self._buffer.append(digit)
                if len(self._buffer) >= len(self._password):
                    self._show_code_lcd()
                    self._check_password(now_ms)
                    got = False
                    break
        if got and self._state == "INPUT":
            self._show_code_lcd()

        if self._state == "INPUT" and self._input_started is not None:
            if time.ticks_diff(now_ms, self._input_started) >= self._cfg["input_timeout_ms"]:
                self._buffer = []
                self._push("PASSWORD_INPUT_TIMEOUT", now_ms)
                self._set_state("LOCKED", now_ms)

    def _show_code_lcd(self):
        if self._lcd is None or not self._lcd.is_ok():
            return
        n = len(self._buffer)
        if n < 1:
            n = 1
        if n > 4:
            n = 4
        try:
            self._lcd.write_lines("ENTER CODE", "CODE: " + ("*" * n))
        except Exception:
            pass

    def _check_password(self, now_ms):
        self._set_state("CHECKING", now_ms)
        ok = self._buffer == self._password
        self._buffer = []
        if ok:
            self._failures = 0
            self._push("PASSWORD_ACCEPTED", now_ms)
            self._open_fast(now_ms)
        else:
            self._failures += 1
            self._push("PASSWORD_REJECTED", now_ms, {"failures": self._failures})
            if self._failures >= self._cfg["max_failures"]:
                self._lockout_until = time.ticks_add(now_ms, self._cfg["lockout_ms"])
                self._push("DOOR_LOCKOUT", now_ms)
                self._store.set_path("alerts", "door_lockout", True)
                self._set_state("LOCKOUT", now_ms)
            else:
                self._set_state("LOCKED", now_ms)

    def _open_fast(self, now_ms, manual=False, stay_open=False):
        if self._servo is None or not self._servo.is_ok():
            self._push("DOOR_ERROR", now_ms, {"error": "servo unavailable"})
            self._ensure_window_wake()
            self._set_state("ERROR", now_ms)
            return False
        self._stay_open = bool(stay_open)
        # 창문 hold로 남은 limp를 먼저 풀고 문을 움직임
        self._force_door_wake()
        self._ensure_window_limp()
        # 기계 부하가 크면 느리게 움직여 stall을 줄인다
        self._servo.move_to(
            self._cfg["door_open_angle"],
            step=self._cfg.get("open_step", 2),
            interval_ms=self._cfg.get("open_interval_ms", 25),
        )
        self._push("DOOR_MANUAL_OPEN" if manual else "DOOR_OPENING_FAST", now_ms)
        self._set_state("OPENING_FAST", now_ms)
        return True

    def _start_close(self, now_ms, manual=False):
        if not manual and self._cfg.get("require_pir_for_auto_close", True):
            if self._pir is None or not self._pir.is_ok() or not self._pir.is_ready():
                if self._logger:
                    self._logger.warning("DOOR", "auto-close deferred: PIR not ready")
                return False
        if self._servo is None or not self._servo.is_ok():
            if manual:
                self._push("DOOR_ERROR", now_ms, {"error": "servo unavailable"})
                self._set_state("ERROR", now_ms)
            return False
        self._stay_open = False
        self._force_door_wake()
        # 이미 limp면 중복 hold하지 않음
        self._ensure_window_limp()
        self._servo.move_to(
            self._cfg["door_closed_angle"],
            step=self._cfg["close_step"],
            interval_ms=self._cfg["close_interval_ms"],
        )
        self._push("DOOR_MANUAL_CLOSE" if manual else "DOOR_CLOSING_SLOW", now_ms)
        self._set_state("CLOSING_SLOW", now_ms)
        return True

    def _handle_closing(self, now_ms):
        if self._cfg.get("pause_on_motion", True) and self._pir and self._pir.is_ready():
            if self._pir.is_motion():
                if self._servo:
                    self._servo.pause()
                self._motion_clear_since = None
                self._store.set_path("alerts", "door_motion_pause", True)
                self._push("DOOR_PAUSED_BY_MOTION", now_ms)
                self._set_state("PAUSED_BY_MOTION", now_ms)
                return
        if self._servo and not self._servo.is_moving():
            self._store.set_path("alerts", "door_motion_pause", False)
            self._push("DOOR_CLOSED", now_ms)
            self._set_state("LOCKED", now_ms)
            self._release_window()

    def _handle_paused(self, now_ms):
        if self._pir and self._pir.is_motion():
            self._motion_clear_since = None
            return
        if self._motion_clear_since is None:
            self._motion_clear_since = now_ms
            self._push("DOOR_MOTION_CLEARED", now_ms)
            return
        if time.ticks_diff(now_ms, self._motion_clear_since) >= self._cfg["motion_clear_delay_ms"]:
            if self._servo:
                self._servo.resume()
            self._store.set_path("alerts", "door_motion_pause", False)
            self._push("DOOR_CLOSING_RESUMED", now_ms)
            self._set_state("CLOSING_SLOW", now_ms)

    def open_manual(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        # 웹/BLE: stay_open — 문 닫기까지 열린 상태 유지
        stay = not self._cfg.get("auto_close_after_manual_open", False)
        if self._open_fast(now_ms, manual=True, stay_open=stay):
            return {"success": True, "message": "Door opening", "data": {}}
        return {"success": False, "message": "servo unavailable", "data": {}}

    def close_manual(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        self._stay_open = False
        if self._start_close(now_ms, manual=True):
            return {"success": True, "message": "Door closing", "data": {}}
        return {"success": False, "message": "door close failed", "data": {}}

    def lock(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        self._buffer = []
        self._stay_open = False
        if self._servo:
            self._ensure_window_limp()
            self._servo.set_angle(self._cfg["door_closed_angle"])
            self._ensure_window_wake()
        self._set_state("LOCKED", now_ms)
        return {"success": True, "message": "Door locked", "data": {}}

    def pause(self):
        if self._servo:
            self._servo.pause()
        return {"success": True, "message": "Door paused", "data": {}}

    def resume(self):
        if self._servo:
            self._servo.resume()
        return {"success": True, "message": "Door resumed", "data": {}}

    def get_state(self):
        return self._state
