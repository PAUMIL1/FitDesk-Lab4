import json
import tkinter as tk
from datetime import date, datetime, timedelta
from pathlib import Path
import requests
from tkinter import messagebox, ttk

DATA_FILE = Path(__file__).with_name("workout_data.json")


class FitnessTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FitDesk — план и журнал тренировок")
        self.root.geometry("850x760")
        self.data = self._load_data()
        self.weekly_goal = self.data["weekly_goal"]
        self.workouts = self.data["workouts"]
        self._create_menu()
        self._create_widgets()
        self._update_progress()

    def _create_menu(self):
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="Выход", command=self.root.destroy)
        menu.add_cascade(label="Файл", menu=file_menu)
        view_menu = tk.Menu(menu, tearoff=False)
        view_menu.add_command(
            label="Компактное окно", command=lambda: self._set_size(760, 700)
        )
        view_menu.add_command(
            label="Обычное окно", command=lambda: self._set_size(850, 760)
        )
        view_menu.add_command(
            label="Широкое окно", command=lambda: self._set_size(1000, 850)
        )
        menu.add_cascade(label="Вид", menu=view_menu)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="О программе", command=self._show_about)
        menu.add_cascade(label="Справка", menu=help_menu)
        self.root.config(menu=menu)

    def _create_widgets(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        goal = ttk.LabelFrame(main, text="Цель на неделю", padding=10)
        goal.pack(fill=tk.X, pady=(0, 10))
        self.goal_text = ttk.Label(goal, text="")
        self.goal_text.pack(side=tk.LEFT, padx=(0, 14))
        self.goal_entry = ttk.Entry(goal, width=8)
        self.goal_entry.insert(0, str(self.weekly_goal))
        self.goal_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(goal, text="Задать цель", command=self._set_goal).pack(side=tk.LEFT)

        exercise = ttk.LabelFrame(main, text="Поиск упражнений по API", padding=10)
        exercise.pack(fill=tk.X, pady=(0, 10))
        search_row = ttk.Frame(exercise)
        search_row.pack(fill=tk.X)
        self.search_entry = ttk.Entry(search_row)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(
            search_row, text="Найти", command=self._search_exercises
        ).pack(side=tk.LEFT, padx=(8, 0))
        self.api_result = tk.Text(exercise, height=5, wrap=tk.WORD)
        self.api_result.pack(fill=tk.X, pady=(8, 0))
        self.api_result.insert(tk.END, "Введите название упражнения для поиска.")

        record = ttk.LabelFrame(main, text="Записать тренировку", padding=10)
        record.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(record, text="Вид тренировки:").grid(row=0, column=0, sticky=tk.W)
        self.kind_entry = ttk.Entry(record, width=28)
        self.kind_entry.grid(row=0, column=1, padx=6, sticky=tk.W)
        ttk.Label(record, text="Минут:").grid(row=0, column=2, padx=(12, 0))
        self.minutes_entry = ttk.Entry(record, width=8)
        self.minutes_entry.grid(row=0, column=3, padx=6)
        ttk.Button(record, text="Сохранить", command=self._log_workout).grid(
            row=0, column=4, padx=(8, 0)
        )

        history = ttk.LabelFrame(main, text="Последние тренировки", padding=10)
        history.pack(fill=tk.BOTH, expand=True)
        self.progress_label = ttk.Label(history, text="")
        self.progress_label.pack(anchor=tk.W, pady=(0, 8))
        self.progress = ttk.Progressbar(history, maximum=100)
        self.progress.pack(fill=tk.X, pady=(0, 8))
        self.workout_list = tk.Listbox(history, height=8)
        self.workout_list.pack(fill=tk.BOTH, expand=True)

    def _set_goal(self):
        self.weekly_goal = int(self.goal_entry.get())
        self._save_data()
        self._update_progress()

    def _search_exercises(self):
        query = self.search_entry.get().strip()
        if not query:
            messagebox.showwarning("Поиск", "Введите название упражнения.")
            return
        self.api_result.delete("1.0", tk.END)
        try:
            response = requests.get(
                "https://wger.de/api/v2/exerciseinfo/",
                params={"limit": 100}, timeout=8,
            )
            response.raise_for_status()
            exercises = response.json().get("results", [])
            matches = []
            for exercise in exercises:
                name = exercise.get("name", "")
                description = exercise.get("description", "")
                if query.casefold() in f"{name} {description}".casefold():
                    matches.append((name, description))
            if not matches:
                self.api_result.insert(tk.END, "Упражнения не найдены.")
                return
            for name, description in matches[:5]:
                clean_description = description.replace("<p>", "").replace("</p>", " ")
                self.api_result.insert(
                    tk.END, f"{name or 'Упражнение'}\n{clean_description[:220]}\n\n"
                )
        except requests.RequestException as error:
            messagebox.showerror(
                "Ошибка API", f"Не удалось получить данные. Проверьте соединение.\n{error}"
            )
    def _log_workout(self):
        minutes = int(self.minutes_entry.get())
        kind = self.kind_entry.get().strip()
        self.workouts.append({
            "kind": kind, "minutes": minutes,
            "date": date.today().isoformat(),
        })
        self._save_data()
        self._update_progress()

    def _update_progress(self):
        week_start = (date.today() - timedelta(days=6)).isoformat()
        recent = [item for item in self.workouts if item.get("date", "") >= week_start]
        count = len(recent)
        percent = min(100, int(count * 100 / max(self.weekly_goal, 1)))
        self.goal_text.config(text=f"Выполнено тренировок: {count} / {self.weekly_goal}")
        self.progress_label.config(text=f"Недельная цель: {percent}%")
        self.progress["value"] = percent
        self.workout_list.delete(0, tk.END)
        for item in reversed(self.workouts[-10:]):
            self.workout_list.insert(
                tk.END, f"{item.get('date', '')} — {item['kind']} — {item['minutes']} мин"
            )

    def _load_data(self):
        try:
            with DATA_FILE.open("r", encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError:
            return {"weekly_goal": 3, "workouts": []}

    def _save_data(self):
        self.data["weekly_goal"] = self.weekly_goal
        self.data["workouts"] = self.workouts
        with DATA_FILE.open("w", encoding="utf-8") as file:
            json.dump(self.data, file, ensure_ascii=False, indent=2)

    def _set_size(self, width, height):
        self.root.geometry(f"{width}x{height}")

    def _show_about(self):
        messagebox.showinfo(
            "О программе", "FitDesk — журнал тренировок. Лабораторная работа № 4."
        )


if __name__ == "__main__":
    window = tk.Tk()
    FitnessTrackerApp(window)
    window.mainloop()
