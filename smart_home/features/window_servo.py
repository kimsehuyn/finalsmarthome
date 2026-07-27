"""창문 서보 수동 제어 (빗물 기능 없을 때) — 문 limp hold 연동."""
import time

import config


class WindowServoController:
    def __init__(self, servo, state_store, event_queue=None, logger=None, cfg=None):
        self._servo = servo
        self._store = state_store
        self._eq = event_queue
        self._logger = logger
        self._cfg = cfg or config.RAIN_WINDOW
        self._door_partner = None
        self._hold_count = 0
        self._moving = False

    def bind_smart_door(self, smart_door):
        self._door_partner = smart_door

    def hold_current(self):
        """SmartDoor가 문을 움직일 때 창문 서보 PWM off."""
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

    def _push(self, event_type, now_ms, data=None):
        if self._eq is None:
            return
        self._eq.push(
            {
                "type": event_type,
                "source": "window_servo",
                "timestamp": now_ms,
                "data": data or {},
                "priority": config.EVENT_PRIORITY.get(event_type, 0),
            }
        )

    def update(self, now_ms):
        if not self._moving:
            return
        if self._servo is None or not self._servo.is_moving():
            self._moving = False
            if self._door_partner is not None:
                self._door_partner.release_hold()

    def _hold_door(self):
        if self._door_partner is not None:
            self._door_partner.hold_current()

    def _begin_move(self):
        self._hold_door()
        self._moving = True

    def open_manual(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        if self._servo is None or not self._servo.is_ok():
            return {"success": False, "message": "No servo", "data": {}}
        self._begin_move()
        self._servo.move_to(
            self._cfg["window_open_angle"],
            step=self._cfg.get("servo_step", 2),
            interval_ms=self._cfg.get("servo_interval_ms", 20),
        )
        self._store.set_path("devices", "window", "OPEN")
        self._push("WINDOW_MANUAL_OPEN", now_ms)
        return {"success": True, "message": "Window opening", "data": {}}

    def close_manual(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        if self._servo is None or not self._servo.is_ok():
            return {"success": False, "message": "No servo", "data": {}}
        self._begin_move()
        self._servo.move_to(
            self._cfg["window_closed_angle"],
            step=self._cfg.get("servo_step", 2),
            interval_ms=self._cfg.get("servo_interval_ms", 20),
        )
        self._store.set_path("devices", "window", "CLOSED")
        self._push("WINDOW_MANUAL_CLOSE", now_ms)
        return {"success": True, "message": "Window closing", "data": {}}
