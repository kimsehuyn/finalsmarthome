class EventQueue:
    def __init__(self, max_size=24, logger=None):
        self._max = max_size
        self._items = []
        self._logger = logger
        self._dropped = 0

    def push(self, event):
        if event is None:
            return False
        if "priority" not in event:
            event["priority"] = 0
        if len(self._items) >= self._max:
            if not self._drop_lowest():
                self._dropped += 1
                if self._logger:
                    self._logger.warning("EVENT", "queue full, rejected")
                return False
        self._items.append(event)
        return True

    def _drop_lowest(self):
        if not self._items:
            return False
        lowest_i = 0
        lowest_p = self._items[0].get("priority", 0)
        for i in range(1, len(self._items)):
            p = self._items[i].get("priority", 0)
            if p < lowest_p:
                lowest_p = p
                lowest_i = i
        if self._logger:
            ev = self._items[lowest_i]
            self._logger.warning(
                "EVENT",
                "dropped low-priority %s" % ev.get("type"),
            )
        self._items.pop(lowest_i)
        self._dropped += 1
        return True

    def pop(self):
        if not self._items:
            return None
        return self._items.pop(0)

    def has_items(self):
        return len(self._items) > 0

    def clear(self):
        self._items = []

    def size(self):
        return len(self._items)

    def dropped_count(self):
        return self._dropped
