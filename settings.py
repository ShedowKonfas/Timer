import json
import os
from pathlib import Path

ACTIONS = ("start", "stop", "reset", "menu")
DEFAULT_HOTKEYS = {"start": "f1", "stop": "f2", "reset": "f3", "menu": "f4"}
DEFAULT_DURATION = 60.0
DEFAULT_REPEATS = 1
DEFAULT_REST = 0.0
DEFAULT_PINNED = True
ACTION_TITLES = {"start": "Старт", "stop": "Стоп", "reset": "Сброс", "menu": "Меню"}

SETTINGS_PATH = (
    Path(os.environ.get("APPDATA") or Path.home()) / "SpeedrunTimer" / "settings.json"
)


def normalize_hotkey(value):
    return "".join(str(value).lower().split())


def parse_duration(text, allow_zero=False):
    if isinstance(text, (int, float)):
        seconds = float(text)
        if seconds <= 0 and not allow_zero:
            raise ValueError("Время должно быть больше нуля")
        return seconds
    parts = str(text).strip().split(":")
    if not 1 <= len(parts) <= 3:
        raise ValueError("Формат: ММ:СС или ЧЧ:ММ:СС")
    numbers = []
    for part in parts:
        if not part.strip().isdigit():
            raise ValueError("Только цифры через двоеточие")
        numbers.append(int(part))
    if any(n < 0 for n in numbers):
        raise ValueError("Отрицательное время")
    if len(numbers) > 1 and any(n >= 60 for n in numbers[1:]):
        raise ValueError("Секунды и минуты — до 59")
    if len(numbers) == 1:
        seconds = numbers[0]
    elif len(numbers) == 2:
        seconds = numbers[0] * 60 + numbers[1]
    else:
        seconds = numbers[0] * 3600 + numbers[1] * 60 + numbers[2]
    if seconds == 0 and not allow_zero:
        raise ValueError("Время должно быть больше нуля")
    return float(seconds)


def format_duration(seconds):
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _read_payload():
    try:
        raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _parse_timer_settings(raw, base):
    """Снимок режима и параметров: last_run или состояние таймера."""
    if not isinstance(raw, dict):
        return None
    mode = raw.get("mode")
    if mode not in ("stopwatch", "timer"):
        return None
    result = {"mode": mode}
    try:
        result["duration"] = parse_duration(raw.get("duration"))
    except (TypeError, ValueError):
        result["duration"] = base["duration"]
    try:
        repeats = int(raw.get("repeats"))
        if repeats >= 1:
            result["repeats"] = repeats
        else:
            result["repeats"] = base["repeats"]
    except (TypeError, ValueError):
        result["repeats"] = base["repeats"]
    try:
        result["rest"] = parse_duration(raw.get("rest"), allow_zero=True)
    except (TypeError, ValueError):
        result["rest"] = base["rest"]
    return result


def _parse_state(raw, base):
    state = _parse_timer_settings(raw, base)
    if state is None:
        return None
    try:
        state["elapsed"] = max(0.0, float(raw.get("elapsed", 0.0)))
    except (TypeError, ValueError):
        state["elapsed"] = 0.0
    if state["mode"] == "timer":
        phase = raw.get("phase")
        state["phase"] = phase if phase in ("work", "rest") else "work"
        try:
            completed = max(0, int(raw.get("completed", 0)))
        except (TypeError, ValueError):
            completed = 0
        state["completed"] = min(completed, state["repeats"])
        state["done"] = bool(raw.get("done", False))
    return state


def load_settings():
    settings = {
        "hotkeys": dict(DEFAULT_HOTKEYS),
        "duration": DEFAULT_DURATION,
        "repeats": DEFAULT_REPEATS,
        "rest": DEFAULT_REST,
        "pinned": DEFAULT_PINNED,
        "state": None,
        "last_run": None,
    }
    raw = _read_payload()

    saved_hotkeys = raw.get("hotkeys", {})
    if not isinstance(saved_hotkeys, dict):
        saved_hotkeys = {}
    for action in ACTIONS:
        value = saved_hotkeys.get(action)
        if isinstance(value, str) and value.strip():
            settings["hotkeys"][action] = normalize_hotkey(value)
    try:
        settings["duration"] = parse_duration(raw["duration"])
    except (KeyError, TypeError, ValueError):
        pass
    try:
        repeats = int(raw["repeats"])
        if repeats >= 1:
            settings["repeats"] = repeats
    except (KeyError, TypeError, ValueError):
        pass
    try:
        settings["rest"] = parse_duration(raw["rest"], allow_zero=True)
    except (KeyError, TypeError, ValueError):
        pass
    if isinstance(raw.get("pinned"), bool):
        settings["pinned"] = raw["pinned"]
    settings["state"] = _parse_state(raw.get("state"), settings)
    settings["last_run"] = _parse_timer_settings(raw.get("last_run"), settings)
    return settings


def save_settings(settings):
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = _read_payload()
    payload.update({
        "hotkeys": dict(settings["hotkeys"]),
        "duration": format_duration(settings["duration"]),
        "repeats": int(settings["repeats"]),
        "rest": format_duration(settings["rest"]),
        "pinned": bool(settings.get("pinned", DEFAULT_PINNED)),
    })
    for key in ("state", "last_run"):
        value = settings.get(key)
        if value is None:
            payload.pop(key, None)
        else:
            payload[key] = dict(value)
    SETTINGS_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
