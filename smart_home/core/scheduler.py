import time


class Scheduler:
    def __init__(self):
        self._tasks = []

    def every(self, interval_ms, callback, name=None):
        self._tasks.append(
            {
                "interval_ms": interval_ms,
                "callback": callback,
                "name": name or "task",
                "last_ms": time.ticks_ms(),
            }
        )

    def update(self, now_ms):
        for task in self._tasks:
            if time.ticks_diff(now_ms, task["last_ms"]) >= task["interval_ms"]:
                task["last_ms"] = now_ms
                try:
                    task["callback"](now_ms)
                except Exception:
                    raise
