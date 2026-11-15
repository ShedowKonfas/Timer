import queue
import time
import tkinter as tk

try:
    import keyboard
except ImportError:  # приложение останется работоспособным, но без хоткеев
    keyboard = None


class SpeedrunTimer:
    """Полупрозрачный оверлей-таймер для спидран-забегов."""

    WINDOW_WIDTH = 400
    WINDOW_HEIGHT = 150
    MARGIN_RIGHT = 10
    MARGIN_TOP = 30
    UPDATE_INTERVAL_MS = 10

    def __init__(self, root):
        self.root = root
        self.root.title("Speedrun Timer")
        self.root.overrideredirect(True)  # убираем заголовок окна
        self.root.configure(bg="black", cursor="fleur")
        self.root.attributes("-alpha", 0.8)    # полупрозрачное окно
        self.root.attributes("-topmost", True)  # окно поверх остальных

        # Состояние таймера
        self.running = False
        self.started_at = 0.0    # показания perf_counter в момент старта
        self.accumulated = 0.0   # накопленное время до текущего запуска
        self._after_id = None

        # Хоткеи выполняются в потоке библиотеки keyboard, а Tkinter
        # не потокобезопасен, поэтому команды кладём в очередь,
        # а разбираем их в главном потоке.
        self._commands = queue.Queue()
        self._hotkeys = []

        # Смещение курсора при перетаскивании окна
        self._drag_x = 0
        self._drag_y = 0

        self.position_window()
        self.create_widgets()
        self.bind_events()
        self.setup_hotkeys()
        self.poll_commands()

        self.root.protocol("WM_DELETE_WINDOW", self.quit)

    def position_window(self):
        # Правый верхний угол экрана
        x = self.root.winfo_screenwidth() - self.WINDOW_WIDTH - self.MARGIN_RIGHT
        y = self.MARGIN_TOP
        self.root.geometry(
            f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}+{x}+{y}"
        )

    def create_widgets(self):
        self.time_label = tk.Label(
            self.root,
            text=self.format_time(0.0),
            font=("Consolas", 36),
            fg="white",
            bg="black",
            cursor="fleur",
        )
        self.time_label.pack(pady=20)

        self.instructions_label = tk.Label(
            self.root,
            text="F1 - Старт | F2 - Стоп | F3 - Сброс | Esc - Выход",
            font=("Arial", 9),
            fg="gray",
            bg="black",
            cursor="fleur",
        )
        self.instructions_label.pack()

    def bind_events(self):
        # События дочерних виджетов всплывают к окну, поэтому
        # перетаскивание работает за любую точку окна.
        self.root.bind("<ButtonPress-1>", self.start_move)
        self.root.bind("<B1-Motion>", self.on_move)
        self.root.bind("<Escape>", self.quit)

    def start_move(self, event):
        self.root.focus_force()  # чтобы работал Esc
        self._drag_x = event.x
        self._drag_y = event.y

    def on_move(self, event):
        deltax = event.x - self._drag_x
        deltay = event.y - self._drag_y
        x = self.root.winfo_x() + deltax
        y = self.root.winfo_y() + deltay
        self.root.geometry(f"+{x}+{y}")

    def setup_hotkeys(self):
        if keyboard is None:
            self.instructions_label.config(
                text="Модуль keyboard не установлен — хоткеи недоступны"
            )
            return

        try:
            # Колбэки только кладут команду в очередь — это безопасно
            # вызывать из любого потока.
            self._hotkeys = [
                keyboard.add_hotkey("f1", self._commands.put, args=("start",)),
                keyboard.add_hotkey("f2", self._commands.put, args=("stop",)),
                keyboard.add_hotkey("f3", self._commands.put, args=("reset",)),
            ]
        except Exception as exc:  # например, хук заблокирован системой
            self.instructions_label.config(text=f"Хоткеи недоступны: {exc}")

    def poll_commands(self):
        try:
            while True:
                self.handle_command(self._commands.get_nowait())
        except queue.Empty:
            pass
        self.root.after(20, self.poll_commands)

    def handle_command(self, command):
        if command == "start":
            self.start_timer()
        elif command == "stop":
            self.stop_timer()
        elif command == "reset":
            self.reset_timer()

    def elapsed(self):
        if self.running:
            return self.accumulated + (time.perf_counter() - self.started_at)
        return self.accumulated

    def start_timer(self):
        if self.running:
            return
        self.running = True
        self.started_at = time.perf_counter()
        self._cancel_tick()
        self.tick()

    def stop_timer(self):
        if not self.running:
            return
        self.accumulated += time.perf_counter() - self.started_at
        self.running = False
        self._cancel_tick()
        self.display_time(self.accumulated)

    def reset_timer(self):
        self.running = False
        self.accumulated = 0.0
        self._cancel_tick()
        self.display_time(0.0)

    def tick(self):
        if not self.running:
            return
        self.display_time(self.elapsed())
        self._after_id = self.root.after(self.UPDATE_INTERVAL_MS, self.tick)

    def _cancel_tick(self):
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None

    def display_time(self, seconds):
        self.time_label.config(text=self.format_time(seconds))

    @staticmethod
    def format_time(seconds):
        # Точное форматирование через целые миллисекунды:
        # так не бывает кадров вида .1000 или .999 из-за погрешности float.
        total_ms = int(seconds * 1000)
        hours, rest = divmod(total_ms, 3_600_000)
        minutes, rest = divmod(rest, 60_000)
        secs, millis = divmod(rest, 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"

    def quit(self, event=None):
        self._cancel_tick()
        if keyboard is not None:
            # Снимаем именно свои хоткеи, затем останавливаем слушатель.
            for remove_hotkey in self._hotkeys:
                try:
                    remove_hotkey()
                except KeyError:
                    pass
            self._hotkeys.clear()
            try:
                keyboard.unhook_all()
            except Exception:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    SpeedrunTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
