"""OLED 프레임 — EVENT 맵 + draw_face. 비트맵은 셀 단위 지연 로드."""

import gc
import sys

# 논리 프레임 → oled_cells 모듈명 (한 번에 1장만 RAM 유지)
_FRAME_CELL = {
    "BOOT": "r1c1",
    "IDLE": "r1c1",
    "WELCOME_1": "r1c2",
    "WELCOME_2": "r2c2",
    "WELCOME_3": "r1c2",
    "WELCOME_4": "r1c4",
    "HAPPY": "r1c2",
    "WARNING": "r1c3",
    "LOCKOUT": "r2c4",
    "DOOR_WAIT": "r2c1",
    "CLOSING": "r2c2",
    "RAIN": "r1c3",
    "PACKAGE": "r1c4",
    "PACKAGE_PICKED": "r1c2",
    "ERROR": "r2c3",
    "LISTENING": "r2c1",
    "THINKING": "r2c1",
    "AI_OFFLINE": "r2c3",
}

SHEET_CELL_MAP = {
    "R1C1": "IDLE",
    "R1C2": "HAPPY",
    "R1C3": "WARNING",
    "R1C4": "PACKAGE",
    "R2C1": "DOOR_WAIT",
    "R2C2": "CLOSING",
    "R2C3": "ERROR",
    "R2C4": "LOCKOUT",
}

WELCOME_FRAMES = ["WELCOME_1", "WELCOME_2", "WELCOME_3", "WELCOME_4"]

EVENT_FRAME_MAP = {
    "SYSTEM_READY": "IDLE",
    "PASSWORD_ACCEPTED": "WELCOME",
    "PASSWORD_REJECTED": "WARNING",
    "DOOR_LOCKOUT": "LOCKOUT",
    "DOOR_PAUSED_BY_MOTION": "DOOR_WAIT",
    "DOOR_CLOSING_RESUMED": "CLOSING",
    "DOOR_OPENED": "HAPPY",
    "DOOR_MANUAL_OPEN": "HAPPY",
    "DOOR_OPENING_FAST": "HAPPY",
    "DOOR_CLOSING_SLOW": "CLOSING",
    "DOOR_MANUAL_CLOSE": "CLOSING",
    "DOOR_CLOSED": "IDLE",
    "RAIN_DETECTED": "RAIN",
    "WINDOW_CLOSED_BY_RAIN": "RAIN",
    "WINDOW_MANUAL_OPEN": "DOOR_WAIT",
    "WINDOW_MANUAL_CLOSE": "CLOSING",
    "PACKAGE_ARRIVED": "PACKAGE",
    "PACKAGE_PICKED_UP": "DOOR_WAIT",
    "DEVICE_ERROR": "ERROR",
    "DOOR_ERROR": "ERROR",
    "RAIN_SENSOR_ERROR": "ERROR",
    "PACKAGE_SENSOR_ERROR": "ERROR",
}

# 하위 호환: FRAMES는 더 이상 전체 비트맵 dict가 아님
FRAMES = {}

_cache_cell = None
_cache_data = None


def _import_cell(cell):
    if cell == "r1c1":
        from assets.oled_cells.r1c1 import DATA
        return DATA
    if cell == "r1c2":
        from assets.oled_cells.r1c2 import DATA
        return DATA
    if cell == "r1c3":
        from assets.oled_cells.r1c3 import DATA
        return DATA
    if cell == "r1c4":
        from assets.oled_cells.r1c4 import DATA
        return DATA
    if cell == "r2c1":
        from assets.oled_cells.r2c1 import DATA
        return DATA
    if cell == "r2c2":
        from assets.oled_cells.r2c2 import DATA
        return DATA
    if cell == "r2c3":
        from assets.oled_cells.r2c3 import DATA
        return DATA
    if cell == "r2c4":
        from assets.oled_cells.r2c4 import DATA
        return DATA
    return None


