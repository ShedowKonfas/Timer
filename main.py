import queue
import threading
import tkinter as tk

try:
    import keyboard
except ImportError:  # приложение останется работоспособным, но без хоткеев
    keyboard = None

try:
    import winsound
except ImportError:  # не Windows или без звука
    winsound = None

from icons import draw_icon, icon_path
from modes import CountdownTimer, Stopwatch
from notify import repeats_word, show as show_notification
from settings import (
    ACTIONS,
    ACTION_TITLES,
    format_duration,
    load_settings,
    normalize_hotkey,
    parse_duration,
    save_settings,
)

BG = "#0b0b0d"
FG = "#f2f2f2"
MUTED = "#8b8b91"
ERROR = "#e08b8b"


def bind_click(widget, callback):
    widget.bind("<Button-1>", lambda event: callback())
    for child in widget.winfo_children():
        bind_click(child, callback)


class ModeMenu:
    """Меню выбора режима: стартовое и по кнопке/хоткею."""

    def __init__(self, parent, mode_key, on_select, on_cancel):
        self.on_select = on_select
        self.on_cancel = on_cancel
        self.initial = False

        self.window = tk.Toplevel(parent)
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.configure(bg=BG, cursor="fleur")
        self.window.resizable(False, False)
        self.window.bind("<Escape>", self.cancel)

        head = tk.Frame(self.window, bg=BG, cursor="fleur")
        tk.Label(head, text="ВЫБЕРИТЕ РЕЖИМ", font=("Segoe UI", 9, "bold"),
                 fg=MUTED, bg=BG, cursor="fleur").pack(side="left", pady=(10, 0))
        close_button = tk.Canvas(head, width=20, height=20, bg=BG,
                                 highlightthickness=0, cursor="hand2")
        draw_icon(close_button, "close", 20)
        close_button.bind("<Button-1>", self.cancel)
        close_button.pack(side="right", pady=(8, 0))
        head.pack(fill="x", padx=12)

        cards = tk.Frame(self.window, bg=BG, cursor="fleur")
        cards.pack(padx=12, pady=(10, 6))
        self.card("stopwatch", "Секундомер", "счёт вверх", mode_key, cards)
        self.card("timer", "Таймер", "обратный отсчёт + сигнал", mode_key, cards)

        tk.Label(self.window, text="Настройки времени — в окне таймера",
                 font=("Segoe UI", 8), fg=MUTED, bg=BG, cursor="fleur").pack(
                     padx=14, pady=(2, 10), anchor="w")

    def card(self, key, title, description, active_key, parent):
        active = key == active_key
        card = tk.Frame(parent, bg="#16161a" if active else "#101013",
                        highlightthickness=1,
                        highlightbackground=FG if active else "#303036",
                        cursor="hand2")
        icon = tk.Canvas(card, width=44, height=44, bg=card["bg"],
                         highlightthickness=0, cursor="hand2")
        draw_icon(icon, key, 44)
        icon.pack(side="left", padx=(10, 8), pady=10)
        text = tk.Frame(card, bg=card["bg"], cursor="hand2")
        tk.Label(text, text=title, font=("Segoe UI", 12, "bold"), fg=FG,
                 bg=card["bg"], cursor="hand2").pack(anchor="w")
        tk.Label(text, text=description, font=("Segoe UI", 8), fg=MUTED,
                 bg=card["bg"], cursor="hand2").pack(anchor="w")
        text.pack(side="left")
        card.pack(side="left", padx=(0, 8) if key == "stopwatch" else 0)
        bind_click(card, lambda: self.select(key))

    def show(self, initial=False):
        self.initial = initial
        self.window.update_idletasks()
        width = self.window.winfo_reqwidth()
        height = self.window.winfo_reqheight()
        x = (self.window.winfo_screenwidth() - width) // 2
        y = max(20, (self.window.winfo_screenheight() - height) // 3)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
        self.window.deiconify()
        self.window.focus_force()

    def select(self, key):
        self.on_select(key)

    def cancel(self, event=None):
        self.on_cancel()


class SettingsWindow:
    def __init__(self, parent, hotkeys, on_save, on_close):
        self.on_save = on_save
        self.on_close = on_close
        self.vars = {action: tk.StringVar(value=hotkeys[action])
                     for action in ACTIONS}
        self.status_var = tk.StringVar()

        self.window = tk.Toplevel(parent)
        self.window.title("Настройки")
        self.window.configure(bg=BG)
        self.window.resizable(False, False)
        self.window.attributes("-topmost", True)
        self.window.bind("<Escape>", self.close)
        self.window.protocol("WM_DELETE_WINDOW", self.close)

        tk.Label(self.window, text="ХОТКЕИ", font=("Segoe UI", 9, "bold"),
                 fg=MUTED, bg=BG).pack(anchor="w", padx=16, pady=(14, 8))
        for action in ACTIONS:
            row = tk.Frame(self.window, bg=BG)
            tk.Label(row, text=ACTION_TITLES[action], font=("Segoe UI", 10),
                     fg=FG, bg=BG, width=8, anchor="w").pack(side="left")
            tk.Entry(row, textvariable=self.vars[action], width=18,
                     font=("Consolas", 11), fg=FG, bg="#1e1e22",
                     insertbackground=FG, relief="flat").pack(side="left")
            row.pack(fill="x", padx=16, pady=3)

        tk.Label(self.window, text="Например: ctrl+shift+s. Клавиши не должны повторяться",
                 font=("Segoe UI", 8), fg=MUTED, bg=BG).pack(
                     anchor="w", padx=16, pady=(6, 0))
        tk.Label(self.window, textvariable=self.status_var, font=("Segoe UI", 9),
                 fg=ERROR, bg=BG).pack(anchor="w", padx=16, pady=(4, 0))

        buttons = tk.Frame(self.window, bg=BG)
        tk.Button(buttons, text="Сохранить", command=self.save, font=("Segoe UI", 9),
                  fg=FG, bg="#24242a", activebackground="#32323a",
                  relief="flat", width=12).pack(side="right", padx=(6, 0), pady=14)
        tk.Button(buttons, text="Отмена", command=self.close, font=("Segoe UI", 9),
                  fg=MUTED, bg="#16161a", activebackground="#24242a",
                  relief="flat", width=10).pack(side="right", pady=14)
        buttons.pack(fill="x", padx=16)

    def save(self):
        values = {action: normalize_hotkey(self.vars[action].get())
                  for action in ACTIONS}
        if any(not value for value in values.values()):
            self.status_var.set("Заполните все поля")
            return
        if len(set(values.values())) != len(values):
            self.status_var.set("Хоткеи должны быть разными")
            return
        try:
            self.on_save(values)
        except Exception as exc:
            self.status_var.set(str(exc) or "Не удалось применить хоткеи")
            return
        self.close()

    def close(self, event=None):
        self.on_close()


class SpeedrunTimer:
    """Оверлей: окно, трей, хоткеи и переключение режимов."""

    WINDOW_WIDTH = 360
    WINDOW_HEIGHT = 220
    MARGIN_RIGHT = 10
    MARGIN_TOP = 30
    UPDATE_INTERVAL_MS = 10

    def __init__(self, root):
        stored = load_settings()
        self.hotkeys = stored["hotkeys"]
        self.duration = stored["duration"]
        self.repeats = stored["repeats"]
        self.rest = stored["rest"]
        minutes, seconds = divmod(int(self.duration), 60)
        self.minutes_var = tk.StringVar(value=str(minutes))
        self.seconds_var = tk.StringVar(value=f"{seconds:02d}")
        self.repeats_var = tk.StringVar(value=str(self.repeats))
        self.rest_var = tk.StringVar(value=format_duration(self.rest))
        self.timer_error_var = tk.StringVar()
        self.mode_key = "stopwatch"
        self.mode = Stopwatch()
        self._ready = False
        self._after_id = None
        self._menu = None
        self._settings_window = None
        self._tray_icon = None
        self._drag_active = False
        self._drag_x = 0
        self._drag_y = 0

        # Команды из потока keyboard/трея кладём в очередь,
        # Tkinter трогаем только из главного потока.
        self._commands = queue.Queue()
        self._hotkey_removers = {}

        self.root = root
        self.root.title("Speedrun Timer")
        try:
            self.root.iconbitmap(str(icon_path()))
        except (tk.TclError, OSError):
            pass
        self.root.overrideredirect(True)
        self.root.configure(bg=BG, cursor="fleur")
        self.root.attributes("-alpha", 0.88)
        self.root.attributes("-topmost", True)

        self.position_window()
        self.create_widgets()
        self.bind_events()
        self.apply_hotkeys(self.hotkeys)
        self.poll_commands()
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.setup_tray()

        self.root.withdraw()
        self.open_mode_menu(initial=True)

    def position_window(self):
        x = self.root.winfo_screenwidth() - self.WINDOW_WIDTH - self.MARGIN_RIGHT
        self.root.geometry(
            f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}+{x}+{self.MARGIN_TOP}"
        )

    def create_widgets(self):
        header = tk.Frame(self.root, bg=BG, cursor="fleur")
        self.mode_label = tk.Label(header, text=self.mode.title,
                                   font=("Segoe UI", 9, "bold"), fg=MUTED,
                                   bg=BG, cursor="fleur")
        self.mode_label.pack(side="left")

        self.close_button = tk.Canvas(header, width=24, height=24, bg=BG,
                                      highlightthickness=0, cursor="hand2")
        draw_icon(self.close_button, "close", 24)
        self.close_button.bind("<Button-1>", lambda event: self.quit())
        self.close_button.pack(side="right", padx=(6, 0))

        self.settings_button = tk.Canvas(header, width=24, height=24, bg=BG,
                                         highlightthickness=0, cursor="hand2")
        draw_icon(self.settings_button, "settings", 24)
        self.settings_button.bind("<Button-1>", lambda event: self.open_settings())
        self.settings_button.pack(side="right")

        self.menu_button = tk.Canvas(header, width=24, height=24, bg=BG,
                                     highlightthickness=0, cursor="hand2")
        draw_icon(self.menu_button, "menu", 24)
        self.menu_button.bind("<Button-1>", lambda event: self.open_mode_menu())
        self.menu_button.pack(side="right", padx=(0, 6))
        self._controls = {self.close_button, self.settings_button, self.menu_button}
        header.pack(fill="x", padx=14, pady=(12, 0))

        self.time_label = tk.Label(self.root, text=self.format_time(0.0),
                                   font=("Consolas", 36), fg=FG, bg=BG,
                                   cursor="fleur")
        self.time_label.pack(pady=(4, 0))

        self.timer_settings = tk.Frame(self.root, bg=BG, cursor="fleur")
        self.timer_entries = []
        fields = (
            ("Мин", self.minutes_var, 3, 0, 99),
            ("Сек", self.seconds_var, 3, 0, 59),
            ("Повт.", self.repeats_var, 3, 1, 99),
        )
        for column, (title, variable, width, low, high) in enumerate(fields):
            tk.Label(self.timer_settings, text=title, font=("Segoe UI", 8),
                     fg=MUTED, bg=BG, cursor="fleur").grid(
                         row=0, column=column, sticky="w", padx=(0, 6))
            initial = variable.get()
            spin = tk.Spinbox(self.timer_settings, textvariable=variable,
                              width=width, font=("Consolas", 10), fg=FG,
                              bg="#1e1e22", buttonbackground="#24242a",
                              insertbackground=FG, relief="flat", justify="center")
            spin.config(values=tuple(range(low, high + 1)))
            variable.set(initial)
            spin.grid(row=1, column=column, sticky="w", padx=(0, 6), pady=(2, 0))
            spin.bind("<Up>", lambda event, v=variable, lo=low, hi=high:
                      self.spin_value(event, v, 1, lo, hi))
            spin.bind("<Down>", lambda event, v=variable, lo=low, hi=high:
                      self.spin_value(event, v, -1, lo, hi))
            spin.bind("<Return>", lambda event: self.apply_timer_settings())
            spin.bind("<FocusOut>", lambda event: self.apply_timer_settings())
            self.timer_entries.append(spin)

        tk.Label(self.timer_settings, text="Перерыв", font=("Segoe UI", 8),
                 fg=MUTED, bg=BG, cursor="fleur").grid(
                     row=0, column=3, sticky="w", padx=(0, 6))
        rest_entry = tk.Entry(self.timer_settings, textvariable=self.rest_var,
                              width=8, font=("Consolas", 10), fg=FG,
                              bg="#1e1e22", insertbackground=FG, relief="flat",
                              justify="center")
        rest_entry.grid(row=1, column=3, sticky="w", padx=(0, 6), pady=(2, 0))
        rest_entry.bind("<Return>", lambda event: self.apply_timer_settings())
        rest_entry.bind("<FocusOut>", lambda event: self.apply_timer_settings())
        self.timer_entries.append(rest_entry)
        self._controls.update(self.timer_entries)
        self.timer_error_label = tk.Label(self.root, textvariable=self.timer_error_var,
                                          font=("Segoe UI", 8), fg=ERROR, bg=BG,
                                          cursor="fleur")

        self.hint_label = tk.Label(self.root, font=("Segoe UI", 8), fg=MUTED,
                                   bg=BG, cursor="fleur")
        self.hint_label.pack(pady=(4, 10))

    def bind_events(self):
        self.root.bind("<ButtonPress-1>", self.start_move)
        self.root.bind("<B1-Motion>", self.on_move)
        self.root.bind("<ButtonRelease-1>", self.end_move)
        self.root.bind("<Escape>", self.quit)

    def start_move(self, event):
        if event.widget in self._controls:
            return
        self.root.focus_force()
        self._drag_active = True
        self._drag_x = event.x
        self._drag_y = event.y

    def on_move(self, event):
        if not self._drag_active:
            return
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    def end_move(self, event=None):
        self._drag_active = False

    def apply_hotkeys(self, hotkeys):
        previous = self.hotkeys
        self.clear_hotkeys()
        self.hotkeys = dict(hotkeys)
        if keyboard is None:
            self.update_hint()
            return
        try:
            for action, key in self.hotkeys.items():
                self._hotkey_removers[action] = keyboard.add_hotkey(
                    key, self._commands.put, args=((action,),)
                )
        except Exception as exc:
            self.clear_hotkeys()
            self.hotkeys = dict(previous)
            if keyboard is not None:
                for action, key in self.hotkeys.items():
                    self._hotkey_removers[action] = keyboard.add_hotkey(
                        key, self._commands.put, args=((action,),)
                    )
            self.update_hint()
            raise RuntimeError(exc) from exc
        self.update_hint()

    def clear_hotkeys(self):
        for remove in self._hotkey_removers.values():
            try:
                remove()
            except KeyError:
                pass
        self._hotkey_removers.clear()

    def update_hint(self):
        if keyboard is None:
            self.hint_label.config(text="Модуль keyboard не установлен — хоткеи недоступны")
            return
        parts = [f"{self.hotkeys[action].upper()} {ACTION_TITLES[action]}"
                 for action in ACTIONS]
        self.hint_label.config(text=" | ".join(parts))

    def setup_tray(self):
        try:
            import pystray

            from icons import tray_image

            menu = pystray.Menu(
                pystray.MenuItem(
                    "Секундомер", lambda: self._commands.put(("mode", "stopwatch")),
                    checked=lambda item: self.mode_key == "stopwatch",
                ),
                pystray.MenuItem(
                    "Таймер", lambda: self._commands.put(("mode", "timer")),
                    checked=lambda item: self.mode_key == "timer",
                ),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(
                    "Настройки", lambda: self._commands.put(("settings",))
                ),
                pystray.MenuItem("Выход", lambda: self._commands.put(("quit",))),
            )
            self._tray_icon = pystray.Icon(
                "speedrun_timer", tray_image(), "Speedrun Timer", menu
            )
            threading.Thread(target=self._tray_icon.run, daemon=True).start()
        except Exception:
            # Трей — необязательная часть: без pystray/Pillow приложение работает.
            self._tray_icon = None

    def poll_commands(self):
        try:
            while True:
                self.handle_command(self._commands.get_nowait())
        except queue.Empty:
            pass
        self.root.after(20, self.poll_commands)

    def handle_command(self, command):
        action = command[0]
        if action == "start":
            self.start()
        elif action == "stop":
            self.stop()
        elif action == "reset":
            self.reset()
        elif action == "menu":
            self.open_mode_menu()
        elif action == "settings":
            self.open_settings()
        elif action == "mode":
            self.set_mode(command[1])
        elif action == "quit":
            self.quit()

    def open_mode_menu(self, initial=False):
        if self._menu is not None:
            self._menu.window.lift()
            self._menu.window.focus_force()
            return
        self._menu = ModeMenu(
            self.root, self.mode_key,
            on_select=self.set_mode,
            on_cancel=self.quit if initial else self.close_mode_menu,
        )
        self._menu.show(initial=initial)

    def close_mode_menu(self):
        if self._menu is not None:
            self._menu.window.destroy()
            self._menu = None

    def open_settings(self):
        if self._settings_window is not None:
            self._settings_window.window.lift()
            self._settings_window.window.focus_force()
            return
        self._settings_window = SettingsWindow(
            self.root, self.hotkeys, on_save=self.apply_settings,
            on_close=self.close_settings,
        )

    def close_settings(self):
        if self._settings_window is not None:
            self._settings_window.window.destroy()
            self._settings_window = None

    def apply_settings(self, hotkeys):
        self.apply_hotkeys(hotkeys)
        self.save_current_settings()

    def save_current_settings(self):
        save_settings({
            "hotkeys": self.hotkeys,
            "duration": self.duration,
            "repeats": self.repeats,
            "rest": self.rest,
        })

    def set_timer_entries_state(self, state):
        for entry in self.timer_entries:
            entry.config(state=state)

    def spin_value(self, event, variable, delta, low, high):
        try:
            current = int(variable.get())
        except ValueError:
            current = low
        variable.set(str(min(max(current + delta, low), high)))
        self.apply_timer_settings(show_error=False)
        return "break"

    def apply_timer_settings(self, show_error=True):
        if self.mode_key != "timer":
            return True
        try:
            minutes = int(self.minutes_var.get())
            seconds = int(self.seconds_var.get())
            duration = float(minutes * 60 + seconds)
            if duration <= 0:
                raise ValueError("Время должно быть больше 0")
            raw_repeats = self.repeats_var.get().strip()
            if not raw_repeats.isdigit() or int(raw_repeats) < 1:
                raise ValueError("Повторы — целое число от 1")
            repeats = int(raw_repeats)
            rest = parse_duration(self.rest_var.get(), allow_zero=True)
        except ValueError as exc:
            if show_error:
                self.timer_error_var.set(str(exc))
            return False

        self.duration = duration
        self.repeats = repeats
        self.rest = rest
        self.mode.duration = duration
        self.mode.repeats = repeats
        self.mode.rest = rest
        if not self.mode.running and not self.mode.done:
            self.mode.reset()
        self.timer_error_var.set("")
        self.update_mode_label()
        self.display_time()
        self.save_current_settings()
        return True

    def update_mode_label(self):
        if self.mode_key == "timer" and self.mode.done:
            text = f"{self.mode.title} · ГОТОВО"
        elif self.mode_key == "timer" and self.mode.phase == "rest":
            text = f"{self.mode.title} · ПЕРЕРЫВ"
        elif self.mode_key == "timer":
            number = min(self.mode.completed + 1, self.mode.repeats)
            text = f"{self.mode.title} · {number}/{self.mode.repeats}"
        else:
            text = self.mode.title
        self.mode_label.config(text=text)

    def set_mode(self, key):
        self._cancel_tick()
        self.mode_key = key
        if key == "timer":
            self.mode = CountdownTimer(self.duration, self.repeats, self.rest)
            self.timer_settings.pack(fill="x", padx=14, pady=(2, 0))
            self.timer_error_label.pack(anchor="w", padx=14)
            self.set_timer_entries_state("normal")
            self.timer_error_var.set("")
            self.apply_timer_settings(show_error=False)
        else:
            self.mode = Stopwatch()
            self.timer_settings.pack_forget()
            self.timer_error_label.pack_forget()
        self.update_mode_label()
        self.display_time()
        self.close_mode_menu()
        if not self._ready:
            self._ready = True
            self.root.deiconify()
            self.root.focus_force()

    def start(self):
        if not self._ready:
            return
        if self.mode_key == "timer" and not self.apply_timer_settings():
            return
        self.mode.start()
        self.set_timer_entries_state("disabled")
        self._cancel_tick()
        self.update_mode_label()
        self.tick()

    def stop(self):
        if not self._ready:
            return
        self.mode.stop()
        self.set_timer_entries_state("normal")
        self._cancel_tick()
        self.display_time()

    def reset(self):
        if not self._ready:
            return
        self._cancel_tick()
        self.mode.reset()
        self.set_timer_entries_state("normal")
        self.update_mode_label()
        self.display_time()

    def tick(self):
        if not self.mode.running:
            return
        self.display_time()
        if self.mode.finished:
            self.play_signal()
            self.notify_phase_end()
            if self.mode_key == "timer":
                done = self.mode.next_phase()
                if done:
                    self.set_timer_entries_state("normal")
                    self.update_mode_label()
                    self.display_time()
                    return
            self.update_mode_label()
            self.display_time()
        self._after_id = self.root.after(self.UPDATE_INTERVAL_MS, self.tick)

    def notify_phase_end(self):
        if self.mode_key != "timer":
            return
        mode = self.mode
        if mode.phase == "work":
            remaining = mode.repeats - (mode.completed + 1)
            if remaining == 0:
                show_notification(
                    "Таймер завершён",
                    f"Все {repeats_word(mode.repeats)} выполнены.",
                )
            elif mode.rest > 0:
                show_notification(
                    "Подход завершён",
                    f"Перерыв {format_duration(mode.rest)}. "
                    f"Осталось {repeats_word(remaining)}.",
                )
            else:
                show_notification(
                    "Подход завершён",
                    f"Следующий подход сразу. Осталось {repeats_word(remaining)}.",
                )
        else:
            remaining = mode.repeats - mode.completed
            show_notification(
                "Перерыв завершён",
                f"Следующий подход. Осталось {repeats_word(remaining)}.",
            )

    def play_signal(self):
        if winsound is None:
            return
        try:
            winsound.PlaySound("SystemExclamation",
                               winsound.SND_ALIAS | winsound.SND_ASYNC)
        except Exception:
            try:
                winsound.MessageBeep()
            except Exception:
                pass

    def _cancel_tick(self):
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None

    def display_time(self):
        self.time_label.config(text=self.format_time(self.mode.value))

    @staticmethod
    def format_time(seconds):
        # Целые миллисекунды: так не бывает кадров .1000 или .999.
        total_ms = int(seconds * 1000)
        hours, rest = divmod(total_ms, 3_600_000)
        minutes, rest = divmod(rest, 60_000)
        secs, millis = divmod(rest, 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"

    def quit(self, event=None):
        self._cancel_tick()
        self.close_mode_menu()
        self.close_settings()
        self.clear_hotkeys()
        if keyboard is not None:
            try:
                keyboard.unhook_all()
            except Exception:
                pass
        if self._tray_icon is not None:
            self._tray_icon.stop()
        self.root.destroy()


def main():
    root = tk.Tk()
    SpeedrunTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
