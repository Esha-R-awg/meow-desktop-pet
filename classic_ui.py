"""
Classic dark-mode chat window (fallback if you prefer a normal app window).

Run:  python classic_ui.py
"""

import threading
from pathlib import Path

from tkinter import messagebox

import customtkinter as ctk

import safety
from assistant import SYSTEM_PROMPT, run_agent, trim

ICON = Path(__file__).resolve().parent / "assets" / "icon.ico"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Virtual Assistant")
        self.geometry("560x680")
        self.minsize(420, 480)
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.busy = False
        safety.set_confirm_handler(self.ask_confirm)

        self.chat = ctk.CTkTextbox(self, wrap="word", font=("Segoe UI", 14))
        self.chat.pack(fill="both", expand=True, padx=12, pady=(12, 6))
        self.chat.configure(state="disabled")

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=(0, 12))
        self.entry = ctk.CTkEntry(bar, placeholder_text="Type a command and press Enter...", height=42)
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry.bind("<Return>", self.send)
        self.button = ctk.CTkButton(bar, text="Send", width=84, height=42, command=self.send)
        self.button.pack(side="right")

        self.add("Assistant", "What would you like me to do?")
        self.entry.focus()
        try:
            self.after(250, lambda: self.iconbitmap(str(ICON)))
        except Exception:
            pass

    def ask_confirm(self, question):
        """Called from the worker thread; shows a Yes/No box on the main thread and waits."""
        done = threading.Event()
        box = {"answer": False}

        def ask():
            box["answer"] = messagebox.askyesno("Meow", question)
            done.set()

        self.after(0, ask)
        done.wait(timeout=180)
        return box["answer"]

    def add(self, who, text):
        self.chat.configure(state="normal")
        self.chat.insert("end", f"{who}: {text}\n\n")
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def send(self, event=None):
        text = self.entry.get().strip()
        if not text or self.busy:
            return
        self.entry.delete(0, "end")
        self.add("You", text)
        self.busy = True
        self.button.configure(state="disabled", text="...")
        self.messages.append({"role": "user", "content": text})
        threading.Thread(target=self.work, daemon=True).start()

    def work(self):
        try:
            reply = run_agent(self.messages)
        except Exception as e:
            reply = f"I could not reach the model. Is Ollama running? ({e})"
        self.after(0, self.finish, reply or "Done.")

    def finish(self, reply):
        trim(self.messages)
        self.add("Assistant", reply)
        self.busy = False
        self.button.configure(state="normal", text="Send")
        self.entry.focus()


if __name__ == "__main__":
    App().mainloop()