import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, simpledialog
from PIL import Image, ImageTk
import threading
import os
import json
import urllib.request
import urllib.parse
import re
import shutil

class MyraUI(tk.Tk):
    def __init__(self, ai_callback):
        super().__init__()
        
        self.ai_callback = ai_callback 
        self.attached_file_path = None
        self.sessions = {}
        self.pinned_chats = set() 
        self.current_session = None
        self.chat_counter = 1
        self.is_processing = False 
        
        self.current_request_id = 0 
        self.last_user_prompt = ""
        self.last_user_attachment = None
        self.awaiting_correction = False

        self.history_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat_history.json")

        self.thinking_animation_frames = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.anim_index = 0
        self.thinking_active = False
        self.active_status_items = None

        self.title("MYRA - Autonomous AI Assistant")
        self.geometry("1100x750")
        self.minsize(800, 500)
        
        # Pure White Backgrounds
        self.configure(bg="#FFFFFF")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ════════════════════════════════════════════════════════
        # 1. SIDEBAR
        # ════════════════════════════════════════════════════════
        self.sidebar_frame = tk.Frame(self, width=330, bg="#F0F4F9")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_propagate(False)

        tk.Label(self.sidebar_frame, text="✨ MYRA", font=("Segoe UI", 24, "bold"), bg="#F0F4F9", fg="#1F1F1F").pack(pady=30, padx=20, anchor="w")

        self.new_chat_btn = tk.Button(self.sidebar_frame, text="+ New chat", command=self.create_new_chat, bg="#FFFFFF", fg="#1F1F1F", font=("Segoe UI", 12), relief="flat", bd=1, highlightbackground="#D1D5DA", cursor="hand2")
        self.new_chat_btn.pack(fill="x", padx=20, pady=10)

        tk.Label(self.sidebar_frame, text="Recent", font=("Segoe UI", 12, "bold"), bg="#F0F4F9", fg="#5F6368").pack(pady=(20, 5), padx=20, anchor="w")
        
        self.history_frame = tk.Frame(self.sidebar_frame, bg="#F0F4F9")
        self.history_frame.pack(fill="both", expand=True, padx=5)

        # ════════════════════════════════════════════════════════
        # 2. MAIN CHAT AREA [RIGID GRID LAYOUT]
        # ════════════════════════════════════════════════════════
        self.right_container = tk.Frame(self, bg="#FFFFFF")
        self.right_container.grid(row=0, column=1, sticky="nsew")
        self.right_container.grid_rowconfigure(0, weight=1) # Canvas gets extra space
        self.right_container.grid_rowconfigure(1, weight=0) # Bottom bar stays tight
        self.right_container.grid_columnconfigure(0, weight=1) # Canvas column
        self.right_container.grid_columnconfigure(1, weight=0) # Scrollbar column

        # CANVAS (TOP)
        self.chat_canvas = tk.Canvas(self.right_container, highlightthickness=0, bg="#FFFFFF")
        self.chat_canvas.grid(row=0, column=0, sticky="nsew")

        # SCROLLBAR VISIBLE
        self.scrollbar = tk.Scrollbar(self.right_container, command=self.chat_canvas.yview)
        self.scrollbar.grid(row=0, column=1, sticky="ns") 
        self.chat_canvas.configure(yscrollcommand=self.sync_scroll)

        # BOTTOM PANEL (BOTTOM) - Prevents text from sliding underneath
        self.bottom_panel = tk.Frame(self.right_container, bg="#FFFFFF")
        self.bottom_panel.grid(row=1, column=0, columnspan=2, sticky="ew", padx=40, pady=(10, 40))

        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.bg_path = os.path.join(current_dir, "background.jpg")
        
        self.bg_photo = None
        self.bg_id = None
        self.load_background()

        self.bubbles = [] 
        self.bubble_images = [] 
        self.current_y = 40

        self.chat_canvas.bind("<Configure>", self.on_canvas_resize)
        self.chat_canvas.bind_all("<MouseWheel>", self.on_mouse_wheel)

        # ════════════════════════════════════════════════════════
        # 3. BOTTOM INPUT AREA
        # ════════════════════════════════════════════════════════
        self.preview_frame = tk.Frame(self.bottom_panel, bg="#FFFFFF", highlightbackground="#D1D5DA", highlightthickness=1, bd=0)
        self.preview_label = tk.Label(self.preview_frame, bg="#FFFFFF", font=("Segoe UI", 11, "bold"), fg="#1F1F1F")
        self.preview_label.pack(side="left", padx=8, pady=8)
        self.preview_close = tk.Button(self.preview_frame, text="✕", font=("Segoe UI", 10), bg="#FFFFFF", fg="#5F6368", relief="flat", bd=0, command=self.remove_attachment, cursor="hand2")
        self.preview_close.pack(side="right", padx=8)

        self.input_container = tk.Frame(self.bottom_panel, bg="#FFFFFF", highlightbackground="#D1D5DA", highlightthickness=1, bd=0)
        self.input_container.pack(fill="x", side="bottom")

        self.attach_btn = tk.Label(self.input_container, text="+", font=("Segoe UI", 26), bg="#FFFFFF", fg="#5F6368", cursor="hand2")
        self.attach_btn.pack(side="left", padx=15)
        self.attach_btn.bind("<Button-1>", lambda e: self.attach_file())

        self.placeholder_text = "Ask Myra anything..."
        
        self.entry_box = tk.Text(self.input_container, font=("Segoe UI", 12), bg="#FFFFFF", fg="#1F1F1F", relief="flat", insertbackground="#1F1F1F", wrap="word", height=1, pady=16, padx=5, bd=0, highlightthickness=0, spacing3=5)
        self.entry_box.pack(side="left", fill="both", expand=True)
        
        self.entry_box.bind("<FocusIn>", self.clear_placeholder)
        self.entry_box.bind("<FocusOut>", self.add_placeholder)
        self.entry_box.bind("<KeyRelease>", self.adjust_input_height)
        self.entry_box.bind("<Return>", self.handle_return)               
        self.entry_box.bind("<Shift-Return>", self.handle_shift_return)   
        self.entry_box.bind("<Control-v>", self.handle_smart_paste)

        self.send_btn_canvas = tk.Canvas(self.input_container, width=44, height=44, bg="#FFFFFF", highlightthickness=0, cursor="hand2")
        self.send_btn_canvas.pack(side="right", padx=12)
        
        self.send_btn_circle = self.send_btn_canvas.create_oval(2, 2, 42, 42, fill="#F0F4F9", outline="")
        self.send_btn_icon = self.send_btn_canvas.create_text(22, 22, text="➤", font=("Segoe UI", 16), fill="#1F1F1F")

        self.send_btn_canvas.bind("<Enter>", lambda e: self.send_btn_canvas.itemconfig(self.send_btn_circle, fill="#E1E5EA") if not self.is_processing else None)
        self.send_btn_canvas.bind("<Leave>", lambda e: self.send_btn_canvas.itemconfig(self.send_btn_circle, fill="#F0F4F9") if not self.is_processing else None)
        self.send_btn_canvas.bind("<Button-1>", self.on_button_click)

        self.load_chat_history() 

        self.entry_box.delete("1.0", "end")
        self.entry_box.config(fg="#1F1F1F") 
        self.create_new_chat()

        # Initialize Spotlight
        import spotlight
        self.spotlight = spotlight.attach_spotlight(self, self.ai_callback)

    def load_background(self):
        if os.path.exists(self.bg_path):
            try:
                img = Image.open(self.bg_path).resize((1920, 1080), Image.Resampling.LANCZOS)
                self.bg_photo = ImageTk.PhotoImage(img)
                self.bg_id = self.chat_canvas.create_image(0, 0, image=self.bg_photo, anchor="nw")
            except Exception: pass

    def get_next_chat_name(self):
        existing_numbers = []
        for name in self.sessions.keys():
            if name.startswith("Chat "):
                try:
                    num = int(name.split(" ")[1])
                    existing_numbers.append(num)
                except ValueError: pass
        
        next_num = 1
        while next_num in existing_numbers:
            next_num += 1
        return f"Chat {next_num}"

    def save_chat_history(self):
        data = {
            "pinned_chats": list(self.pinned_chats),
            "current_session": self.current_session,
            "sessions": self.sessions
        }
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print(f"Error saving chat history: {e}")

    def load_chat_history(self):
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.pinned_chats = set(data.get("pinned_chats", []))
                self.sessions = data.get("sessions", {})
                self.update_sidebar()
                return True
            except Exception as e:
                print(f"Error loading chat history: {e}")
        return False

    def handle_smart_paste(self, event):
        try:
            clipboard_text = self.clipboard_get().strip('"').strip("'").strip()
            if os.path.exists(clipboard_text) and os.path.isfile(clipboard_text):
                self.attach_specific_file(clipboard_text)
                return "break" 
        except Exception: pass
        return None 

    def start_thinking_bubble(self, initial_text):
        pad_y = 12
        start_y = self.current_y + pad_y
        
        spin_id = self.chat_canvas.create_text(35, start_y, text="⠋", font=("Segoe UI", 16, "bold"), fill="#00E5FF", anchor="nw")
        txt_id = self.chat_canvas.create_text(60, start_y + 2, text=initial_text, fill="#FFFFFF", font=("Segoe UI", 12, "italic", "bold"), width=380, anchor="nw")

        self.active_status_items = {"spin": spin_id, "text": txt_id, "start_y": start_y}
        self.thinking_active = True
        self.animate_spinner()

        bbox = self.chat_canvas.bbox(txt_id)
        self.current_y = bbox[3] + 15 
        # 150px safety gap ensures status bubbles don't get trapped at bottom
        self.chat_canvas.configure(scrollregion=(0, 0, self.chat_canvas.winfo_width(), self.current_y + 150))
        self.chat_canvas.yview_moveto(1.0)

    def update_thinking_status(self, new_text):
        if self.active_status_items and self.thinking_active:
            self.chat_canvas.itemconfig(self.active_status_items["text"], text=new_text)
            self.chat_canvas.yview_moveto(1.0)

    def stop_thinking_bubble(self):
        self.thinking_active = False
        if self.active_status_items:
            self.chat_canvas.delete(self.active_status_items["spin"])
            self.chat_canvas.delete(self.active_status_items["text"])
            self.current_y = self.active_status_items["start_y"] - 12
            self.active_status_items = None

    def animate_spinner(self):
        if self.thinking_active and self.active_status_items:
            self.anim_index = (self.anim_index + 1) % len(self.thinking_animation_frames)
            char = self.thinking_animation_frames[self.anim_index]
            self.chat_canvas.itemconfig(self.active_status_items["spin"], text=char)
            self.after(100, self.animate_spinner)

    def clear_placeholder(self, event=None):
        if self.entry_box.get("1.0", "end-1c") == self.placeholder_text:
            self.entry_box.delete("1.0", "end")
            self.entry_box.config(fg="#1F1F1F")

    def add_placeholder(self, event=None):
        if not self.entry_box.get("1.0", "end-1c").strip():
            self.entry_box.delete("1.0", "end")
            self.entry_box.insert("1.0", self.placeholder_text)
            self.entry_box.config(fg="#A1A1AA", height=1)

    def handle_return(self, event):
        if self.is_processing: return "break" 
        self.send_message()
        return "break" 

    def handle_shift_return(self, event):
        return None 

    def adjust_input_height(self, event=None):
        if self.entry_box.get("1.0", "end-1c") == self.placeholder_text: return
        try:
            display_lines = self.entry_box.count("1.0", "end", "displaylines")
            num_lines = display_lines[0] if display_lines else 1
        except Exception: num_lines = 1

        num_lines = min(max(1, num_lines), 6)
        self.entry_box.config(height=num_lines)

    def create_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1, x2, y1, x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius, x2, y2, x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2, x1, y2, x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1]
        return self.chat_canvas.create_polygon(points, **kwargs, smooth=True)

    def sync_scroll(self, first, last):
        self.scrollbar.set(first, last)
        self.pin_background()

    def pin_background(self):
        if self.bg_id:
            scroll_y = self.chat_canvas.canvasy(0)
            self.chat_canvas.coords(self.bg_id, 0, scroll_y)

    def on_mouse_wheel(self, event):
        self.chat_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.pin_background()

    def on_canvas_resize(self, event):
        canvas_width = event.width
        for bubble in self.bubbles:
            if bubble["align"] == "right":
                for item in bubble["items"]:
                    self.chat_canvas.move(item, canvas_width - bubble["width"] - 30 - self.chat_canvas.coords(bubble["items"][0])[0], 0)
        # 150px buffer prevents any text sliding behind input bar
        scroll_height = max(self.current_y + 150, event.height) 
        self.chat_canvas.configure(scrollregion=(0, 0, canvas_width, scroll_height))
        self.pin_background()

    def attach_file(self):
        path = filedialog.askopenfilename()
        if path: self.attach_specific_file(path)
            
    def attach_specific_file(self, path):
        self.attached_file_path = path
        filename = os.path.basename(path)
        is_image = filename.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))
        
        self.preview_frame.pack(side="top", fill="x", pady=(0, 5))

        if is_image:
            try:
                img = Image.open(path).resize((60, 60), Image.Resampling.LANCZOS)
                self.preview_photo = ImageTk.PhotoImage(img)
                self.preview_label.config(image=self.preview_photo, text="")
            except Exception: pass
        else:
            self.preview_label.config(image="", text=f"📎 {filename}")
        self.adjust_input_height() 
        self.entry_box.focus()

    def remove_attachment(self):
        self.attached_file_path = None
        self.preview_frame.pack_forget() 

    def show_chat_menu(self, event, session_name):
        menu = tk.Menu(self, tearoff=0, bg="#FFFFFF", fg="#1F1F1F", font=("Segoe UI", 11), activebackground="#F0F4F9", activeforeground="#1F1F1F", relief="flat", borderwidth=1)
        menu.add_command(label="🔗 Share conversation", command=lambda: self.share_chat(session_name))
        pin_label = "📌 Unpin" if session_name in self.pinned_chats else "📌 Pin"
        menu.add_command(label=pin_label, command=lambda: self.toggle_pin(session_name))
        menu.add_separator()
        menu.add_command(label="✎ Rename", command=lambda: self.show_rename_dialog(session_name))
        menu.add_command(label="🗑️ Delete", command=lambda: self.confirm_delete_chat(session_name))
        menu.tk_popup(event.x_root, event.y_root)

    def copy_to_clipboard(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()
        self.show_toast("📋 Copied to clipboard!")

    def regenerate_response(self):
        if self.last_user_prompt:
            self.show_toast("🔄 Regenerating response...")
            self._trigger_ai_engine(self.last_user_prompt, self.last_user_attachment)
        else:
            self.show_toast("❌ No previous prompt to regenerate.")

    def give_feedback(self, is_positive, text_ref):
        if is_positive:
            self.show_toast("👍 Positive feedback logged.")
            threading.Thread(target=self.ai_callback, args=(f"[POSITIVE_FEEDBACK] The user liked this response: {text_ref}", None, None, None), daemon=True).start()
        else:
            self.show_toast("👎 Let me know how to improve.")
            self.add_message_bubble("Myra", "I apologize for the mistake. Please tell me what I should do differently next time so I can learn from it.")
            self.awaiting_correction = True

    def download_file(self, filepath):
        if not os.path.exists(filepath):
            self.show_toast("❌ File no longer exists on disk!")
            return
        filename = os.path.basename(filepath)
        dest = filedialog.asksaveasfilename(initialfile=filename, title="Save Generated File As...")
        if dest:
            try:
                shutil.copy2(filepath, dest)
                self.show_toast("💾 File downloaded successfully!")
            except Exception as e:
                self.show_toast(f"❌ Error saving file: {e}")

    def share_chat(self, session_name):
        self.show_toast("⏳ Generating secure web link...")
        def upload_to_web():
            try:
                chat_text = f"--- MYRA AI Transcript: {session_name} ---\n\n"
                for item in self.sessions[session_name]:
                    sender = "Omkar" if item[0] == "You" else item[0]
                    text = item[1]
                    chat_text += f"[{sender}]:\n{text}\n\n"

                data = urllib.parse.urlencode({'content': chat_text, 'title': f"Myra - {session_name}"}).encode('utf-8')
                req = urllib.request.Request("https://dpaste.com/api/v2/", data=data)
                with urllib.request.urlopen(req) as response:
                    live_link = response.read().decode('utf-8').strip()
                self.after(0, lambda: self._finalize_share(live_link, f"🔗 Link copied: {live_link}"))
            except Exception as e:
                self.after(0, lambda: self._finalize_share(chat_text, "⚠️ Offline: Copied raw text instead."))
        threading.Thread(target=upload_to_web, daemon=True).start()

    def _finalize_share(self, data_to_copy, toast_msg):
        self.clipboard_clear()
        self.clipboard_append(data_to_copy)
        self.update() 
        self.show_toast(toast_msg)

    def show_toast(self, message):
        toast = tk.Toplevel(self)
        toast.overrideredirect(True)
        toast.geometry(f"360x50+{self.winfo_x() + self.winfo_width()//2 - 180}+{self.winfo_y() + self.winfo_height()//2 - 25}")
        toast.configure(bg="#323232")
        tk.Label(toast, text=message, bg="#323232", fg="#FFFFFF", font=("Segoe UI", 11, "bold")).pack(expand=True)
        self.after(3000, toast.destroy)

    def _center_and_border_dialog(self, dialog, width, height):
        x = self.winfo_x() + (self.winfo_width() // 2) - (width // 2)
        y = self.winfo_y() + (self.winfo_height() // 2) - (height // 2)
        dialog.geometry(f"{width}x{height}+{x}+{y}")
        dialog.overrideredirect(True) 
        border_frame = tk.Frame(dialog, bg="#D1D5DA", bd=1)
        border_frame.pack(fill="both", expand=True)
        inner_frame = tk.Frame(border_frame, bg="#FFFFFF")
        inner_frame.pack(fill="both", expand=True, padx=1, pady=1)
        return inner_frame

    def toggle_pin(self, session_name):
        if session_name in self.pinned_chats: self.pinned_chats.remove(session_name)
        else: self.pinned_chats.add(session_name)
        self.update_sidebar()
        self.save_chat_history()

    def show_rename_dialog(self, session_id):
        dialog = tk.Toplevel(self)
        inner = self._center_and_border_dialog(dialog, 400, 200)
        tk.Label(inner, text="Rename this chat", font=("Segoe UI", 20, "bold"), bg="#FFFFFF", fg="#1F1F1F").pack(padx=24, pady=(24, 15), anchor="w")
        entry = tk.Entry(inner, font=("Segoe UI", 15), width=30, highlightthickness=2, highlightcolor="#0B57D0", highlightbackground="#D1D5DA", relief="flat")
        entry.insert(0, session_id)
        entry.pack(padx=24, pady=5)
        btn_frame = tk.Frame(inner, bg="#FFFFFF")
        btn_frame.pack(side="bottom", fill="x", padx=16, pady=16)
        tk.Button(btn_frame, text="Rename", fg="#0B57D0", bg="#FFFFFF", font=("Segoe UI", 12, "bold"), relief="flat", activebackground="#F0F4F9", bd=0, cursor="hand2", command=lambda: self.execute_rename(session_id, entry.get(), dialog)).pack(side="right", padx=10)
        tk.Button(btn_frame, text="Cancel", fg="#1F1F1F", bg="#FFFFFF", font=("Segoe UI", 12, "bold"), relief="flat", activebackground="#F0F4F9", bd=0, cursor="hand2", command=dialog.destroy).pack(side="right", padx=10)

    def execute_rename(self, old_name, new_name, dialog):
        if new_name and new_name.strip() and new_name != old_name:
            self.sessions[new_name] = self.sessions.pop(old_name)
            if old_name in self.pinned_chats:
                self.pinned_chats.remove(old_name)
                self.pinned_chats.add(new_name)
            if self.current_session == old_name:
                self.current_session = new_name
            self.update_sidebar()
            self.save_chat_history()
        dialog.destroy()

    def confirm_delete_chat(self, session_name):
        dialog = tk.Toplevel(self)
        inner = self._center_and_border_dialog(dialog, 450, 220)
        tk.Label(inner, text="Delete chat?", font=("Segoe UI", 22, "bold"), bg="#FFFFFF", fg="#1F1F1F").pack(padx=24, pady=(24, 10), anchor="w")
        tk.Label(inner, text="This will delete prompts and responses from Myra's activity.", font=("Segoe UI", 14), bg="#FFFFFF", fg="#444746", wraplength=400, justify="left").pack(padx=24, pady=5, anchor="w")
        btn_frame = tk.Frame(inner, bg="#FFFFFF")
        btn_frame.pack(side="bottom", fill="x", padx=16, pady=16)
        tk.Button(btn_frame, text="Delete", fg="#B3261E", bg="#F0F4F9", font=("Segoe UI", 11, "bold"), relief="flat", activebackground="#F9DEDC", bd=0, cursor="hand2", padx=15, pady=6, command=lambda: self.delete_chat(session_name, dialog)).pack(side="right", padx=10)
        tk.Button(btn_frame, text="Cancel", fg="#1F1F1F", bg="#F0F4F9", font=("Segoe UI", 11, "bold"), relief="flat", activebackground="#E1E5EA", bd=0, cursor="hand2", padx=15, pady=6, command=dialog.destroy).pack(side="right", padx=10)

    def delete_chat(self, session_name, dialog):
        if session_name in self.sessions: del self.sessions[session_name]
        if session_name in self.pinned_chats: self.pinned_chats.remove(session_name)
        if self.current_session == session_name: 
            self.current_session = None
            self.refresh_screen()
            if self.sessions: self.load_old_chat(list(self.sessions.keys())[-1])
            else: self.create_new_chat()
        self.update_sidebar()
        self.save_chat_history()
        dialog.destroy()

    def create_new_chat(self, is_greeting=False):
        if self.is_processing: self.stop_generation()
        self.unlock_input()
        session_name = self.get_next_chat_name() 
        self.current_session = session_name
        self.sessions[session_name] = [] 
        self.refresh_screen()
        self.update_sidebar()
        self.save_chat_history()
        
        if is_greeting:
            self.lock_input()
            self.current_request_id += 1
            def status_cb(msg): self.after(0, lambda: self.update_thinking_status(msg))
            self.start_thinking_bubble("Waking up systems...")
            threading.Thread(target=self.process_ai_response, args=("INIT_GREETING", None, self.current_request_id), daemon=True).start()
        else:
            threading.Thread(target=self.ai_callback, args=("clear", None, None, None), daemon=True).start()

    def load_old_chat(self, session_name):
        if self.is_processing: self.stop_generation()
        self.current_session = session_name
        self.refresh_screen()
        for item in self.sessions[session_name]:
            s, t, i = item if len(item) == 3 else (item[0], item[1], None)
            self._render_bubble(s, t, i)
        self.save_chat_history()

    def refresh_screen(self):
        self.chat_canvas.delete("all") 
        self.load_background()
        self.bubbles.clear()
        self.current_y = 40

    def update_sidebar(self):
        for widget in self.history_frame.winfo_children(): widget.destroy()
        all_sessions = list(self.sessions.keys())
        pinned = [s for s in reversed(all_sessions) if s in self.pinned_chats]
        unpinned = [s for s in reversed(all_sessions) if s not in self.pinned_chats]
        
        for session_name in pinned + unpinned:
            row = tk.Frame(self.history_frame, bg="#F0F4F9")
            row.pack(fill="x", pady=2)
            display_name = f"📌 {session_name}" if session_name in self.pinned_chats else session_name
            btn = tk.Button(row, text=display_name, bg="#F0F4F9", fg="#1F1F1F", font=("Segoe UI", 11), relief="flat", anchor="w", cursor="hand2", command=lambda s=session_name: self.load_old_chat(s))
            btn.pack(side="left", fill="x", expand=True)
            options_btn = tk.Button(row, text="⋮", width=3, bg="#F0F4F9", fg="#1F1F1F", font=("Segoe UI", 14, "bold"), relief="flat", activebackground="#D1D5DA", bd=0, cursor="hand2")
            options_btn.pack(side="right")
            options_btn.bind("<Button-1>", lambda event, s=session_name: self.show_chat_menu(event, s))

    def add_message_bubble(self, sender, text, image_path=None):
        if self.current_session:
            self.sessions[self.current_session].append((sender, text, image_path))
            self.save_chat_history()
        self._render_bubble(sender, text, image_path)

    # ── [FIX] REMOVED ALL INVALID CURSOR KWARGS TO PREVENT TCLERROR ──
    def _render_bubble(self, sender, text, image_path=None):
        canvas_w = self.chat_canvas.winfo_width()
        if canvas_w < 10: canvas_w = 800
        pad_x, pad_y = 18, 12
        items = []
        
        bg_color = "#FFFFFF" if sender == "System" or sender == "Myra" else "#7B68EE"

        if sender == "You":
            current_x = canvas_w - 40 - pad_x
            start_y = self.current_y + pad_y
            
            if image_path and os.path.exists(image_path) and image_path.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                try:
                    img = Image.open(image_path).resize((250, 250), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    self.bubble_images.append(photo) 
                    img_id = self.chat_canvas.create_image(current_x, start_y, image=photo, anchor="ne")
                    items.append(img_id)
                    start_y = self.chat_canvas.bbox(img_id)[3] + 10
                except Exception: pass

            if text:
                lines = sum(max(1, len(para) // 48 + 1) for para in text.split("\n"))
                txt_widget = tk.Text(self.chat_canvas, font=("Segoe UI", 14), bg=bg_color, fg="#FFFFFF", bd=0, highlightthickness=0, wrap="word", width=48, height=lines)
                txt_widget.insert("1.0", text)
                txt_widget.bind("<Key>", lambda e: "break" if not (e.state & 4 and e.keysym.lower() in ['c', 'a']) else None)
                txt_widget.config(cursor="arrow")
                txt_id = self.chat_canvas.create_window(current_x, start_y, window=txt_widget, anchor="ne")
                items.append(txt_id)

            bboxes = [self.chat_canvas.bbox(item) for item in items]
            min_x = min(b[0] for b in bboxes)
            min_y = min(b[1] for b in bboxes)
            max_x = max(b[2] for b in bboxes)
            max_y = max(b[3] for b in bboxes)
            rect_id = self.create_rounded_rect(min_x-pad_x, min_y-pad_y, max_x+pad_x, max_y+pad_y, radius=20, fill=bg_color, outline="")
            self.chat_canvas.tag_lower(rect_id, items[0])
            items.insert(0, rect_id)
            self.bubbles.append({"items": items, "align": "right", "width": max_x - min_x + pad_x*2})
            self.current_y = max_y + pad_y + 35 

        elif sender == "System":
            txt_id = self.chat_canvas.create_text(canvas_w/2, self.current_y, text=text, fill="#A1A1AA", font=("Segoe UI", 12), justify="center", anchor="n")
            bbox = self.chat_canvas.bbox(txt_id)
            self.bubbles.append({"items": [txt_id], "align": "center", "width": bbox[2]-bbox[0]})
            self.current_y = bbox[3] + 35

        else: 
            av_id = self.chat_canvas.create_text(30, self.current_y + pad_y, text="✨", font=("Segoe UI", 18), fill="#1F1F1F", anchor="nw")
            
            lines = sum(max(1, len(para) // 70 + 1) for para in text.split("\n"))
            txt_widget = tk.Text(self.chat_canvas, font=("Segoe UI", 14), bg=bg_color, fg="#1F1F1F", bd=0, highlightthickness=0, wrap="word", width=70, height=lines)
            txt_widget.insert("1.0", text)
            txt_widget.bind("<Key>", lambda e: "break" if not (e.state & 4 and e.keysym.lower() in ['c', 'a']) else None)
            txt_widget.config(cursor="arrow")
            
            txt_id = self.chat_canvas.create_window(76 + pad_x, self.current_y + pad_y, window=txt_widget, anchor="nw")
            
            bbox = self.chat_canvas.bbox(txt_id)
            action_y = bbox[3] + 15
            icon_x = bbox[0]
            
            # [FIX] ALL `cursor="hand2"` arguments are strictly removed from `create_text`!
            copy_id = self.chat_canvas.create_text(icon_x, action_y, text="📋", fill="#5F6368", font=("Segoe UI", 13), anchor="nw")
            regen_id = self.chat_canvas.create_text(icon_x + 35, action_y, text="🔄", fill="#5F6368", font=("Segoe UI", 13), anchor="nw")
            up_id = self.chat_canvas.create_text(icon_x + 70, action_y, text="👍", fill="#5F6368", font=("Segoe UI", 13), anchor="nw")
            down_id = self.chat_canvas.create_text(icon_x + 105, action_y, text="👎", fill="#5F6368", font=("Segoe UI", 13), anchor="nw")
            
            items.extend([av_id, txt_id, copy_id, regen_id, up_id, down_id])
            
            self.chat_canvas.tag_bind(copy_id, "<Button-1>", lambda e, t=text: self.copy_to_clipboard(t))
            self.chat_canvas.tag_bind(regen_id, "<Button-1>", lambda e: self.regenerate_response())
            self.chat_canvas.tag_bind(up_id, "<Button-1>", lambda e, t=text: self.give_feedback(True, t))
            self.chat_canvas.tag_bind(down_id, "<Button-1>", lambda e, t=text: self.give_feedback(False, t))

            file_match = re.search(r"(?:saved at|successfully:)\s*'?([a-zA-Z]:[\\/][^\n']+|/[^\n']+)'?", text)
            if file_match:
                filepath = file_match.group(1).strip()
                if os.path.exists(filepath):
                    # [FIX] `cursor="hand2"` removed here too!
                    dl_id = self.chat_canvas.create_text(icon_x + 150, action_y, text="💾 Save File", fill="#0B57D0", font=("Segoe UI", 11, "bold"), anchor="nw")
                    items.append(dl_id)
                    self.chat_canvas.tag_bind(dl_id, "<Button-1>", lambda e, path=filepath: self.download_file(path))
            
            final_bboxes = [self.chat_canvas.bbox(item) for item in items[1:]] 
            min_x = min(b[0] for b in final_bboxes)
            min_y = min(b[1] for b in final_bboxes)
            max_x = max(b[2] for b in final_bboxes)
            max_y = max(b[3] for b in final_bboxes)

            rect_id = self.create_rounded_rect(min_x-pad_x, min_y-pad_y, max_x+pad_x, max_y+pad_y, radius=20, fill=bg_color, outline="#D1D5DA")
            self.chat_canvas.tag_lower(rect_id, txt_id)
            self.chat_canvas.tag_lower(rect_id, av_id)
            items.insert(0, rect_id)

            self.bubbles.append({"items": items, "align": "left", "width": max_x - min_x + pad_x*2})
            self.current_y = max_y + pad_y + 35 

        scroll_height = max(self.current_y + 150, self.chat_canvas.winfo_height())
        self.chat_canvas.configure(scrollregion=(0, 0, canvas_w, scroll_height))
        self.after(50, lambda: self.chat_canvas.yview_moveto(1.0))
        self.pin_background()

    def on_button_click(self, event):
        if self.is_processing:
            self.stop_generation()
        else:
            self.send_message()

    def lock_input(self):
        self.is_processing = True 
        self.send_btn_canvas.itemconfig(self.send_btn_circle, fill="#F9DEDC")
        self.send_btn_canvas.itemconfig(self.send_btn_icon, fill="#B3261E", text="■")

    def unlock_input(self):
        self.is_processing = False
        self.send_btn_canvas.itemconfig(self.send_btn_circle, fill="#F0F4F9")
        self.send_btn_canvas.itemconfig(self.send_btn_icon, fill="#1F1F1F", text="➤")

    def stop_generation(self):
        if self.is_processing:
            self.is_processing = False
            self.current_request_id += 1 
            self.stop_thinking_bubble()
            self.unlock_input()
            self.add_message_bubble("System", "Generation stopped by user.")

    def force_focus(self):
        try:
            self.deiconify() 
            self.attributes('-topmost', True) 
            self.attributes('-topmost', False) 
            self.lift()
            self.focus_force()
        except Exception: pass

    def send_message(self):
        if self.is_processing: return 
        
        user_text = self.entry_box.get("1.0", "end-1c").strip()
        if user_text == self.placeholder_text: user_text = ""
        if not user_text and not self.attached_file_path: return

        if self.awaiting_correction:
            actual_backend_text = f"[CORRECTION] {user_text}"
            self.awaiting_correction = False
        else:
            actual_backend_text = user_text

        self.last_user_prompt = user_text
        self.last_user_attachment = self.attached_file_path

        self.add_message_bubble("You", user_text, image_path=self.attached_file_path)
        self.entry_box.delete("1.0", "end")
        self.remove_attachment() 
        self._trigger_ai_engine(actual_backend_text, self.attached_file_path)

    def _trigger_ai_engine(self, text, file_path):
        self.lock_input()
        self.adjust_input_height() 
        self.start_thinking_bubble("Analyzing request...")
        
        self.current_request_id += 1
        req_id = self.current_request_id
        threading.Thread(target=self.process_ai_response, args=(text, file_path, req_id), daemon=True).start()

    def process_ai_response(self, text, file_path, req_id):
        def status_cb(msg): 
            if self.current_request_id == req_id and self.is_processing:
                self.after(0, lambda: self.update_thinking_status(msg))
        
        def check_stop():
            return self.current_request_id != req_id or not self.is_processing

        response = self.ai_callback(text, file_path, status_callback=status_cb, check_stop=check_stop)
        
        if self.current_request_id == req_id and self.is_processing:
            self.after(0, self.stop_thinking_bubble)
            if response != "":
                self.after(0, lambda: self.add_message_bubble("Myra", response))
            self.after(0, self.unlock_input)
            self.after(0, self.force_focus)

def launch_ui(ai_callback):
    app = MyraUI(ai_callback)
    app.mainloop()
    
if __name__ == "__main__":
    import requests

    def backend_bridge(text, file_path=None, status_callback=None, check_stop=None):
        """Connects the UI to the Backend running on Port 8000"""
        if text == "clear" or text == "INIT_GREETING":
            return "" 
            
        try:
            url = "http://127.0.0.1:8000/chat"
            payload = {"text": text}
            response = requests.post(url, json=payload, timeout=120)
            
            if response.status_code == 200:
                return response.json().get("response", "No response from Myra.")
            else:
                return f"Error: Backend returned status {response.status_code}"
        except Exception as e:
            return f"Myra is sleeping. Please ensure chatbot.py is running in the other terminal. (Error: {e})"

    launch_ui(backend_bridge)