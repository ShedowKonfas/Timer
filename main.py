import tkinter as tk
import keyboard
import time
import threading

class SpeedrunTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("Speedrun Timer")
        self.root.geometry("300x150")
        self.root.attributes("-alpha", 0.8)  # Полупрозрачное окно
        self.root.attributes("-topmost", True)  # Окно поверх других окон
        
        # Убираем заголовок окна
        self.root.overrideredirect(True)
        
        # Стилизация окна
        self.root.configure(bg='black')
        
        # Переменные для перемещения окна
        self.x = 0
        self.y = 0
        
        # Размещаем в правом верхнем углу
        self.position_window()
        
        # Переменные состояния
        self.running = False
        self.start_time = 0
        self.elapsed_time = 0
        
        # Создаем элементы интерфейса
        self.create_widgets()
        
        # Назначаем горячие клавиши
        self.setup_hotkeys()
        
        # Привязываем события для перемещения
        self.bind_movement_events()
        
    
    def position_window(self):
        # Получаем размеры экрана
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Устанавливаем позицию окна в правом верхнем углу
        window_width = 400  # Ширина окна
        window_height = 150  # Высота окна
        x_position = screen_width - window_width - 10  # Отступ 10 пикселей от правого края
        y_position = 30  # Отступ 30 пикселей от верхнего края
        
        self.root.geometry(f"{window_width}x{window_height}+{x_position}+{y_position}")
    
    def bind_movement_events(self):
        # Привязываем обработчики событий для перемещения окна
        self.time_label.bind("<ButtonPress-1>", self.start_move)
        self.time_label.bind("<B1-Motion>", self.on_move)
    
        self.instructions_label.bind("<ButtonPress-1>", self.start_move)
        self.instructions_label.bind("<B1-Motion>", self.on_move)
        
    def start_move(self, event):
        self.x = event.x
        self.y = event.y
        
    def on_move(self, event):
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.root.winfo_x() + deltax
        y = self.root.winfo_y() + deltay
        self.root.geometry(f"+{x}+{y}")
    
    def create_widgets(self):
        # Метка для отображения времени
        self.time_label = tk.Label(
            self.root, 
            text="00:00:00.000", 
            font=("Consolas", 36), 
            fg="white", 
            bg="black",
            cursor="fleur"
        )
        self.time_label.pack(pady=20)
        
        # Метка с инструкциями
        self.instructions_label = tk.Label(
            self.root, 
            text="F1 - Старт | F2 - Стоп | F3 - Сброс",
            font=("Arial", 10),
            fg="gray",
            bg="black",
            cursor="fleur"
        )
        self.instructions_label.pack()
        
    def setup_hotkeys(self):
        # Назначаем горячие клавиши в отдельном потоке
        threading.Thread(target=self._setup_hotkeys_thread, daemon=True).start()
        
    def _setup_hotkeys_thread(self):
        keyboard.add_hotkey('f1', self.start_timer)
        keyboard.add_hotkey('f2', self.stop_timer)
        keyboard.add_hotkey('f3', self.reset_timer)
        
    def start_timer(self):
        if not self.running:
            self.running = True
            self.start_time = time.time() - (self.elapsed_time if self.elapsed_time > 0 else 0)
            self.update_timer()
            
    def stop_timer(self):
        if self.running:
            self.running = False
            self.elapsed_time = time.time() - self.start_time
            
    def reset_timer(self):
        self.running = False
        self.elapsed_time = 0
        self.time_label.config(text="00:00:00.000")
        
    def update_timer(self):
        if self.running:
            current_time = time.time() - self.start_time
            self.elapsed_time = current_time
            self.display_time(current_time)
            self.root.after(10, self.update_timer)
            
    def display_time(self, time_in_seconds):
        # Форматируем время в HH:MM:SS.mmm
        hours = int(time_in_seconds // 3600)
        minutes = int((time_in_seconds % 3600) // 60)
        seconds = int(time_in_seconds % 60)
        milliseconds = int((time_in_seconds % 1) * 1000)
        
        time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"
        self.time_label.config(text=time_str)

if __name__ == "__main__":
    root = tk.Tk()
    app = SpeedrunTimer(root)
    root.mainloop()
