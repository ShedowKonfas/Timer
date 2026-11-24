import time


class ClockMode:
    """Общая логика отсчёта: пауза через accumulated + perf_counter."""

    title = ""

    def __init__(self):
        self.running = False
        self.started_at = 0.0
        self.accumulated = 0.0

    def elapsed(self):
        if self.running:
            return self.accumulated + (time.perf_counter() - self.started_at)
        return self.accumulated

    def start(self):
        if self.running:
            return
        self.running = True
        self.started_at = time.perf_counter()

    def stop(self):
        if not self.running:
            return
        self.accumulated = self.elapsed()
        self.running = False

    def reset(self):
        self.running = False
        self.accumulated = 0.0

    @property
    def value(self):
        return self.elapsed()

    @property
    def finished(self):
        return False


class Stopwatch(ClockMode):
    title = "СЕКУНДОМЕР"


class CountdownTimer(ClockMode):
    """Таймер с подходами: работа → перерыв → работа ..."""

    title = "ТАЙМЕР"

    def __init__(self, duration=60.0, repeats=1, rest=0.0):
        super().__init__()
        self.duration = duration
        self.repeats = max(1, int(repeats))
        self.rest = rest
        self.phase = "work"
        self.completed = 0
        self.done = False

    @property
    def target(self):
        return self.rest if self.phase == "rest" else self.duration

    @property
    def value(self):
        return max(0.0, self.target - self.elapsed())

    @property
    def finished(self):
        return self.value <= 0.0

    def start(self):
        if self.running:
            return
        if self.done:
            self.reset()
        elif self.finished:
            self.next_phase()
        self.running = True
        self.started_at = time.perf_counter()

    def reset(self):
        super().reset()
        self.phase = "work"
        self.completed = 0
        self.done = False

    def next_phase(self):
        """Переход к следующей фазе. True — все подходы завершены."""
        if self.phase == "work":
            self.completed += 1
            if self.completed >= self.repeats:
                self.phase = "work"
                self.accumulated = self.duration
                self.done = True
                self.running = False
                return True
            self.phase = "rest" if self.rest > 0 else "work"
        else:
            self.phase = "work"
        self.accumulated = 0.0
        self.started_at = time.perf_counter()
        return False
