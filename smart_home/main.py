"""통합 main — FEATURES 플래그에 따라 드라이버/기능을 선택 초기화."""
import gc
import sys
import time

import config
import pins
from core.logger import Logger
from core.event_queue import EventQueue
from core.state_store import StateStore
from core.command_manager import CommandManager
from core.scheduler import Scheduler


def _ensure_paths():
    for p in ("", ".", "lib"):
        if p not in sys.path:
            try:
                sys.path.append(p)
            except Exception:
                pass


def _prepare_ble_radio():
    """ESP32: WiFi 끄고 BLE 라디오 준비 (ETIMEDOUT 완화)."""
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
    gc.collect()
    time.sleep_ms(300)


def _make_event(event_type, source, now_ms, data=None):
    return {
        "type": event_type,
        "source": source,
        "timestamp": now_ms,
        "data": data or {},
        "priority": config.EVENT_PRIORITY.get(event_type, 0),
    }


def _gc_retry(label, fn, logger=None, retries=3):
    """MemoryError 시 gc 후 재시도 (soft reboot 파편 힙 완화)."""
    last = None
    for attempt in range(retries):
        gc.collect()
        try:
            return fn()
        except MemoryError as exc:
            last = exc
            if logger:
                logger.error(
                    label,
                    "MemoryError mem_free=%s retry=%s"
                    % (gc.mem_free(), attempt + 1),
                )
            time.sleep_ms(80)
    if last is not None:
        raise last
    return None


