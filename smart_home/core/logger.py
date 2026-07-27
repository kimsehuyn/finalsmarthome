import time


def _now_ms():
    try:
        return time.ticks_ms()
    except AttributeError:
        return int(time.time() * 1000)


class Logger:
    def __init__(self, min_level="DEBUG"):
        self._levels = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40}
        self._min = self._levels.get(min_level, 10)

    def _emit(self, level, tag, message):
        if self._levels.get(level, 0) < self._min:
            return
        ts = _now_ms()
        print("[%08d][%s][%s] %s" % (ts, level, tag, message))

    def debug(self, tag, message):
        self._emit("DEBUG", tag, message)

    def info(self, tag, message):
        self._emit("INFO", tag, message)

    def warning(self, tag, message):
        self._emit("WARNING", tag, message)

    def error(self, tag, message):
        self._emit("ERROR", tag, message)
