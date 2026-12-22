"""Окно для ввода одного SQL-запроса и просмотра ответа."""

import tkinter as tk
from pathlib import Path

from main import FOLDER, main

BG = "#151820"
PANEL = "#202532"
TEXT = "#eef1fa"
MUTED = "#abb5cc"
ACCENT = "#9bb6ff"
ERROR = "#ff9999"


def window(folder: Path = FOLDER) -> tk.Tk:
    root = tk.Tk()
    root.title("SQL для CSV")
    root.geometry("800x560")
    root.minsize(500, 360)
    root.configure(bg=BG, padx=20, pady=16)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=2)
    root.rowconfigure(3, weight=3)

    def label(title: str) -> tk.Label:
        return tk.Label(root, text=title, bg=BG, fg=TEXT, font=("Sans", 12, "bold"))

    def panel(row: int) -> tk.Text:
        frame = tk.Frame(root, bg=PANEL)
        frame.grid(row=row, sticky="nsew", pady=(8, 0))
        box = tk.Text(
            frame,
            width=1,
            height=2,
            bg=PANEL,
            fg=TEXT,
            insertbackground=TEXT,
            font=("DejaVu Sans Mono", 11),
            padx=14,
            pady=12,
            spacing1=3,
            relief="flat",
            highlightthickness=0,
            wrap="none",
            undo=row == 1,
        )
        horizontal = tk.Scrollbar(frame, orient="horizontal", command=box.xview)
        vertical = tk.Scrollbar(frame, command=box.yview)
        horizontal.pack(side="bottom", fill="x")
        vertical.pack(side="right", fill="y")
        box.configure(xscrollcommand=horizontal.set, yscrollcommand=vertical.set)
        box.pack(fill="both", expand=True)
        return box

    label("SQL-запрос").grid(row=0, sticky="w")
    editor = panel(1)
    status = label("Результат")
    status.grid(row=2, sticky="w", pady=(16, 0))
    result = panel(3)

    def show(title: str, message: str, color: str) -> None:
        status.configure(text=title, fg=color)
        result.configure(
            state="normal",
            fg=ERROR if color == ERROR else TEXT,
            wrap="word" if color == ERROR else "none",
        )
        result.delete("1.0", "end")
        result.insert("1.0", message)
        result.configure(state="disabled")
        result.xview_moveto(0)
        result.yview_moveto(0)

    def run(event=None) -> str:
        try:
            ok, message = main(folder, editor.get("1.0", "end-1c"))
            if ok:
                count = message.count("\n") - 1
                show(f"Результат · строк: {count}", message, ACCENT)
            else:
                show("Ошибка", message, ERROR)
        except OSError as error:
            show("Ошибка", f"Не удалось записать output.txt: {error.strerror}", ERROR)
        return "break"

    tk.Button(
        root,
        text="Выполнить   Ctrl+Enter",
        command=run,
        bg=ACCENT,
        fg=BG,
        activebackground="#c4d5ff",
        relief="flat",
        cursor="hand2",
        font=("Sans", 10, "bold"),
        padx=12,
        pady=5,
    ).grid(row=0, sticky="e")
    editor.bind("<Control-Return>", run)
    show("Результат", "Нажмите «Выполнить», чтобы увидеть результат запроса.", MUTED)
    try:
        editor.insert("1.0", (folder / "input.txt").read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        pass
    except (OSError, UnicodeError) as error:
        show("Ошибка", f"Не удалось прочитать input.txt: {error}", ERROR)
    editor.focus_set()
    return root


if __name__ == "__main__":
    window().mainloop()
