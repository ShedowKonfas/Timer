# AGENTS.md — Timer
## Назначение
Таймер/секундомер: Tkinter-оверлей поверх всех окон, стартовое меню выбора режима, хоткеи F1/F2/F3/F4/Esc (настраиваются), иконка в трее, перетаскивание мышью.
## Карта файлов
- `main.py` — `SpeedrunTimer`, окно, меню режимов, окно настроек, трей, очередь команд; `ModeMenu`, `SettingsWindow`.
- `modes.py` — `Stopwatch` и `CountdownTimer` с подходами/перерывами, состояние `running/accumulated` на `time.perf_counter()`.
- `settings.py` — хоткеи, время подхода, повторы, перерыв, `%APPDATA%\SpeedrunTimer\settings.json`.
- `icons.py` — монохромные иконки на Tk Canvas и иконка трея через Pillow.
- `notify.py` — Windows toast-уведомления о подходе/перерыве через `winotify`.
- `requirements.txt` — `keyboard` (импорт опциональный), `pystray`, `Pillow`, `winotify`.
- `start1.cmd` — бесконсольный запуск через `pythonw`; `strt.bat` — с консолью.
- `exe.cmd`, `main.spec` — сборка PyInstaller; `timer.ahk` — `Ctrl+F7` → `start1.cmd`.
- `README.md`, `AGENTS.md` — документация.
## Запуск и тесты
```bat
python -m venv venv
venv\Scripts\pip install -r requirements.txt
start1.cmd
```
Автотестов нет и без запроса не добавляем. Проверка вручную: выбор режима, подходы/перерывы, старт/пауза/сброс, F4/кнопка/трей, настройки хоткеев, выход.
## Соглашения
- Подсказки — на русском; новые хоткеи только по просьбе.
- Команды из потока `keyboard` класть в `queue.Queue`, не трогать Tkinter из чужого потока.
- Время считать через `time.perf_counter()`, вывод — целыми миллисекундами.
## Подводные камни
- Окно без системных кнопок (`overrideredirect` + `-topmost`), выход по Esc.
- Хоткеи могут перехватываться другими программами.
- `exe.cmd` ставит PyInstaller без pin версии; spec собирает другой вариант.
## Запреты
- Не удалять файлы и папки без явного разрешения пользователя.
- Не трогать системные файлы и глобальные хоткеи ОС.
- Не выдумывать тесты, не менять код/requirements/конфиги при работе с документацией.
- Не делать commit/push без явной просьбы.
