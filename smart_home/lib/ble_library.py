# Nordic UART Service peripheral — kit-compatible BLESimplePeripheral
# UUIDs match MicroPython examples / many education kits (ble_library.py).
import time
import bluetooth
from ble_advertising import advertising_payload
from micropython import const

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)

_FLAG_READ = const(0x0002)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_WRITE = const(0x0008)
_FLAG_NOTIFY = const(0x0010)

_UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_TX = (
    bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"),
    _FLAG_READ | _FLAG_NOTIFY,
)
_UART_RX = (
    bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"),
    _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE,
)
_UART_SERVICE = (
    _UART_UUID,
    (_UART_TX, _UART_RX),
)


def _activate_ble(ble, retries=5):
    """ESP32에서 active(True)가 ETIMEDOUT 나는 경우가 있어 재시도한다."""
    last = None
    for i in range(retries):
        try:
            try:
                ble.active(False)
            except Exception:
                pass
            time.sleep_ms(300 + i * 200)
            ble.active(True)
            return
        except Exception as exc:
            last = exc
            time.sleep_ms(400)
    if last is not None:
        raise last


class BLESimplePeripheral:
    def __init__(self, ble, name="ESP_hyun"):
        self._ble = ble
        _activate_ble(ble)
        try:
            self._ble.config(gap_name=name)
        except Exception:
            pass
        try:
            self._ble.config(rxbuf=512)
        except Exception:
            pass
        self._ble.irq(self._irq)
        ((self._handle_tx, self._handle_rx),) = self._ble.gatts_register_services((_UART_SERVICE,))
        # Allow Web Bluetooth to write JSON larger than default 20-byte ATT payload
        try:
            self._ble.gatts_set_buffer(self._handle_rx, 256, True)
        except Exception:
            pass
        self._connections = set()
        self._write_callback = None
        # Name-only advertising is more reliable for Web Bluetooth namePrefix filters
        # (31-byte limit; full 128-bit UUID + long name may truncate).
        short = name
        if len(short) > 12:
            short = short[:12]
        # Prefer name-only (fits 31-byte adv). UUID is still registered in GATT.
        try:
            self._payload = advertising_payload(name=short)
        except ValueError:
            self._payload = advertising_payload(name=short[:8])
        self._advertise()

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data
            self._connections.add(conn_handle)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data
            try:
                self._connections.remove(conn_handle)
            except KeyError:
                pass
            self._advertise()
        elif event == _IRQ_GATTS_WRITE:
            conn_handle, value_handle = data
            value = self._ble.gatts_read(value_handle)
            # RX is writable; still accept any write payload (handle quirks across firmware)
            if value and self._write_callback:
                self._write_callback(value)

    def send(self, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        for conn_handle in self._connections:
            try:
                self._ble.gatts_notify(conn_handle, self._handle_tx, data)
            except Exception:
                pass

    def is_connected(self):
        return len(self._connections) > 0

    def _advertise(self, interval_us=500000):
        try:
            self._ble.gap_advertise(interval_us, adv_data=self._payload)
        except Exception:
            try:
                self._ble.gap_advertise(interval_us, adv_data=self._payload, resp_data=None)
            except Exception:
                pass

    def on_write(self, callback):
        self._write_callback = callback
