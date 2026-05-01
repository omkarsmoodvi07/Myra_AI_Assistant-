import customtkinter as ctk
import tkinter as tk
import threading
import keyboard
import os
from tkinter import filedialog, ttk

class SpotlightOverlay:
    def __init__(self, root, ai_callback):
        self.root = root
        self.ai_callback = ai_callback
        self.attached_file_path = None

        self.overlay = tk.Toplevel(root)
        self.overlay.withdraw()
        self.overlay.overrideredirect(True)
        self.overlay.attributes('-topmost', True)
        self.overlay.attributes('-alpha', 0.95)
        self.overlay.configure(bg="#1E1E2E")

        screen_width = self.overlay.winfo_screenwidth()
        self.w = 750
        self.h_collapsed = 80
        self.h_expanded = 450
        self.x = (screen_width // 2) - (self.w // 2)
        self.y = 100
        self.overlay.geometry(f"{self.w}x{self.h_collapsed}+{self.x}+{self.y}")

        # ── TOP BAR CONTAINER ──
        self.top_bar = tk.Frame(self.overlay, bg="#1E1E2E", highlightbackground="#00E5FF", highlightthickness=2)
        self.top_bar.pack(fill="x", side="top")

        self.prompt_label = tk.Label(self.top_bar, text="✨ MYRA", font=("Segoe UI", 16, "bold"), bg="#1E1E2E", fg="#00E5FF")
        self.prompt_label.pack(side="left", padx=(20, 10))

        self.attach_btn = tk.Label(self.top_bar, text="+", font=("Segoe UI", 24), bg="#1E1E2E", fg="#FFFFFF", cursor="hand2")
        self.attach_btn.pack(side="left", padx=(0, 10))
        self.attach_btn.bind("<Button-1>", lambda e: self.attach_file())

        # ── INPUT AREA ──
        self.entry = tk.Text(self.top_bar, font=("Segoe UI", 14), bg="#1E1E2E", fg="#FFFFFF", insertbackground="#FFFFFF", relief="flat", wrap="word", height=2, width=1)
        self.entry.pack(side="left", fill="both", expand=True, padx=10, pady=15)

        # ── WHITE STOP BUTTON (Spotlight) ──
        self.stop_btn = tk.Label(self.top_bar, text="⏹", font=("Segoe UI", 18), bg="#1E1E2E", fg="#FFFFFF", cursor="hand2")
        self.stop_btn.pack(side="right", padx=15)
        self.stop_btn.bind("<Button-1>", lambda e: self.root.stop_generation())

        # ── RESPONSE AREA ──
        self.response_frame = tk.Frame(self.overlay, bg="#1E1E2E", highlightbackground="#00E5FF", highlightthickness=2)
        self.response_text = tk.Text(self.response_frame, font=("Segoe UI", 13), bg="#1E1E2E", fg="#FFFFFF", wrap="word", relief="flat", padx=20, pady=20, width=1)
        self.response_text.pack(fill="both", expand=True)

        # ── PERMANENT RESIZE GRIP ──
        self.resizer = tk.Label(self.overlay, text="◢", font=("Segoe UI", 12), bg="#1E1E2E", fg="#00E5FF", cursor="sizing")
        self.resizer.place(relx=1.0, rely=1.0, anchor="se")
        self.resizer.bind("<ButtonPress-1>", self.start_resize)
        self.resizer.bind("<B1-Motion>", self.do_resize)

        self.entry.bind("<Return>", self.process_command)
        self.entry.bind("<Escape>", lambda e: self.hide())
        
        self.top_bar.bind("<ButtonPress-1>", self.start_move)
        self.top_bar.bind("<B1-Motion>", self.do_move)

        threading.Thread(target=self.listen_for_hotkey, daemon=True).start()

    def start_resize(self, event):
        self._resize_start_x = event.x_root
        self._resize_start_y = event.y_root
        self._start_w = self.overlay.winfo_width()
        self._start_h = self.overlay.winfo_height()

    def do_resize(self, event):
        dx = event.x_root - self._resize_start_x
        dy = event.y_root - self._resize_start_y
        self.overlay.geometry(f"{max(400, self._start_w + dx)}x{max(80, self._start_h + dy)}")

    def start_move(self, event):
        self._x = event.x
        self._y = event.y

    def do_move(self, event):
        x = self.overlay.winfo_x() + (event.x - self._x)
        y = self.overlay.winfo_y() + (event.y - self._y)
        self.overlay.geometry(f"+{x}+{y}")

    def listen_for_hotkey(self):
        keyboard.add_hotkey('ctrl+space', self.show_from_thread)
        keyboard.add_hotkey('alt+space', self.hide_from_thread)
        keyboard.wait()

    def show_from_thread(self): self.root.after(0, self.show)
    def hide_from_thread(self): self.root.after(0, self.hide)

    def show(self):
        self.entry.delete('1.0', tk.END)
        self.root.create_new_chat()
        self.overlay.deiconify()
        self.entry.focus()

    def hide(self): self.overlay.withdraw()

    def expand_window(self):
        self.overlay.geometry(f"{self.overlay.winfo_width()}x{self.h_expanded}")
        self.response_frame.pack(fill="both", expand=True)

    def process_command(self, event):
        cmd = self.entry.get('1.0', tk.END).strip()
        if not cmd and not self.attached_file_path:
            self.hide()
            return "break"
        self.expand_window()
        self.entry.delete('1.0', tk.END)
        self.entry.insert('1.0', "Thinking...")
        threading.Thread(target=self.run_ai, args=(cmd, self.attached_file_path), daemon=True).start()
        return "break"

    def run_ai(self, command, file_path):
        self.root.after(0, lambda: self.root.add_message_bubble("You", command, file_path))
        def cb(m): self.root.after(0, lambda: self.response_text.insert(tk.END, f"⚙️ {m}\n"))
        resp = self.ai_callback(command, file_path, status_callback=cb, check_stop=lambda: False)
        self.root.after(0, lambda: [self.root.add_message_bubble("Myra", resp), self.response_text.insert(tk.END, f"\n✨ {resp}")])
        self.root.after(0, self.reset_ui)

    def reset_ui(self):
        self.entry.delete('1.0', tk.END)
        self.prompt_label.config(text="✨ MYRA")
        self.attached_file_path = None

    def attach_file(self):
        path = filedialog.askopenfilename()
        if path: self.attached_file_path = path

def attach_spotlight(root, ai_callback): return SpotlightOverlay(root, ai_callback)