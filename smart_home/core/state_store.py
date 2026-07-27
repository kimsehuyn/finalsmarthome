class StateStore:
    def __init__(self):
        self._state = {
            "system": {
                "ready": False,
                "uptime_ms": 0,
                "boot_ms": 0,
                "last_error": None,
                "ble_ok": False,
                "ble_connected": False,
                "ble_name": None,
            },
            "sensors": {
                "rain_raw": None,
                "rain_average": None,
                "rain_detected": False,
                "rain_sensor_valid": False,
                "package_distance_cm": None,
                "package_baseline_cm": None,
                "package_sensor_valid": False,
                "door_motion": False,
                "door_motion_sensor_ready": False,
            },
            "devices": {
                "door": "UNKNOWN",
                "door_angle": None,
                "door_target_angle": None,
                "window": "UNKNOWN",
                "window_angle": None,
                "package": "UNCALIBRATED",
                "oled_frame": None,
                "led_on": False,
                "led_color": "warm",
                "led_level": 70,
                "led_on_at": "",
                "led_off_at": "",
                "led_timer_until_ms": None,
                "alarm_on": False,
                "alarm_armed": True,
                "alarm_timer_until_ms": None,
            },
            "security": {
                "door_failed_attempts": 0,
                "door_lockout": False,
                "door_input_length": 0,
            },
            "automation": {
                "door": True,
                "rain_window": True,
                "package_detector": True,
            },
            "alerts": {
                "door_motion_pause": False,
                "door_lockout": False,
                "rain": False,
                "package": False,
            },
            "health": {
                "oled": {"ok": False, "error_count": 0},
                "lcd": {"ok": False, "error_count": 0},
                "rain_sensor": {"ok": False, "error_count": 0},
                "ultrasonic": {"ok": False, "error_count": 0},
                "door_servo": {"ok": False, "error_count": 0},
                "window_servo": {"ok": False, "error_count": 0},
                "door_pir": {"ok": False, "error_count": 0},
                "touchpad": {"ok": False, "error_count": 0},
                "rgb_led": {"ok": False, "error_count": 0},
                "buzzer": {"ok": False, "error_count": 0},
            },
        }

    def get(self):
        return self._state

    def get_path(self, *keys):
        node = self._state
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                return None
            node = node[key]
        return node

    def set_path(self, *keys_and_value):
        if len(keys_and_value) < 2:
            return
        value = keys_and_value[-1]
        keys = keys_and_value[:-1]
        node = self._state
        for key in keys[:-1]:
            if key not in node or not isinstance(node[key], dict):
                node[key] = {}
            node = node[key]
        node[keys[-1]] = value

    def update_health(self, name, ok, error_count=None):
        if name not in self._state["health"]:
            self._state["health"][name] = {"ok": ok, "error_count": 0}
        self._state["health"][name]["ok"] = ok
        if error_count is not None:
            self._state["health"][name]["error_count"] = error_count

    def snapshot(self):
        # 얕은 복사 — 웹앱 연결용 조회 경계
        return self._state
