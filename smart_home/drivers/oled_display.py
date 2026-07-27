import gc
import sys
import time

try:
    from machine import SoftI2C, Pin
except ImportError:
    SoftI2C = None
    Pin = None

try:
    import framebuf
except ImportError:
    framebuf = None


class OLEDDisplay:
    def __init__(
        self,
        sda,
        scl,
        width=128,
        height=64,
        address=None,
        freq=400000,
        contrast=180,
        logger=None,
    ):
        self._logger = logger
        self._width = width
        self._height = height
        self._last_error = None
        self._error_count = 0
        self._ok = False
        self._display = None
        self._current_frame = None
        self._anim_frames = None
        self._anim_i = 0
        self._anim_interval = 250
        self._anim_loop = False
        self._anim_next = None
        self._address = address
        self._get_bitmap = None
        self._draw_face = None
        try:
            if SoftI2C is None:
                raise RuntimeError("SoftI2C unavailable")
            if "lib" not in sys.path:
                sys.path.append("lib")
            import ssd1306
            # 부팅 시 비트맵 셀(~6KB+) 로드 금지 — draw_face만 (OOM 방지)
            from assets.oled_frames import draw_face

            self._draw_face = draw_face
            self._get_bitmap = None  # 첫 show_frame에서 지연 바인딩

            gc.collect()
            i2c = SoftI2C(sda=Pin(sda), scl=Pin(scl), freq=freq)
            if address is None:
                found = i2c.scan()
                for cand in (0x3C, 0x3D):
                    if cand in found:
                        address = cand
                        break
                if address is None and found:
                    for a in found:
                        if a not in (0x27, 0x3F):
                            address = a
                            break
                if address is None:
                    raise RuntimeError("OLED not found on I2C")
            self._address = address
            self._display = ssd1306.SSD1306_I2C(width, height, i2c, addr=address)
            try:
                self._display.contrast(contrast)
            except Exception:
                pass
            self._ok = True
            # 가벼운 BOOT (비트맵 없이)
            try:
                self._draw_face(self._display, "BOOT")
                self._display.show()
                self._current_frame = "BOOT"
            except Exception:
                pass
            gc.collect()
        except Exception as exc:
            self._last_error = str(exc)
            self._error_count += 1
            if self._logger:
                self._logger.error("OLED", exc)

    def clear(self):
        if not self._ok:
            return False
        try:
            self._display.fill(0)
            self._display.show()
            return True
        except Exception as exc:
            return self._fail(exc)

    def _ensure_bitmap_loader(self):
        if self._get_bitmap is not None:
            return
        try:
            from assets.oled_frames import get_bitmap

            self._get_bitmap = get_bitmap
        except Exception:
            self._get_bitmap = None

    def show_frame(self, frame_name):
        if not self._ok:
            return False
        try:
            self._anim_frames = None
            used_bitmap = False
            self._ensure_bitmap_loader()
            if self._get_bitmap is not None and framebuf is not None:
                try:
                    gc.collect()
                    bitmap = self._get_bitmap(frame_name)
                    if bitmap is not None:
                        fb = framebuf.FrameBuffer(
                            bitmap, self._width, self._height, framebuf.MONO_VLSB
                        )
                        self._display.blit(fb, 0, 0)
                        used_bitmap = True
                        del fb
                except MemoryError:
                    if self._logger:
                        self._logger.error("OLED", "bitmap OOM, draw_face fallback")
                    try:
                        from assets.oled_frames import clear_bitmap_cache

                        clear_bitmap_cache()
                    except Exception:
                        pass
                    gc.collect()
                except Exception as exc:
                    if self._logger:
                        self._logger.error("OLED", "bitmap fail: %s" % exc)
                    gc.collect()

            if not used_bitmap:
                if self._draw_face is None:
                    raise RuntimeError("no draw_face")
                self._draw_face(self._display, frame_name)

            self._display.show()
            self._current_frame = frame_name
            return True
        except Exception as exc:
            return self._fail(exc)

    def show_frame_if_changed(self, frame_name):
        if frame_name == self._current_frame and self._anim_frames is None:
            return True
        return self.show_frame(frame_name)

    def start_animation(self, animation_name, frame_interval_ms, loop=False):
        from assets.oled_frames import WELCOME_FRAMES

        if animation_name == "WELCOME":
            frames = WELCOME_FRAMES
        else:
            frames = [animation_name]
        self._anim_frames = frames
        self._anim_i = 0
        self._anim_interval = frame_interval_ms
        self._anim_loop = loop
        self._anim_next = time.ticks_ms()
        self.show_frame(frames[0])

    def stop_animation(self):
        self._anim_frames = None

    def update(self, now_ms):
        if not self._ok or self._anim_frames is None:
            return
        if time.ticks_diff(now_ms, self._anim_next) < 0:
            return
        self._anim_i += 1
        if self._anim_i >= len(self._anim_frames):
            if self._anim_loop:
                self._anim_i = 0
            else:
                self._anim_frames = None
                return
        self.show_frame(self._anim_frames[self._anim_i])
        self._anim_next = time.ticks_add(now_ms, self._anim_interval)

    def show_text(self, text, x=0, y=0):
        if not self._ok:
            return False
        try:
            self._display.text(str(text), x, y, 1)
            self._display.show()
            return True
        except Exception as exc:
            return self._fail(exc)

    def set_contrast(self, value):
        if self._ok:
            try:
                self._display.contrast(value)
            except Exception as exc:
                self._fail(exc)

    def power_on(self):
        if self._ok:
            try:
                self._display.poweron()
            except Exception:
                pass

    def power_off(self):
        if self._ok:
            try:
                self._display.poweroff()
            except Exception:
                pass

    def _fail(self, exc):
        self._last_error = str(exc)
        self._error_count += 1
        self._ok = False
        if self._logger:
            self._logger.error("OLED", exc)
        return False

    def get_current_frame(self):
        return self._current_frame

    def is_ok(self):
        return self._ok

    def get_last_error(self):
        return self._last_error

    def get_error_count(self):
        return self._error_count
