"""Tool implementations. Each function takes an ``AppContext`` and returns the response
envelope (``{"ok": true, ...}`` or ``{"ok": false, "error": {...}}``).

``server.py`` only registers these with MCP; the logic and tests live here.
"""
