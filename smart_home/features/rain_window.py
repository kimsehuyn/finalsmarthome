import time

import config


class RainWindow:
    STATES = (
        "DISABLED",
        "DRY",
        "RAIN_CHECKING",
        "RAIN_CONFIRMED",
        "CLOSING",
        "CLOSED_BY_RAIN",
        "RAIN_CLEARED",
        "MANUAL",
        "ERROR",
    )

    def __init__(
        self,
        rain_sensor,
        servo,
        event_queue,
        state_store,
        logger=None,
        cfg=None,
        lcd=None,
    ):
        self._sensor = rain_sensor
        self._servo = servo
        self._eq = event_queue
        self._store = state_store
        self._logger = logger
        self._lcd = lcd
        self._cfg = cfg or config.RAIN_WINDOW
        self._state = "DRY"
        self._checking_since = None
        self._dry_since = None
        self._auto = True
        self._enabled = True
        # 문↔창문 기계 결합: limp only (auto/state는 건드리지 않음)
        self._hold_count = 0
        self._door_partner = None
        self._window_moving = False
        self._last_log_ms = 0

        if servo is not None and servo.is_ok():
            # 기본 열림
            servo.set_angle(self._cfg["window_open_angle"])
            self._store.set_path("devices", "window", "OPEN")
        self._set_state("DRY", time.ticks_ms())

    def bind_smart_door(self, smart_door):
        self._door_partner = smart_door

    def hold_current(self):
        """문 동작 중 창문 서보 PWM off (힘 빼기). auto/state는 유지."""
        if self._servo is None or not self._servo.is_ok():
            return
        self._hold_count += 1
        if self._hold_count == 1:
            self._servo.go_limp()

    def release_hold(self):
        """hold_current()가 끝났을 때 PWM 재개."""
        if self._hold_count <= 0:
            return
        self._hold_count -= 1
        if self._hold_count > 0:
            return
        if self._servo is not None:
            self._servo.wake()

    def _clear_door_limp_holds(self):
        """빗물 닫힘 전, 문이 걸어 둔 limp hold를 해제하고 서보 wake."""
        if self._hold_count > 0:
            self._hold_count = 0
        if self._servo is not None and self._servo.is_limp():
            self._servo.wake()

    def _hold_door(self):
        if self._door_partner is not None:
            self._door_partner.hold_current()

    def _release_door(self):
        if self._door_partner is not None:
            self._door_partner.release_hold()

    def _begin_window_move(self):
        self._clear_door_limp_holds()
        self._hold_door()
        self._window_moving = True

    def _finish_window_move_if_idle(self):
        if not self._window_moving:
            return
        if self._servo is None or not self._servo.is_moving():
            self._window_moving = False
            self._release_door()

    def _prio(self, t):
        return config.EVENT_PRIORITY.get(t, 0)

    def _push(self, event_type, now_ms, data=None):
        self._eq.push(
            {
                "type": event_type,
                "source": "rain_window",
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
            "RAIN_DETECTED": ("RAIN DETECTED", ""),
            "WINDOW_CLOSED_BY_RAIN": ("WINDOW CLOSE", "RAIN"),
            "WINDOW_CLOSING": ("WINDOW CLOSE", ""),
            "WINDOW_MANUAL_OPEN": ("WINDOW OPEN", ""),
            "WINDOW_MANUAL_CLOSE": ("WINDOW CLOSE", ""),
            "RAIN_CLEARED": ("RAIN CLEARED", ""),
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
            self._logger.info("RAIN", "%s -> %s" % (prev, new_state))
        self._push(
            "STATE_CHANGED",
            now_ms,
            {"previous": prev, "current": new_state},
        )

    def set_auto(self, enabled):
        self._auto = enabled
        self._store.set_path("automation", "rain_window", enabled)

    def update(self, now_ms):
        if not self._enabled:
            return
        try:
            self._update_inner(now_ms)
        except Exception as exc:
            if self._logger:
                self._logger.error("RAIN", exc)
            self._set_state("ERROR", now_ms)
            self._push("WINDOW_SERVO_ERROR", now_ms, {"error": str(exc)})

        if self._sensor is not None:
            self._store.set_path("sensors", "rain_raw", self._sensor.get_raw())
            self._store.set_path("sensors", "rain_average", self._sensor.get_average())
            self._store.set_path("sensors", "rain_detected", self._sensor.is_wet())
            self._store.set_path("sensors", "rain_sensor_valid", self._sensor.is_valid())
            self._store.update_health(
                "rain_sensor",
                self._sensor.is_ok() and self._sensor.get_error_count() < self._cfg["max_consecutive_errors"],
                self._sensor.get_error_count(),
            )
        if self._servo is not None:
            self._store.set_path("devices", "window_angle", self._servo.get_current_angle())

        if self._logger and time.ticks_diff(now_ms, self._last_log_ms) >= 2000:
            self._last_log_ms = now_ms
            raw = self._sensor.get_raw() if self._sensor else None
            wet = self._sensor.is_wet() if self._sensor else False
            self._logger.info(
                "RAIN",
                "raw=%s wet=%s state=%s auto=%s hold=%s"
                % (raw, wet, self._state, self._auto, self._hold_count),
            )

        self._finish_window_move_if_idle()

    def _update_inner(self, now_ms):
        if self._sensor is not None and self._sensor.get_error_count() >= self._cfg["max_consecutive_errors"]:
            self._push("RAIN_SENSOR_ERROR", now_ms)
            self._set_state("ERROR", now_ms)
            return

        if self._state == "CLOSING":
            if self._servo and not self._servo.is_moving():
                self._store.set_path("devices", "window", "CLOSED")
                self._store.set_path("alerts", "rain", True)
                self._push("WINDOW_CLOSED_BY_RAIN", now_ms)
                self._set_state("CLOSED_BY_RAIN", now_ms)
                self._window_moving = False
                self._release_door()
            return

        if not self._auto:
            return

        wet = self._sensor is not None and self._sensor.is_valid() and self._sensor.is_wet()

        # 수동 연 창이어도 비오면 자동 닫힘 (마른 동안만 MANUAL 유지)
        if self._state == "MANUAL":
            if not wet:
                return
            self._checking_since = now_ms
            self._push("RAIN_CHECKING", now_ms)
            self._set_state("RAIN_CHECKING", now_ms)

        if self._state == "DRY":
            if wet:
                self._checking_since = now_ms
                self._push("RAIN_CHECKING", now_ms)
                self._set_state("RAIN_CHECKING", now_ms)

        elif self._state == "RAIN_CHECKING":
            if not wet:
                self._push("RAIN_CHECK_CANCELLED", now_ms)
                self._checking_since = None
                self._set_state("DRY", now_ms)
            elif time.ticks_diff(now_ms, self._checking_since) >= self._cfg["rain_confirm_ms"]:
                self._push("RAIN_DETECTED", now_ms, {"average": self._sensor.get_average()})
                self._set_state("RAIN_CONFIRMED", now_ms)
                self._close_by_rain(now_ms)

        elif self._state in ("CLOSED_BY_RAIN", "RAIN_CLEARED"):
            if wet:
                self._dry_since = None
            else:
                if self._dry_since is None:
                    self._dry_since = now_ms
                elif time.ticks_diff(now_ms, self._dry_since) >= self._cfg["dry_confirm_ms"]:
                    if self._state != "RAIN_CLEARED":
                        self._push("RAIN_CLEARED", now_ms)
                        self._store.set_path("alerts", "rain", False)
                        self._set_state("RAIN_CLEARED", now_ms)
                    # auto_reopen False → 수동 열기 대기

    def _close_by_rain(self, now_ms):
        if self._servo is None or not self._servo.is_ok():
            self._push("WINDOW_SERVO_ERROR", now_ms)
            self._set_state("ERROR", now_ms)
            return False
        self._begin_window_move()
        self._servo.move_to(
            self._cfg["window_closed_angle"],
            step=self._cfg.get("servo_step", 2),
            interval_ms=self._cfg.get("servo_interval_ms", 20),
        )
        self._push("WINDOW_CLOSING", now_ms)
        self._set_state("CLOSING", now_ms)
        return True

    def open_manual(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        raining = self._state in ("RAIN_CONFIRMED", "CLOSING", "CLOSED_BY_RAIN")
        if raining and not self._cfg.get("allow_manual_open_during_rain", True):
            return {"success": False, "message": "Rain active", "data": {}}
        if self._servo is None or not self._servo.is_ok():
            return {"success": False, "message": "No servo", "data": {}}
        self._begin_window_move()
        self._servo.move_to(
            self._cfg["window_open_angle"],
            step=self._cfg.get("servo_step", 2),
            interval_ms=self._cfg.get("servo_interval_ms", 20),
        )
        self._store.set_path("devices", "window", "OPEN")
        self._push("WINDOW_MANUAL_OPEN", now_ms)
        self._set_state("MANUAL", now_ms)
        return {"success": True, "message": "Window opening", "data": {}}

    def close_manual(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        if self._servo is None or not self._servo.is_ok():
            return {"success": False, "message": "No servo", "data": {}}
        self._begin_window_move()
        self._servo.move_to(
            self._cfg["window_closed_angle"],
            step=self._cfg.get("servo_step", 2),
            interval_ms=self._cfg.get("servo_interval_ms", 20),
        )
        self._store.set_path("devices", "window", "CLOSED")
        self._push("WINDOW_MANUAL_CLOSE", now_ms)
        self._set_state("MANUAL", now_ms)
        return {"success": True, "message": "Window closing", "data": {}}

    def get_state(self):
        return self._state
