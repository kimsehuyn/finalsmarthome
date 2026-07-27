import config


class DisplayManager:
    """OLED 상태와 StateStore 동기화. 알림이 없을 때 IDLE 유지.
    문이 열린 동안에는 HAPPY 표정 고정.
    """

    def __init__(self, oled, state_store, notification_manager=None, logger=None):
        self._oled = oled
        self._store = state_store
        self._notify = notification_manager
        self._logger = logger

    def update(self, now_ms):
        if self._oled is None:
            return
        try:
            ok = self._oled.is_ok()
            self._store.update_health("oled", ok, self._oled.get_error_count())
            if not ok:
                return

            # 알림 중이면 NotificationManager가 표정 담당
            if self._notify is not None and self._notify.is_active():
                frame = self._oled.get_current_frame()
                if frame:
                    self._store.set_path("devices", "oled_frame", frame)
                return

            door = self._store.get_path("devices", "door")
            if door in ("OPEN", "OPENING_FAST"):
                self._oled.show_frame_if_changed("HAPPY")
                self._store.set_path("devices", "oled_frame", "HAPPY")
            else:
                frame = self._oled.get_current_frame()
                if frame:
                    self._store.set_path("devices", "oled_frame", frame)
        except Exception as exc:
            if self._logger:
                self._logger.error("DISPLAY", exc)
            self._store.update_health("oled", False)
