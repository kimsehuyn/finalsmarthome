"""BLE 광고 기동 확인 (보드에서 실행)."""
import time
import config
from core.logger import Logger
from core.state_store import StateStore
from core.command_manager import CommandManager
from features.ble_bridge import BleBridge

logger = Logger()
store = StateStore()
cm = CommandManager(logger=logger)

def _echo(data):
    return {"success": True, "command": "PING", "message": "pong", "data": data or {}}

cm.register("PING", _echo)
cm.register("LED_ON", lambda d: {"success": True, "command": "LED_ON", "message": "mock on", "data": {}})
cm.register("SYSTEM_SELF_TEST", lambda d: {"success": True, "command": "SYSTEM_SELF_TEST", "message": "ok", "data": {}})
cm.register("GET_STATUS", lambda d: {"success": True, "command": "GET_STATUS", "message": "OK", "data": store.snapshot()})
cm.register("DOOR_OPEN", lambda d: {"success": True, "command": "DOOR_OPEN", "message": "mock open", "data": {}})
cm.register("DOOR_CLOSE", lambda d: {"success": True, "command": "DOOR_CLOSE", "message": "mock close", "data": {}})

bridge = BleBridge(cm, store, logger=logger)
ok = bridge.start()
print("BLE start:", ok, "name=", config.BLE.get("name"))
print("Connect from phone (Bluefy) → Settings → 블루투스 연결")
print("Then send LED_ON from app, or write JSON line to NUS RX")

while True:
    bridge.update(time.ticks_ms())
    time.sleep_ms(200)