def clear_bitmap_cache():
    """비트맵 셀 캐시·모듈 해제 (부팅 중 RAM 확보용)."""
    global _cache_cell, _cache_data
    if _cache_cell is not None:
        mod_name = "assets.oled_cells." + _cache_cell
        if mod_name in sys.modules:
            try:
                del sys.modules[mod_name]
            except Exception:
                pass
    _cache_data = None
    _cache_cell = None
    gc.collect()


def get_bitmap(frame_name):
    """프레임 비트맵 1장만 로드. 이전 셀은 해제해 RAM을 확보한다."""
    global _cache_cell, _cache_data
    cell = _FRAME_CELL.get(frame_name)
    if cell is None:
        return None
    if _cache_cell == cell and _cache_data is not None:
        return _cache_data

    clear_bitmap_cache()

    data = _import_cell(cell)
    if data is None:
        return None
    _cache_cell = cell
    _cache_data = data
    return data


def draw_face(fb, kind):
    """128x64 framebuf에 간단한 로봇 고양이 얼굴 (비트맵 없을 때 fallback)."""
    fb.fill(0)
    fb.rect(32, 8, 64, 48, 1)
    fb.line(40, 8, 36, 0, 1)
    fb.line(40, 8, 48, 8, 1)
    fb.line(88, 8, 92, 0, 1)
    fb.line(88, 8, 80, 8, 1)
    fb.rect(24, 20, 8, 16, 1)
    fb.rect(96, 20, 8, 16, 1)

    if kind in ("IDLE", "BOOT"):
        fb.fill_rect(44, 22, 12, 12, 1)
        fb.fill_rect(72, 22, 12, 12, 1)
        fb.hline(58, 44, 12, 1)
        fb.pixel(60, 44, 0)
        fb.pixel(66, 44, 0)
    elif kind in ("HAPPY", "WELCOME_1", "WELCOME_3", "PACKAGE_PICKED"):
        fb.line(44, 30, 50, 24, 1)
        fb.line(50, 24, 56, 30, 1)
        fb.line(72, 30, 78, 24, 1)
        fb.line(78, 24, 84, 30, 1)
        fb.line(58, 44, 64, 48, 1)
        fb.line(64, 48, 70, 44, 1)
    elif kind in ("WELCOME_2", "WELCOME_4", "CLOSING"):
        fb.line(44, 22, 56, 28, 1)
        fb.line(72, 28, 84, 22, 1)
        fb.hline(54, 46, 20, 1)
    elif kind in ("WARNING", "RAIN"):
        fb.hline(44, 24, 12, 1)
        fb.vline(50, 24, 10, 1)
        fb.hline(72, 24, 12, 1)
        fb.vline(78, 24, 10, 1)
        fb.hline(54, 46, 20, 1)
    elif kind == "LOCKOUT":
        fb.line(44, 22, 56, 34, 1)
        fb.line(56, 22, 44, 34, 1)
        fb.line(72, 22, 84, 34, 1)
        fb.line(84, 22, 72, 34, 1)
        fb.hline(54, 46, 20, 1)
    elif kind in ("DOOR_WAIT", "LISTENING", "THINKING"):
        fb.fill_rect(44, 22, 12, 12, 1)
        fb.fill_rect(72, 22, 12, 12, 1)
        fb.fill_rect(60, 42, 8, 4, 1)
    elif kind == "PACKAGE":
        fb.rect(48, 28, 16, 16, 1)
        fb.rect(64, 28, 16, 16, 1)
        fb.hline(54, 52, 20, 1)
    elif kind in ("ERROR", "AI_OFFLINE"):
        fb.line(44, 22, 56, 34, 1)
        fb.line(56, 22, 44, 34, 1)
        fb.line(72, 22, 84, 34, 1)
        fb.line(84, 22, 72, 34, 1)
        fb.pixel(64, 46, 1)
    else:
        fb.fill_rect(44, 22, 12, 12, 1)
        fb.fill_rect(72, 22, 12, 12, 1)
        fb.pixel(64, 46, 1)

    label = kind[:10] if kind else ""
    try:
        fb.text(label, 0, 56, 1)
    except Exception:
        pass
