import json
import time

import config

_BASELINE_PATH = "package_baseline.json"


class PackageDetector:
    STATES = (
        "DISABLED",
        "UNCALIBRATED",
        "EMPTY",
        "ARRIVAL_CHECKING",
        "ARRIVED",
        "PICKUP_CHECKING",
        "PICKED_UP",
        "SENSOR_ERROR",
    )

    def __init__(
        self,
        ultrasonic,
        event_queue,
        state_store,
        logger=None,
        cfg=None,
        lcd=None,
        buzzer=None,
    ):
        self._us = ultrasonic
        self._eq = event_queue
        self._store = state_store
        self._logger = logger
        self._lcd = lcd
        self._buzzer = buzzer
        self._cfg = cfg or config.PACKAGE
        self._state = "UNCALIBRATED"
        self._baseline = None
        self._check_since = None
        self._enabled = True
        self._last_valid_dist = None
        self._far_since = None
        self._last_diag_ms = 0
        self._set_state("UNCALIBRATED", time.ticks_ms())
        self._restore_baseline()

    def _prio(self, t):
        return config.EVENT_PRIORITY.get(t, 0)

    def _push(self, event_type, now_ms, data=None):
        self._eq.push(
            {
                "type": event_type,
                "source": "package_detector",
                "timestamp": now_ms,
                "data": data or {},
                "priority": self._prio(event_type),
            }
        )
        if event_type == "PACKAGE_ARRIVED":
            self._alert_arrived(now_ms)
        elif event_type == "PACKAGE_PICKED_UP":
            self._alert_picked(now_ms)

    def _alert_arrived(self, now_ms):
        if self._lcd is not None and self._lcd.is_ok():
            try:
                self._lcd.write_lines("PACKAGE HERE", "")
            except Exception:
                pass
        if self._buzzer is not None and self._buzzer.is_ok():
            try:
                self._buzzer.play_pattern(
                    [(880, 70), (0, 40), (880, 70), (0, 40), (1175, 100)], now_ms
                )
            except Exception:
                pass

    def _alert_picked(self, now_ms):
        if self._lcd is not None and self._lcd.is_ok():
            try:
                self._lcd.write_lines("PACKAGE GONE", "")
            except Exception:
                pass
        if self._buzzer is not None and self._buzzer.is_ok():
            try:
                self._buzzer.beep(880, 100, now_ms=now_ms)
            except Exception:
                pass

    def _set_state(self, new_state, now_ms):
        if self._state == new_state:
            return
        prev = self._state
        self._state = new_state
        if self._logger:
            self._logger.info("PACKAGE", "%s -> %s" % (prev, new_state))
        self._store.set_path("devices", "package", new_state)
        self._push(
            "STATE_CHANGED",
            now_ms,
            {"previous": prev, "current": new_state},
        )

    def _save_baseline(self):
        if self._baseline is None:
            return
        try:
            with open(_BASELINE_PATH, "w") as f:
                f.write(json.dumps({"baseline_cm": self._baseline}))
        except Exception as exc:
            if self._logger:
                self._logger.error("PACKAGE", "save baseline: %s" % exc)

    def _load_baseline(self):
        try:
            with open(_BASELINE_PATH, "r") as f:
                data = json.loads(f.read())
            cm = data.get("baseline_cm")
            if cm is None:
                return None
            return float(cm)
        except OSError:
            return None
        except Exception as exc:
            if self._logger:
                self._logger.error("PACKAGE", "load baseline: %s" % exc)
            return None

    def _delete_baseline(self):
        try:
            import os

            os.remove(_BASELINE_PATH)
        except OSError:
            pass
        except Exception as exc:
            if self._logger:
                self._logger.error("PACKAGE", "delete baseline: %s" % exc)

    def _restore_baseline(self):
        cm = self._load_baseline()
        if cm is None:
            return
        self._baseline = cm
        self._store.set_path("sensors", "package_baseline_cm", self._baseline)
        now_ms = time.ticks_ms()
        self._set_state("EMPTY", now_ms)
        if self._logger:
            self._logger.info("PACKAGE", "baseline restored %.1fcm" % self._baseline)

    def calibrate(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        if self._us is None or not self._us.is_ok():
            return {"success": False, "message": "Ultrasonic unavailable", "data": {}}
        # test_10과 동일: 보정 전 warmup (BLE 경로는 update 없이 calibrate만 호출됨)
        valid = False
        for i in range(8):
            if hasattr(self._us, "force_sample"):
                valid = self._us.force_sample()
            else:
                self._us.update(time.ticks_ms())
                valid = self._us.is_valid()
            if valid:
                break
            time.sleep_ms(150)
        if not valid:
            err = self._us.get_last_error() or "unknown"
            return {
                "success": False,
                "message": "No valid distance (%s)" % err,
                "data": {},
            }
        self._baseline = self._us.get_median_cm()
        self._last_valid_dist = self._baseline
        self._far_since = None
        self._store.set_path("sensors", "package_baseline_cm", self._baseline)
        self._save_baseline()
        self._push("PACKAGE_CALIBRATED", now_ms, {"baseline_cm": self._baseline})
        self._set_state("EMPTY", now_ms)
        return {
            "success": True,
            "message": "Calibrated",
            "data": {"baseline_cm": self._baseline},
        }

    def reset(self, now_ms=None):
        if now_ms is None:
            now_ms = time.ticks_ms()
        self._baseline = None
        self._check_since = None
        self._last_valid_dist = None
        self._far_since = None
        self._delete_baseline()
        self._store.set_path("sensors", "package_baseline_cm", None)
        self._store.set_path("alerts", "package", False)
        self._push("PACKAGE_RESET", now_ms)
        self._set_state("UNCALIBRATED", now_ms)
        return {"success": True, "message": "Reset", "data": {}}

    def update(self, now_ms):
        if not self._enabled:
            return
        try:
            self._update_inner(now_ms)
        except Exception as exc:
            if self._logger:
                self._logger.error("PACKAGE", exc)
            self._set_state("SENSOR_ERROR", now_ms)
            self._push("PACKAGE_SENSOR_ERROR", now_ms, {"error": str(exc)})

        if self._us is not None:
            self._store.set_path("sensors", "package_distance_cm", self._us.get_median_cm())
            self._store.set_path("sensors", "package_sensor_valid", self._us.is_valid())
            self._store.update_health(
                "ultrasonic",
                self._us.is_ok() and self._us.get_error_count() < self._cfg["max_consecutive_errors"],
                self._us.get_error_count(),
            )

    def _diag(self, now_ms, dist):
        if self._logger is None:
            return
        if time.ticks_diff(now_ms, self._last_diag_ms) < 5000:
            return
        self._last_diag_ms = now_ms
        self._logger.info(
            "PACKAGE",
            "check dist=%s base=%.1f state=%s"
            % (
                ("%.1f" % dist) if dist is not None else "?",
                self._baseline if self._baseline is not None else 0,
                self._state,
            ),
        )

    def _update_inner(self, now_ms):
        if self._us is not None and self._us.get_error_count() >= self._cfg["max_consecutive_errors"]:
            if self._state != "SENSOR_ERROR":
                self._push("PACKAGE_SENSOR_ERROR", now_ms)
                self._set_state("SENSOR_ERROR", now_ms)
            return
        if self._state == "SENSOR_ERROR":
            if self._us and self._us.is_valid() and self._us.get_error_count() == 0:
                self._push("PACKAGE_SENSOR_RECOVERED", now_ms)
                if self._baseline is None:
                    self._set_state("UNCALIBRATED", now_ms)
                else:
                    self._set_state("EMPTY", now_ms)
            return

        if self._state == "UNCALIBRATED" or self._baseline is None:
            return
        if self._us is None:
            return

        sensor_valid = self._us.is_valid()
        dist = self._us.get_median_cm() if sensor_valid else None
        if sensor_valid and dist is not None:
            self._last_valid_dist = dist

        self._diag(now_ms, dist if sensor_valid else self._last_valid_dist)

        arrival_diff = self._cfg["arrival_difference_cm"]
        pickup_diff = self._cfg["pickup_difference_cm"]
        grace_ms = self._cfg.get("arrival_cancel_grace_ms", 500)
        threshold = self._baseline - arrival_diff

        # ARRIVAL_CHECKING: use last valid dist during brief invalid/spike
        if self._state == "ARRIVAL_CHECKING":
            use_dist = dist if sensor_valid and dist is not None else self._last_valid_dist
            if use_dist is None:
                return
            if use_dist > threshold:
                if self._far_since is None:
                    self._far_since = now_ms
                elif time.ticks_diff(now_ms, self._far_since) >= grace_ms:
                    self._push("PACKAGE_ARRIVAL_CANCELLED", now_ms)
                    self._check_since = None
                    self._far_since = None
                    self._set_state("EMPTY", now_ms)
            else:
                self._far_since = None
                if time.ticks_diff(now_ms, self._check_since) >= self._cfg["arrival_confirm_ms"]:
                    self._store.set_path("alerts", "package", True)
                    self._push(
                        "PACKAGE_ARRIVED",
                        now_ms,
                        {"distance_cm": use_dist, "baseline_cm": self._baseline},
                    )
                    self._set_state("ARRIVED", now_ms)
            return

        if not sensor_valid or dist is None:
            return

        if self._state == "EMPTY":
            if dist <= threshold:
                self._check_since = now_ms
                self._far_since = None
                if self._logger:
                    self._logger.info(
                        "PACKAGE",
                        "dist=%.1f baseline=%.1f threshold=%.1f state=ARRIVAL_CHECKING"
                        % (dist, self._baseline, threshold),
                    )
                self._push("PACKAGE_ARRIVAL_CHECKING", now_ms, {"distance_cm": dist})
                self._set_state("ARRIVAL_CHECKING", now_ms)

        elif self._state == "ARRIVED":
            if abs(dist - self._baseline) <= pickup_diff:
                self._check_since = now_ms
                self._push("PACKAGE_PICKUP_CHECKING", now_ms, {"distance_cm": dist})
                self._set_state("PICKUP_CHECKING", now_ms)

        elif self._state == "PICKUP_CHECKING":
            if abs(dist - self._baseline) > pickup_diff:
                self._push("PACKAGE_PICKUP_CANCELLED", now_ms)
                self._check_since = None
                self._set_state("ARRIVED", now_ms)
            elif time.ticks_diff(now_ms, self._check_since) >= self._cfg["pickup_confirm_ms"]:
                self._store.set_path("alerts", "package", False)
                self._push(
                    "PACKAGE_PICKED_UP",
                    now_ms,
                    {"distance_cm": dist, "baseline_cm": self._baseline},
                )
                self._set_state("PICKED_UP", now_ms)

        elif self._state == "PICKED_UP":
            self._set_state("EMPTY", now_ms)

    def get_state(self):
        return self._state
