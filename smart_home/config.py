# config.py — 임계값은 실측 후 조정한다.

FEATURES = {
    "door": True,
    "rain_window": True,  # 빗물 센서 → 자동 창문
    "package_detector": True,  # 초음파 연결 후 True
    "oled": True,  # OLED 연결 후 True
    "lcd": True,  # LCD 연결 후 True
    "rgb_led": True,
    "buzzer": True,
    "touchpad": True,
    "window_servo": True,
    "light_controller": True,
    "alarm_controller": True,
    "ble": True,
}

SYSTEM = {
    "loop_sleep_ms": 3,
    "event_queue_max": 40,
    "gc_interval_ms": 30000,
    "status_log_interval_ms": 5000,
}

I2C = {
    "bus_id": 0,
    "freq": 400000,
    "oled_address": None,
    "lcd_address": 0x27,
}

SERVO = {
    "frequency_hz": 50,
    "min_angle": 0,
    "max_angle": 180,
    "min_pulse_us": 500,
    "max_pulse_us": 2500,
}

DOOR = {
    "password": [1, 1, 1, 1],
    "input_timeout_ms": 8000,
    "open_duration_ms": 4000,
    "max_failures": 3,
    "lockout_ms": 10000,
    "touch_debounce_ms": 280,
    "touch_active_high": True,
    "touch_pull_down": True,
    "touch_cooldown_ms": 280,
    "touch_boot_ignore_ms": 2000,
    "touch_release_ms": 80,
    "touch_global_cooldown_ms": 120,
    # 닫힘/열림 각도 — 메커니즘 stall 시 test_05b로 실측 후 조정 (예: 10, 80)
    "door_closed_angle": 0,
    "door_open_angle": 90,
    "open_step": 2,
    "open_interval_ms": 25,
    "close_step": 1,
    "close_interval_ms": 30,
    "motion_clear_delay_ms": 1500,
    "pir_warmup_ms": 30000,
    "pause_on_motion": True,
    "require_pir_for_auto_close": True,
    # False: 웹/BLE 문 열기는 닫기 버튼까지 유지 / True면 수동도 4초 후 자동 닫힘
    "auto_close_after_manual_open": False,
}

RAIN_WINDOW = {
    "sample_interval_ms": 50,
    "sample_count": 1,
    "wet_threshold": 4000,
    "wet_when_lower": True,
    "wet_detect_mode": "instant",
    "rain_confirm_ms": 200,
    "dry_confirm_ms": 10000,
    "window_closed_angle": 0,
    "window_open_angle": 90,
    "auto_reopen": False,
    "allow_manual_open_during_rain": True,
    "max_consecutive_errors": 5,
    "servo_step": 2,
    "servo_interval_ms": 20,
}

PACKAGE = {
    "sample_interval_ms": 1000,
    "sample_count": 3,
    "arrival_difference_cm": 1.5,
    "pickup_difference_cm": 1.5,
    "arrival_confirm_ms": 3000,
    "pickup_confirm_ms": 5000,
    "arrival_cancel_grace_ms": 500,
    "min_valid_cm": 1,
    "max_valid_cm": 300,
    "max_consecutive_errors": 5,
    "echo_timeout_us": 30000,
}

OLED = {
    "enabled": True,
    "width": 128,
    "height": 64,
    "address": None,
    "default_frame": "IDLE",
    "boot_frame": "BOOT",
    "error_frame": "ERROR",
    "notification_hold_ms": 2500,
    "package_notification_hold_ms": 4000,
    "rain_notification_hold_ms": 3000,
    "animation_interval_ms": 250,
    "welcome_frame_interval_ms": 250,
    "welcome_hold_ms": 2000,
    "blink_interval_ms": 5000,
    "contrast": 180,
    "sleep_timeout_ms": 60000,
}

# 조명 (앱 LED_* 와 동일 color id)
LIGHT = {
    "default_color": "warm",
    "default_level": 70,
    # 키트 RGB가 안 켜지면 True/False 바꿔 보세요 (공통양극=False)
    "active_high": True,
    "colors": {
        "warm": (1.0, 0.75, 0.25),
        "white": (1.0, 1.0, 1.0),
        "red": (1.0, 0.0, 0.0),
        "green": (0.0, 1.0, 0.0),
        "blue": (0.0, 0.0, 1.0),
        "purple": (0.7, 0.0, 1.0),
    },
}

ALARM = {
    "beep_freq": 1000,
    "beep_ms": 120,
    "ring_pattern": [
        (880, 200),
        (0, 100),
        (880, 200),
        (0, 400),
    ],
}

# 블루투스 (Nordic UART / ble_library.BLESimplePeripheral)
# 웹·Bluefy 검색 필터: namePrefix "ESP_"
BLE = {
    "name": "ESP_hyun",
    "chunk_size": 18,
}

# 알림 우선순위 (높을수록 우선)
EVENT_PRIORITY = {
    "DEVICE_ERROR": 100,
    "DOOR_ERROR": 100,
    "RAIN_SENSOR_ERROR": 100,
    "PACKAGE_SENSOR_ERROR": 100,
    "OLED_ERROR": 100,
    "DOOR_LOCKOUT": 90,
    "DOOR_PAUSED_BY_MOTION": 80,
    "RAIN_DETECTED": 70,
    "WINDOW_CLOSED_BY_RAIN": 70,
    "PASSWORD_REJECTED": 60,
    "PACKAGE_ARRIVED": 50,
    "PASSWORD_ACCEPTED": 40,
    "DOOR_OPENED": 40,
    "DOOR_MANUAL_OPEN": 40,
    "DOOR_OPENING_FAST": 35,
    "PACKAGE_PICKED_UP": 30,
    "WINDOW_MANUAL_OPEN": 25,
    "WINDOW_MANUAL_CLOSE": 25,
    "WINDOW_CLOSING": 25,
    "DOOR_CLOSING_SLOW": 25,
    "DOOR_MANUAL_CLOSE": 25,
    "DOOR_CLOSING_RESUMED": 25,
    "DOOR_CLOSED": 20,
    "PASSWORD_INPUT_STARTED": 15,
    "PASSWORD_DIGIT": 15,
    "LED_ON": 8,
    "LED_OFF": 8,
    "LED_COLOR": 8,
    "LED_DIM": 8,
    "LED_MID": 8,
    "LED_BRIGHT": 8,
    "LED_TOGGLE": 8,
    "SYSTEM_READY": 10,
}
