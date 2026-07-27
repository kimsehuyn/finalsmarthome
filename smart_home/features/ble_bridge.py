"""BLE Nordic UART bridge → command_manager."""
import json
import time

import config


class BleBridge:
    def __init__(self, command_manager, state_store, logger=None, cfg=None):
        self._cm = command_manager
        self._store = state_store
        self._logger = logger
        self._cfg = cfg or getattr(config, "BLE", {})
        self._p = None
        self._rx_buf = b""
        self._line_queue = []
        self._ok = False
        self._last_error = None

    def start(self):
        name = self._cfg.get("name", "ESP_hyun")
        try:
            import network

            sta = network.WLAN(network.STA_IF)
            if sta.active():
                sta.active(False)
            ap = network.WLAN(network.AP_IF)
            if ap.active():
                ap.active(False)
        except Exception:
            pass

        try:
            import bluetooth
        except Exception as exc:
            self._last_error = str(exc)
            if self._logger:
                self._logger.error("BLE", "bluetooth module missing: %s" % exc)
            return False

        BLESimplePeripheral = None
        try:
            from ble_library import BLESimplePeripheral
        except Exception:
            try:
                from lib.ble_library import BLESimplePeripheral
            except Exception as exc:
                self._last_error = str(exc)
                if self._logger:
                    self._logger.error(
                        "BLE",
                        "import failed (upload lib/ble_library.py + lib/ble_advertising.py): %s"
                        % exc,
                    )
                return False

        last = None
        for attempt in range(3):
            try:
                ble = bluetooth.BLE()
                self._p = BLESimplePeripheral(ble, name)
                self._p.on_write(self._on_rx)
                self._ok = True
                self._store.set_path("system", "ble_name", name)
                self._store.set_path("system", "ble_ok", True)
                if self._logger:
                    self._logger.info("BLE", "advertising as %s" % name)
                return True
            except Exception as exc:
                last = exc
                if self._logger:
                    self._logger.error("BLE", "start try %s: %s" % (attempt + 1, exc))
                time.sleep_ms(300)

        self._last_error = str(last) if last else "BLE start failed"
        self._ok = False
        self._store.set_path("system", "ble_ok", False)
        if self._logger:
            self._logger.error("BLE", self._last_error)
        return False

    def is_ok(self):
        return self._ok and self._p is not None

    def is_connected(self):
        return bool(self._p and self._p.is_connected())

    def update(self, now_ms):
        if not self._ok:
            return
        connected = self.is_connected()
        prev = self._store.get_path("system", "ble_connected")
        if prev != connected:
            self._store.set_path("system", "ble_connected", connected)
            if self._logger:
                self._logger.info("BLE", "connected" if connected else "disconnected")

        # BLE IRQ에서는 줄만 큐에 넣고, execute/reply는 main loop에서 처리
        max_per_tick = int(self._cfg.get("max_cmds_per_tick", 4))
        n = 0
        while self._line_queue and n < max_per_tick:
            line = self._line_queue.pop(0)
            self._handle_line(line)
            n += 1

    def _on_rx(self, value):
        if not value:
            return
        if isinstance(value, str):
            value = value.encode("utf-8")
        # Normalize CRLF → LF so chunked Web Bluetooth writes still form lines
        value = bytes(value).replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        self._rx_buf += value
        if self._logger and len(value) > 0:
            # Short RX hint (helps diagnose MTU / write issues)
            try:
                preview = value.decode("utf-8")
            except Exception:
                preview = str(value)
            if len(preview) > 40:
                preview = preview[:40] + "..."
            self._logger.info("BLE", "rx %sB %s" % (len(value), preview))
        while True:
            nl = self._rx_buf.find(b"\n")
            if nl < 0:
                if len(self._rx_buf) > 512:
                    self._rx_buf = b""
                return
            line = self._rx_buf[:nl].strip()
            self._rx_buf = self._rx_buf[nl + 1 :]
            if line:
                self._line_queue.append(line)

    def _handle_line(self, line):
        try:
            text = line.decode("utf-8") if isinstance(line, (bytes, bytearray)) else str(line)
        except Exception:
            text = str(line)

        text = text.strip()
        if not text:
            return

        command = None
        data = {}
        if text.startswith("{"):
            try:
                obj = json.loads(text)
                command = obj.get("command") or obj.get("cmd")
                data = obj.get("data") or {}
                if not isinstance(data, dict):
                    data = {}
                # allow flat payload fields
                for k in ("color", "time", "minutes", "frame"):
                    if k in obj and k not in data:
                        data[k] = obj[k]
            except Exception as exc:
                self._send_json({"ok": 0, "c": "PARSE", "m": str(exc)[:48]})
                return
        else:
            # plain: LED_ON or LED_COLOR red
            parts = text.replace(",", " ").split()
            if not parts:
                return
            command = parts[0].upper()
            if len(parts) >= 2:
                if command == "LED_COLOR":
                    data["color"] = parts[1]
                elif command in ("LED_TIMER", "ALARM_TIMER"):
                    try:
                        data["minutes"] = int(parts[1])
                    except Exception:
                        pass
                elif command in ("LED_SCHEDULE_ON", "LED_SCHEDULE_OFF"):
                    data["time"] = parts[1]

        if not command:
            self._send_json({"ok": 0, "c": "?", "m": "no command"})
            return

        if self._logger:
            self._logger.info("BLE", "cmd %s" % command)

        result = self._cm.execute(command, data)
        reply = {
            "ok": 1 if result.get("success") else 0,
            "c": result.get("command") or command,
            "m": str(result.get("message") or "")[:48],
        }
        data_out = result.get("data")
        if isinstance(data_out, dict) and data_out:
            reply["d"] = data_out
        # LED는 짧은 응답 우선 (스냅샷 json이 BLE 타임아웃 유발)
        cmd_u = str(command).upper()
        if not cmd_u.startswith("LED_"):
            try:
                snap = self._compact_snapshot()
                if snap:
                    reply["s"] = snap
            except Exception:
                pass
        else:
            # 조명 UI 동기화용 최소 필드만
            try:
                d = self._store.get_path("devices") or {}
                reply["s"] = {
                    "led_on": d.get("led_on"),
                    "led_color": d.get("led_color"),
                    "led_level": d.get("led_level"),
                }
            except Exception:
                pass
        self._send_json(reply)

    def _compact_snapshot(self):
        d = self._store.get_path("devices") or {}
        sensors = self._store.get_path("sensors") or {}
        baseline = sensors.get("package_baseline_cm")
        dist = sensors.get("package_distance_cm")
        snap = {
            "door": d.get("door"),
            "window": d.get("window"),
            "package": d.get("package"),
            "led_on": d.get("led_on"),
            "led_color": d.get("led_color"),
            "led_level": d.get("led_level"),
            "alarm_on": d.get("alarm_on"),
            "alarm_armed": d.get("alarm_armed"),
        }
        if baseline is not None:
            snap["package_baseline"] = True
            snap["pkg_base_cm"] = baseline
        else:
            snap["package_baseline"] = False
        if dist is not None:
            snap["pkg_dist_cm"] = dist
        return snap

    def notify_event(self, event_type):
        """웹으로 이벤트 푸시 (택배 도착/수거 등). 미연결 시 무시."""
        if not self.is_ok() or not self.is_connected():
            return False
        try:
            payload = {"ok": 1, "e": event_type}
            snap = self._compact_snapshot()
            if snap:
                payload["s"] = snap
            self._send_json(payload)
            if self._logger:
                self._logger.info("BLE", "push %s" % event_type)
            return True
        except Exception as exc:
            if self._logger:
                self._logger.error("BLE", "notify: %s" % exc)
            return False

    def _send_json(self, obj):
        try:
            text = json.dumps(obj) + "\n"
        except Exception:
            text = '{"ok":0,"c":"ERR","m":"json"}\n'
        self._send_chunked(text)

    def _send_chunked(self, text):
        if not self._p:
            return
        data = text.encode("utf-8") if isinstance(text, str) else text
        # Default ATT MTU ~23 → 20 payload; stay conservative
        chunk = int(self._cfg.get("chunk_size", 18))
        i = 0
        while i < len(data):
            self._p.send(data[i : i + chunk])
            i += chunk
            time.sleep_ms(8)
