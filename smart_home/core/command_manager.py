class CommandManager:
    def __init__(self, logger=None):
        self._handlers = {}
        self._logger = logger

    def register(self, command_name, handler):
        self._handlers[command_name] = handler

    def execute(self, command_name, data=None):
        handler = self._handlers.get(command_name)
        if handler is None:
            return {
                "success": False,
                "command": command_name,
                "message": "Unknown command",
                "data": {},
            }
        try:
            result = handler(data or {})
            if not isinstance(result, dict):
                result = {
                    "success": True,
                    "command": command_name,
                    "message": "OK",
                    "data": {},
                }
            result.setdefault("command", command_name)
            result.setdefault("success", True)
            result.setdefault("message", "OK")
            result.setdefault("data", {})
            return result
        except Exception as exc:
            if self._logger:
                self._logger.error("CMD", "%s: %s" % (command_name, exc))
            return {
                "success": False,
                "command": command_name,
                "message": str(exc),
                "data": {},
            }

    def list_commands(self):
        return list(self._handlers.keys())
