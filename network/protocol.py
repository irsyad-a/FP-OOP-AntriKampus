"""Konstanta dan format pesan sesuai protocol.md."""
import json

DEFAULT_PORT = 5050
MAX_REQUEST_BYTES = 4096


class QueueError(Exception):
    """Kesalahan yang boleh dikirim ke client."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def encode(message):
    return (json.dumps(message) + "\n").encode("utf-8")


def decode(raw):
    try:
        message = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        raise QueueError("INVALID_JSON", "Request is not valid JSON")
    if not isinstance(message, dict):
        raise QueueError("INVALID_REQUEST", "Request must be a JSON object")
    return message


def error_response(code, message):
    return {"ok": False, "error": code, "message": message}