def main():
    _ensure_paths()
    logger = Logger()
    boot_ms = time.ticks_ms()
    logger.info("SYSTEM", "boot")

    state_store = StateStore()
    state_store.set_path("system", "boot_ms", boot_ms)
    event_queue = EventQueue(max_size=config.SYSTEM["event_queue_max"], logger=logger)
    command_manager = CommandManager(logger=logger)
    scheduler = Scheduler()

    # BLE는 I2C(LCD/OLED) 초기화 전에 먼저 켠다 — ETIMEDOUT 방지
    ble_bridge = None
    if config.FEATURES.get("ble"):
        try:
            _prepare_ble_radio()
            from features.ble_bridge import BleBridge

            ble_bridge = BleBridge(command_manager, state_store, logger=logger)
            ble_bridge.start()
        except Exception as exc:
            logger.error("BLE", exc)

    # --- 조명 먼저 (문/택배 preimport·드라이버보다 앞서 LED_* 등록 — OOM 시 Unknown command 방지) ---
    rgb = None
    light_controller = None
    gc.collect()
    if config.FEATURES.get("rgb_led"):
        try:
            from drivers.rgb_led import RgbLed

            rgb = RgbLed(
                pins.PIN_RGB_R,
                pins.PIN_RGB_G,
                pins.PIN_RGB_B,
                active_high=config.LIGHT.get("active_high", True),
                logger=logger,
            )
            logger.info(
                "RGB",
                "ok=%s err=%s mem_free=%s"
                % (rgb.is_ok(), rgb.get_last_error(), gc.mem_free()),
            )
            state_store.update_health("rgb_led", rgb.is_ok(), rgb.get_error_count())
        except Exception as exc:
            logger.error("RGB", exc)

    if config.FEATURES.get("light_controller") and rgb is not None:
        try:
            gc.collect()
            from features.light_controller import LightController

            light_controller = LightController(
                rgb,
                state_store,
                logger=logger,
                notification_manager=None,
                lcd=None,
            )
            command_manager.register("LED_ON", light_controller.on)
            command_manager.register("LED_OFF", light_controller.off)
            command_manager.register("LED_TOGGLE", light_controller.toggle)
            command_manager.register("LED_DIM", light_controller.dim)
            command_manager.register("LED_MID", light_controller.mid)
            command_manager.register("LED_BRIGHT", light_controller.bright)
            command_manager.register("LED_COLOR", light_controller.set_color)
            command_manager.register("LED_SCHEDULE_ON", light_controller.schedule_on)
            command_manager.register("LED_SCHEDULE_OFF", light_controller.schedule_off)
            command_manager.register("LED_TIMER", light_controller.timer)
            logger.info(
                "LIGHT",
                "LED_* registered mem_free=%s" % gc.mem_free(),
            )
        except Exception as exc:
            logger.error("LIGHT", exc)
            light_controller = None

    # 문/택배 모듈은 조명 등록 후 미리 적재 (후반 OOM 완화)
    # 빗물 우선: 문 성공 후 빗물 OOM 회귀 방지
    SmartDoorCls = None
    PackageDetectorCls = None
    RainWindowCls = None
    WindowServoControllerCls = None

    if config.FEATURES.get("rain_window"):
        try:
            gc.collect()
            from features.rain_window import RainWindow as _RW

            RainWindowCls = _RW
            logger.info("RAIN", "preimport ok mem_free=%s" % gc.mem_free())
        except MemoryError:
            logger.error(
                "RAIN", "preimport MemoryError mem_free=%s" % gc.mem_free()
            )
        except Exception as exc:
            logger.error("RAIN", "preimport %s" % exc)
    elif config.FEATURES.get("window_servo"):
        try:
            gc.collect()
            from features.window_servo import WindowServoController as _WC

            WindowServoControllerCls = _WC
            logger.info("WINDOW", "preimport ok mem_free=%s" % gc.mem_free())
        except MemoryError:
            logger.error(
                "WINDOW", "preimport MemoryError mem_free=%s" % gc.mem_free()
            )
        except Exception as exc:
            logger.error("WINDOW", "preimport %s" % exc)

    if config.FEATURES.get("door"):
        try:
            gc.collect()
            from features.smart_door import SmartDoor as _SD

            SmartDoorCls = _SD
            logger.info("DOOR", "preimport ok mem_free=%s" % gc.mem_free())
        except MemoryError:
            logger.error(
                "DOOR", "preimport MemoryError mem_free=%s" % gc.mem_free()
            )
        except Exception as exc:
            logger.error("DOOR", "preimport %s" % exc)

    if config.FEATURES.get("package_detector"):
        try:
            gc.collect()
            from features.package_detector import PackageDetector as _PD

            PackageDetectorCls = _PD
            logger.info("PACKAGE", "preimport ok mem_free=%s" % gc.mem_free())
        except MemoryError:
            logger.error(
                "PACKAGE", "preimport MemoryError mem_free=%s" % gc.mem_free()
            )
        except Exception as exc:
            logger.error("PACKAGE", "preimport %s" % exc)

    # --- 드라이버 (오류 격리) — OLED 포함, RGB/조명은 위에서 이미 등록 ---
    buzzer = None
    lcd = None
    oled = None
    door_servo = None
    window_servo = None
    touchpad = None
    pir = None
    rain_sensor = None
    ultrasonic = None

    if config.FEATURES.get("buzzer"):
        try:
            from drivers.buzzer import Buzzer

            buzzer = Buzzer(pins.PIN_BUZZER, logger=logger)
            state_store.update_health("buzzer", buzzer.is_ok(), buzzer.get_error_count())
        except Exception as exc:
            logger.error("BUZZER", exc)

    if config.FEATURES.get("lcd"):
        try:
            from drivers.lcd_display import LcdDisplay

            lcd = LcdDisplay(
                pins.PIN_I2C_SDA,
                pins.PIN_I2C_SCL,
                address=config.I2C.get("lcd_address") or 0x27,
                freq=config.I2C["freq"],
                logger=logger,
            )
            state_store.update_health("lcd", lcd.is_ok(), lcd.get_error_count())
            if lcd.is_ok():
                lcd.write_lines("SMART HOME", "BOOTING...")
            if light_controller is not None:
                light_controller._lcd = lcd
        except Exception as exc:
            logger.error("LCD", exc)

    if config.FEATURES.get("oled"):
        try:
            gc.collect()
            from drivers.oled_display import OLEDDisplay

            oled = OLEDDisplay(
                pins.PIN_I2C_SDA,
                pins.PIN_I2C_SCL,
                width=config.OLED["width"],
                height=config.OLED["height"],
                address=config.I2C.get("oled_address") or config.OLED.get("address"),
                freq=config.I2C["freq"],
                contrast=config.OLED["contrast"],
                logger=logger,
            )
            state_store.update_health("oled", oled.is_ok(), oled.get_error_count())
        except Exception as exc:
            logger.error("OLED", exc)

    if config.FEATURES.get("window_servo") or config.FEATURES.get("rain_window"):
        try:
            from drivers.servo import Servo

            window_servo = Servo(
                pins.PIN_WINDOW_SERVO,
                frequency_hz=config.SERVO["frequency_hz"],
                min_angle=config.SERVO["min_angle"],
                max_angle=config.SERVO["max_angle"],
                min_pulse_us=config.SERVO["min_pulse_us"],
                max_pulse_us=config.SERVO["max_pulse_us"],
                initial_angle=config.RAIN_WINDOW["window_open_angle"],
                logger=logger,
            )
            state_store.update_health(
                "window_servo", window_servo.is_ok(), window_servo.get_error_count()
            )
        except Exception as exc:
            logger.error("WINDOW_SERVO", exc)

    if config.FEATURES.get("door"):
        try:
            from drivers.servo import Servo

            door_servo = Servo(
                pins.PIN_DOOR_SERVO,
                frequency_hz=config.SERVO["frequency_hz"],
                min_angle=config.SERVO["min_angle"],
                max_angle=config.SERVO["max_angle"],
                min_pulse_us=config.SERVO["min_pulse_us"],
                max_pulse_us=config.SERVO["max_pulse_us"],
                initial_angle=config.DOOR["door_closed_angle"],
                logger=logger,
            )
            state_store.update_health(
                "door_servo", door_servo.is_ok(), door_servo.get_error_count()
            )
        except Exception as exc:
            logger.error("DOOR_SERVO", exc)

        try:
            from drivers.pir_sensor import PirSensor

            pir = PirSensor(
                pins.PIN_DOOR_PIR,
                warmup_ms=config.DOOR["pir_warmup_ms"],
                logger=logger,
            )
            state_store.update_health("door_pir", pir.is_ok(), pir.get_error_count())
        except Exception as exc:
            logger.error("PIR", exc)

    if config.FEATURES.get("touchpad") or config.FEATURES.get("door"):
        try:
            from drivers.touchpad import Touchpad

            touchpad = Touchpad(
                [
                    pins.PIN_TOUCH_1,
                    pins.PIN_TOUCH_2,
                    pins.PIN_TOUCH_3,
                    pins.PIN_TOUCH_4,
                ],
                debounce_ms=config.DOOR["touch_debounce_ms"],
                active_high=config.DOOR.get("touch_active_high", True),
                pull_down=config.DOOR.get("touch_pull_down", True),
                cooldown_ms=config.DOOR.get("touch_cooldown_ms", 900),
                boot_ignore_ms=config.DOOR.get("touch_boot_ignore_ms", 2000),
                release_ms=config.DOOR.get("touch_release_ms", 200),
                global_cooldown_ms=config.DOOR.get("touch_global_cooldown_ms", 350),
                logger=logger,
            )
            state_store.update_health("touchpad", touchpad.is_ok(), touchpad.get_error_count())
        except Exception as exc:
            logger.error("TOUCH", exc)

    if config.FEATURES.get("rain_window"):
        try:
            from drivers.rain_sensor import RainSensor

            rain_sensor = RainSensor(
                pins.PIN_RAIN_SENSOR,
                sample_interval_ms=config.RAIN_WINDOW["sample_interval_ms"],
                sample_count=config.RAIN_WINDOW["sample_count"],
                wet_threshold=config.RAIN_WINDOW["wet_threshold"],
                wet_when_lower=config.RAIN_WINDOW["wet_when_lower"],
                wet_detect_mode=config.RAIN_WINDOW.get("wet_detect_mode", "average"),
                logger=logger,
            )
            state_store.update_health(
                "rain_sensor", rain_sensor.is_ok(), rain_sensor.get_error_count()
            )
        except Exception as exc:
            logger.error("RAIN_SENSOR", exc)

    if config.FEATURES.get("package_detector"):
        try:
            from drivers.ultrasonic import Ultrasonic

            ultrasonic = Ultrasonic(
                pins.PIN_ULTRASONIC_TRIG,
                pins.PIN_ULTRASONIC_ECHO,
                sample_interval_ms=config.PACKAGE["sample_interval_ms"],
                sample_count=config.PACKAGE["sample_count"],
                min_valid_cm=config.PACKAGE["min_valid_cm"],
                max_valid_cm=config.PACKAGE["max_valid_cm"],
                echo_timeout_us=config.PACKAGE["echo_timeout_us"],
                logger=logger,
            )
            state_store.update_health(
                "ultrasonic", ultrasonic.is_ok(), ultrasonic.get_error_count()
            )
        except Exception as exc:
            logger.error("ULTRASONIC", exc)

    gc.collect()

    # --- 알림 (조명은 BLE 직후 이미 LED_* 등록됨) ---
    smart_door = None
    rain_window = None
    window_controller = None
    package_detector = None
    alarm_controller = None
    notification_manager = None
    display_manager = None

    try:

        def _make_notify():
            from features.notification_manager import NotificationManager
            from features.display_manager import DisplayManager

            nm = NotificationManager(
                event_queue,
                state_store,
                oled=oled,
                lcd=lcd,
                rgb=rgb,
                buzzer=buzzer,
                logger=logger,
            )
            dm = DisplayManager(oled, state_store, nm, logger=logger)
            return nm, dm

        notification_manager, display_manager = _gc_retry("NOTIFY", _make_notify, logger)
        if light_controller is not None:
            light_controller._notify = notification_manager
        logger.info("NOTIFY", "ready mem_free=%s" % gc.mem_free())
    except Exception as exc:
        logger.error("NOTIFY", exc)
        notification_manager = None
        display_manager = None

    if config.FEATURES.get("alarm_controller") and buzzer is not None:
        try:
            from features.alarm_controller import AlarmController

            alarm_controller = AlarmController(buzzer, state_store, logger=logger)
        except Exception as exc:
            logger.error("ALARM", exc)

    gc.collect()

    # --- 빗물 → 문 → 택배 ---
    if config.FEATURES.get("rain_window"):
        try:
            if RainWindowCls is None:
                raise MemoryError("RainWindow not preimported")

            def _make_rain():
                return RainWindowCls(
                    rain_sensor,
                    window_servo,
                    event_queue,
                    state_store,
                    logger=logger,
                    lcd=lcd,
                )

            rain_window = _gc_retry("RAIN", _make_rain, logger)
            logger.info("RAIN", "create ok mem_free=%s" % gc.mem_free())
        except Exception as exc:
            logger.error("RAIN", exc)
            rain_window = None

    if config.FEATURES.get("door"):
        try:
            if SmartDoorCls is None:
                raise MemoryError("SmartDoor not preimported")

            def _make_door():
                return SmartDoorCls(
                    door_servo,
                    touchpad,
                    pir,
                    event_queue,
                    state_store,
                    logger=logger,
                    lcd=lcd,
                )

            smart_door = _gc_retry("DOOR", _make_door, logger)
            logger.info("DOOR", "create ok mem_free=%s" % gc.mem_free())
        except Exception as exc:
            logger.error("DOOR", exc)
            smart_door = None

    if (
        rain_window is None
        and config.FEATURES.get("window_servo")
        and window_servo is not None
        and smart_door is not None
    ):
        try:
            if WindowServoControllerCls is None:
                gc.collect()
                from features.window_servo import WindowServoController as _WC

                WindowServoControllerCls = _WC

            def _make_win():
                return WindowServoControllerCls(
                    window_servo, state_store, event_queue=event_queue, logger=logger
                )

            window_controller = _gc_retry("WINDOW", _make_win, logger)
        except Exception as exc:
            logger.error("WINDOW", exc)
            window_controller = None

    # 문↔창문 기계 결합: 한쪽이 움직일 때 다른 쪽 위치 유지
    _window_partner = rain_window if rain_window is not None else window_controller
    if smart_door is not None and _window_partner is not None:
        try:
            smart_door.bind_window_partner(_window_partner)
            if hasattr(_window_partner, "bind_smart_door"):
                _window_partner.bind_smart_door(smart_door)
        except Exception:
            pass

    if config.FEATURES.get("package_detector"):
        try:
            if PackageDetectorCls is None:
                raise MemoryError("PackageDetector not preimported")

            def _make_pkg():
                return PackageDetectorCls(
                    ultrasonic,
                    event_queue,
                    state_store,
                    logger=logger,
                    lcd=lcd,
                    buzzer=buzzer,
                )

            package_detector = _gc_retry("PACKAGE", _make_pkg, logger)
            logger.info(
                "PACKAGE",
                "detector ready us=%s mem_free=%s"
                % (ultrasonic is not None, gc.mem_free()),
            )
        except Exception as exc:
            logger.error("PACKAGE", exc)
            package_detector = None
    else:
        logger.info("PACKAGE", "FEATURE package_detector=False")

    # --- 명령 ---
    def _get_status(_data):
        return {
            "success": True,
            "command": "GET_STATUS",
            "message": "OK",
            "data": state_store.snapshot(),
        }

    command_manager.register("GET_STATUS", _get_status)

    def _door_unavailable(_d):
        return {
            "success": False,
            "message": "door unavailable (boot OOM — power cycle)",
            "data": {},
        }

    if smart_door:
        command_manager.register("DOOR_OPEN", lambda d: smart_door.open_manual())
        command_manager.register("DOOR_CLOSE", lambda d: smart_door.close_manual())
        command_manager.register("DOOR_LOCK", lambda d: smart_door.lock())
        command_manager.register("DOOR_PAUSE", lambda d: smart_door.pause())
        command_manager.register("DOOR_RESUME", lambda d: smart_door.resume())
        logger.info("DOOR", "cmds DOOR_* registered")
    elif config.FEATURES.get("door"):
        for _name in (
            "DOOR_OPEN",
            "DOOR_CLOSE",
            "DOOR_LOCK",
            "DOOR_PAUSE",
            "DOOR_RESUME",
        ):
            command_manager.register(_name, _door_unavailable)
        logger.info("DOOR", "cmds stub — door unavailable")

    if rain_window:
        command_manager.register("WINDOW_OPEN", lambda d: rain_window.open_manual())
        command_manager.register("WINDOW_CLOSE", lambda d: rain_window.close_manual())
        def _rain_auto_on(_d):
            rain_window.set_auto(True)
            return {"success": True, "message": "auto on", "data": {}}

        def _rain_auto_off(_d):
            rain_window.set_auto(False)
            return {"success": True, "message": "auto off", "data": {}}

        command_manager.register("RAIN_AUTO_ON", _rain_auto_on)
        command_manager.register("RAIN_AUTO_OFF", _rain_auto_off)
    elif window_controller is not None:
        command_manager.register("WINDOW_OPEN", lambda d: window_controller.open_manual())
        command_manager.register("WINDOW_CLOSE", lambda d: window_controller.close_manual())
    elif window_servo is not None:
        def _win_open(_d):
            window_servo.move_to(config.RAIN_WINDOW["window_open_angle"], step=2, interval_ms=20)
            return {"success": True, "message": "Window opening", "data": {}}

        def _win_close(_d):
            window_servo.move_to(config.RAIN_WINDOW["window_closed_angle"], step=2, interval_ms=20)
            return {"success": True, "message": "Window closing", "data": {}}

        command_manager.register("WINDOW_OPEN", _win_open)
        command_manager.register("WINDOW_CLOSE", _win_close)

    def _package_unavailable(_d):
        return {
            "success": False,
            "message": "package unavailable (boot OOM — power cycle)",
            "data": {},
        }

    if package_detector:
        command_manager.register("PACKAGE_CALIBRATE", lambda d: package_detector.calibrate())
        command_manager.register("PACKAGE_RESET", lambda d: package_detector.reset())
        logger.info("PACKAGE", "cmds PACKAGE_CALIBRATE/RESET registered")
    elif config.FEATURES.get("package_detector"):
        command_manager.register("PACKAGE_CALIBRATE", _package_unavailable)
        command_manager.register("PACKAGE_RESET", _package_unavailable)
        logger.info("PACKAGE", "cmds stub — package unavailable")
    else:
        logger.info(
            "PACKAGE",
            "cmds disabled — set FEATURES.package_detector True and re-upload config.py",
        )

    if alarm_controller:
        command_manager.register("ALARM_ARM", alarm_controller.arm)
        command_manager.register("ALARM_DISARM", alarm_controller.disarm)
        command_manager.register("ALARM_TRIGGER", alarm_controller.trigger)
        command_manager.register("ALARM_STOP", alarm_controller.stop)
        command_manager.register("ALARM_MUTE", alarm_controller.mute)
        command_manager.register("ALARM_BEEP", alarm_controller.beep)
        command_manager.register("ALARM_TIMER", alarm_controller.timer)

    def _oled_frame(data):
        name = data.get("frame", config.OLED["default_frame"])
        if oled and oled.is_ok():
            oled.show_frame(name)
            return {"success": True, "message": name, "data": {}}
        return {"success": False, "message": "OLED unavailable", "data": {}}

    command_manager.register("OLED_FRAME", _oled_frame)

    def _self_test(_data):
        result = {}
        for name, obj in (
            ("rgb", rgb),
            ("buzzer", buzzer),
            ("lcd", lcd),
            ("oled", oled),
            ("door_servo", door_servo),
            ("window_servo", window_servo),
            ("touchpad", touchpad),
            ("pir", pir),
            ("rain_sensor", rain_sensor),
            ("ultrasonic", ultrasonic),
        ):
            if obj is None:
                result[name] = "disabled"
            else:
                result[name] = "ok" if obj.is_ok() else "error"
        return {"success": True, "message": "self test", "data": result}

    command_manager.register("SYSTEM_SELF_TEST", _self_test)

    logger.info("SYSTEM", "core modules ready")
    state_store.set_path("system", "ready", True)
    event_queue.push(_make_event("SYSTEM_BOOT", "system", boot_ms))
    event_queue.push(_make_event("SYSTEM_READY", "system", time.ticks_ms()))

    if lcd and lcd.is_ok():
        lcd.write_lines("SMART HOME", "READY")

    last_gc_ms = boot_ms
    last_status_ms = boot_ms

    # 시리얼 명령 헬퍼 (Thonny에서 import 후 호출 가능하도록 전역 보관)
    global APP
    APP = {
        "command_manager": command_manager,
        "state_store": state_store,
        "event_queue": event_queue,
        "logger": logger,
        "light_controller": light_controller,
        "alarm_controller": alarm_controller,
        "ble_bridge": ble_bridge,
    }

    while True:
        now_ms = time.ticks_ms()
        state_store.set_path(
            "system",
            "uptime_ms",
            time.ticks_diff(now_ms, state_store.get_path("system", "boot_ms")),
        )

        # 서보
        try:
            if door_servo:
                door_servo.update(now_ms)
        except Exception as exc:
            logger.error("DOOR_SERVO", exc)
        try:
            if window_servo:
                window_servo.update(now_ms)
        except Exception as exc:
            logger.error("WINDOW_SERVO", exc)

        # 센서
        try:
            if touchpad:
                touchpad.update(now_ms)
        except Exception as exc:
            logger.error("TOUCH", exc)
        try:
            if pir:
                pir.update(now_ms)
        except Exception as exc:
            logger.error("PIR", exc)
        try:
            if rain_sensor:
                rain_sensor.update(now_ms)
        except Exception as exc:
            logger.error("RAIN_SENSOR", exc)
        try:
            if ultrasonic:
                ultrasonic.update(now_ms)
        except Exception as exc:
            logger.error("ULTRASONIC", exc)

        # 기능
        try:
            if smart_door:
                smart_door.update(now_ms)
        except Exception as exc:
            logger.error("DOOR", exc)
        try:
            if rain_window:
                rain_window.update(now_ms)
        except Exception as exc:
            logger.error("RAIN", exc)
        try:
            if window_controller:
                window_controller.update(now_ms)
        except Exception as exc:
            logger.error("WINDOW", exc)
        try:
            if package_detector:
                package_detector.update(now_ms)
        except Exception as exc:
            logger.error("PACKAGE", exc)
        try:
            if light_controller:
                light_controller.update(now_ms)
        except Exception as exc:
            logger.error("LIGHT", exc)
        try:
            if alarm_controller:
                alarm_controller.update(now_ms)
        except Exception as exc:
            logger.error("ALARM", exc)
        try:
            if ble_bridge:
                ble_bridge.update(now_ms)
        except Exception as exc:
            logger.error("BLE", exc)

        # 알림·표시
        try:
            while event_queue.has_items():
                ev = event_queue.pop()
                if ev is None:
                    break
                etype = ev.get("type")
                if etype != "STATE_CHANGED":
                    logger.info("EVENT", "%s from %s" % (etype, ev.get("source")))
                if notification_manager:
                    notification_manager.push_from_event(ev)
                if ble_bridge and etype in ("PACKAGE_ARRIVED", "PACKAGE_PICKED_UP"):
                    try:
                        ble_bridge.notify_event(etype)
                    except Exception as exc:
                        logger.error("BLE", exc)
        except Exception as exc:
            logger.error("EVENT", exc)

        try:
            if notification_manager:
                notification_manager.update(now_ms)
        except Exception as exc:
            logger.error("NOTIFY", exc)
        try:
            if display_manager:
                display_manager.update(now_ms)
        except Exception as exc:
            logger.error("DISPLAY", exc)
        try:
            if oled:
                oled.update(now_ms)
        except Exception as exc:
            logger.error("OLED", exc)
        try:
            if buzzer:
                buzzer.update(now_ms)
        except Exception as exc:
            logger.error("BUZZER", exc)
        try:
            if rgb:
                rgb.update(now_ms)
        except Exception as exc:
            logger.error("RGB", exc)

        try:
            scheduler.update(now_ms)
        except Exception as exc:
            logger.error("SCHEDULER", exc)

        if time.ticks_diff(now_ms, last_gc_ms) >= config.SYSTEM["gc_interval_ms"]:
            gc.collect()
            last_gc_ms = now_ms
            logger.debug("SYSTEM", "gc mem_free=%s" % gc.mem_free())

        if time.ticks_diff(now_ms, last_status_ms) >= config.SYSTEM["status_log_interval_ms"]:
            last_status_ms = now_ms
            logger.debug(
                "SYSTEM",
                "alive uptime=%s q=%s" % (
                    state_store.get_path("system", "uptime_ms"),
                    event_queue.size(),
                ),
            )

        time.sleep_ms(config.SYSTEM["loop_sleep_ms"])


APP = None

if __name__ == "__main__":
    main()
