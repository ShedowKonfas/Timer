import json
import os
from pathlib import Path

ACTIONS = ("start", "stop", "reset", "menu")
DEFAULT_HOTKEYS = {"start": "f1", "stop": "f2", "reset": "f3", "menu": "f4"}
DEFAULT_DURATION = 60.0
DEFAULT_REPEATS = 1
DEFAULT_REST = 0.0
ACTION_TITLES = {"start": "Старт", "stop": "Стоп", "reset": "Сброс", "menu": "Меню"}

SETTINGS_PATH = (
    Path(os.environ.get("APPDATA") or Path.home()) / "SpeedrunTimer" / "settings.json"
)


def normalize_hotkey(value):
    return "".join(str(value).lower().split())


def parse_duration(text, allow_zero=False):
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


def load_settings():
    settings = {
        "hotkeys": dict(DEFAULT_HOTKEYS),
        "duration": DEFAULT_DURATION,
        "repeats": DEFAULT_REPEATS,
        "rest": DEFAULT_REST,
    }
    try:
        raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return settings
    if not isinstance(raw, dict):
        return settings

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
    return settings


def save_settings(settings):
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "hotkeys": dict(settings["hotkeys"]),
        "duration": format_duration(settings["duration"]),
        "repeats": int(settings["repeats"]),
        "rest": format_duration(settings["rest"]),
    }
    SETTINGS_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
