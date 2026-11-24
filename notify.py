"""Windows toast-уведомления о подходах и перерывах."""

try:
    from winotify import Notification
except ImportError:  # не Windows или без winotify
    Notification = None

APP_ID = "SpeedrunTimer"


def repeats_word(number):
    if number % 10 == 1 and number % 100 != 11:
        return f"{number} подход"
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return f"{number} подхода"
    return f"{number} подходов"


def show(title, message):
    if Notification is None:
        return False
    try:
        Notification(
            app_id=APP_ID,
            title=title,
            msg=message,
            duration="short",
        ).show()
        return True
    except Exception:
        return False
