"""
main.py
=======
Entry point for the Jarvis voice assistant with a Graphical User Interface (GUI).
Integrates:
  - Tkinter GUI with a modern dark theme and custom visualizer animations
  - Background threading for non-blocking voice recognition
  - Thread-safe Queue communication to update UI elements safely
"""

import sys
import os
import queue
import threading

# ──────────────────────────────────────────────
# System Path Injection & pywin32 Bootstrap
# ──────────────────────────────────────────────
executable_dir = os.path.dirname(sys.executable)
site_packages_path = os.path.join(executable_dir, "Lib", "site-packages")
if os.path.exists(site_packages_path):
    if site_packages_path not in sys.path:
        sys.path.insert(0, site_packages_path)
    
    # Add pywin32 directories to sys.path
    win32_path = os.path.join(site_packages_path, "win32")
    win32_lib_path = os.path.join(site_packages_path, "win32", "lib")
    if win32_path not in sys.path:
        sys.path.append(win32_path)
    if win32_lib_path not in sys.path:
        sys.path.append(win32_lib_path)
        
    # Bootstrap pywin32 configuration
    try:
        import pywin32_bootstrap
    except ImportError:
        pass

import tkinter as tk
from tkinter import font

import voice_engine
from command_handler import handle_command


class JarvisGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Jarvis AI Assistant")
        self.root.geometry("620x520")
        self.root.resizable(False, False)
        self.root.configure(bg="#121212")

        # State management variables
        self.running = False
        self.assistant_thread = None
        self.status_queue = queue.Queue()
        self.current_status = "Idle"
        
        # Animation properties
        self.pulse_val = 35.0
        self.pulse_dir = 1.0

        # Register status callback with voice engine
        voice_engine.set_status_callback(self.voice_engine_callback)

        # Draw GUI widgets
        self._setup_fonts()
        self._create_widgets()

        # Start periodic queue polling
        self.root.after(100, self.poll_queue)
        
        # Start visualization loop
        self.animate_pulse()

    def _setup_fonts(self):
        """Configure clean modern font family fallbacks."""
        # Check standard modern font availability
        available_fonts = font.families()
        primary_font = "Segoe UI" if "Segoe UI" in available_fonts else "Helvetica"
        
        self.title_font = font.Font(family=primary_font, size=18, weight="bold")
        self.status_font = font.Font(family=primary_font, size=12, weight="bold")
        self.body_font = font.Font(family=primary_font, size=10)
        self.bold_body_font = font.Font(family=primary_font, size=10, weight="bold")
        self.button_font = font.Font(family=primary_font, size=11, weight="bold")

    def _create_widgets(self):
        """Create the Tkinter widgets with a modern dark theme layout."""
        # Top Header
        header_frame = tk.Frame(self.root, bg="#121212")
        header_frame.pack(fill="x", pady=15)
        
        title_label = tk.Label(
            header_frame, 
            text="JARVIS AI ASSISTANT", 
            font=self.title_font, 
            fg="#00E5FF", 
            bg="#121212"
        )
        title_label.pack()

        # Visualizer Canvas (pulsing circle)
        self.canvas_frame = tk.Frame(self.root, bg="#121212")
        self.canvas_frame.pack(pady=10)
        
        self.canvas = tk.Canvas(
            self.canvas_frame, 
            width=120, 
            height=120, 
            bg="#121212", 
            highlightthickness=0
        )
        self.canvas.pack()

        # Status indicators
        self.status_frame = tk.Frame(self.root, bg="#121212")
        self.status_frame.pack(fill="x", pady=5)
        
        self.status_title = tk.Label(
            self.status_frame, 
            text="STATUS: ", 
            font=self.status_font, 
            fg="#B0B0B0", 
            bg="#121212"
        )
        self.status_title.pack(side="left", padx=(180, 0))
        
        self.status_val = tk.Label(
            self.status_frame, 
            text="OFFLINE", 
            font=self.status_font, 
            fg="#757575", 
            bg="#121212"
        )
        self.status_val.pack(side="left")

        # Sub-status detail label (shows Listening details like "Adjusting noise...")
        self.detail_val = tk.Label(
            self.root,
            text="Click START to activate voice control.",
            font=self.body_font,
            fg="#757575",
            bg="#121212"
        )
        self.detail_val.pack(pady=(0, 15))

        # Output Cards/Panels container
        panels_frame = tk.Frame(self.root, bg="#121212")
        panels_frame.pack(fill="both", expand=True, padx=25, pady=5)

        # Last Heard Command Panel
        cmd_panel = tk.LabelFrame(
            panels_frame, 
            text=" LAST HEARD COMMAND ", 
            font=self.bold_body_font, 
            fg="#00E5FF", 
            bg="#1F1F1F", 
            bd=1, 
            relief="solid"
        )
        cmd_panel.pack(fill="x", pady=5, ipady=8)
        
        self.cmd_text = tk.Label(
            cmd_panel, 
            text="No commands received yet.", 
            font=self.body_font, 
            fg="#B0B0B0", 
            bg="#1F1F1F", 
            wraplength=540,
            justify="center"
        )
        self.cmd_text.pack(fill="both", expand=True, padx=10)

        # Response Panel
        resp_panel = tk.LabelFrame(
            panels_frame, 
            text=" JARVIS RESPONSE ", 
            font=self.bold_body_font, 
            fg="#00E676", 
            bg="#1F1F1F", 
            bd=1, 
            relief="solid"
        )
        resp_panel.pack(fill="x", pady=5, ipady=8)
        
        self.resp_text = tk.Label(
            resp_panel, 
            text="Waiting for your input...", 
            font=self.body_font, 
            fg="#B0B0B0", 
            bg="#1F1F1F", 
            wraplength=540,
            justify="center"
        )
        self.resp_text.pack(fill="both", expand=True, padx=10)

        # Bottom Control Panel (Start/Stop button)
        control_frame = tk.Frame(self.root, bg="#121212")
        control_frame.pack(fill="x", side="bottom", pady=20)
        
        self.toggle_btn = tk.Button(
            control_frame,
            text="START ASSISTANT",
            font=self.button_font,
            fg="#121212",
            bg="#00E5FF",
            activebackground="#00B2CC",
            activeforeground="#121212",
            bd=0,
            padx=20,
            pady=8,
            cursor="hand2",
            command=self.toggle_assistant
        )
        self.toggle_btn.pack()

        # Bind hover effects to button
        self.toggle_btn.bind("<Enter>", lambda e: self.toggle_btn.configure(bg="#33F0FF" if self.running else "#33F0FF"))
        self.toggle_btn.bind("<Leave>", lambda e: self.toggle_btn.configure(bg="#FF1744" if self.running else "#00E5FF"))

    def voice_engine_callback(self, status_type, content):
        """Processes voice engine events and passes them safely to the GUI queue."""
        if status_type == "Speaking":
            self.status_queue.put(("status", "Speaking"))
            self.status_queue.put(("response", content))
        elif status_type == "Listening":
            self.status_queue.put(("status", "Listening"))
            self.status_queue.put(("detail", content))
        elif status_type == "Command":
            self.status_queue.put(("command", content))
        elif status_type == "Idle":
            self.status_queue.put(("status", "Idle"))
            if content:
                self.status_queue.put(("detail", content))

    def toggle_assistant(self):
        """Toggle the assistant background thread on/off."""
        if not self.running:
            # Start assistant
            self.running = True
            self.toggle_btn.configure(text="STOP ASSISTANT", bg="#FF1744", activebackground="#D50000")
            self.update_status_ui("Idle")
            self.detail_val.configure(text="Booting background engine...", fg="#B0B0B0")
            
            # Start background execution thread
            self.assistant_thread = threading.Thread(target=self.run_assistant_loop, daemon=True)
            self.assistant_thread.start()
        else:
            # Stop assistant
            self.running = False
            self.reset_button_ui()
            self.update_status_ui("Offline")
            self.detail_val.configure(text="Assistant stopped.", fg="#757575")

    def reset_button_ui(self):
        """Safely reset the toggle button state in the main thread."""
        self.toggle_btn.configure(text="START ASSISTANT", bg="#00E5FF", activebackground="#00B2CC")

    def run_assistant_loop(self):
        """Background thread execution loop for voice processing."""
        while self.running:
            # Listen to mic (runs silence detection and Speech Recognition)
            text = voice_engine.listen()
            
            if not self.running:
                break
                
            if not text or not text.strip():
                continue
                
            # Process recognized text
            keep_running = handle_command(text)
            
            if not keep_running or not self.running:
                self.running = False
                self.status_queue.put(("status", "Offline"))
                self.status_queue.put(("detail", "Jarvis shut down."))
                self.status_queue.put(("button_reset", ""))
                break

    def poll_queue(self):
        """Poll the thread-safe queue for status updates to refresh the GUI elements."""
        try:
            while True:
                msg_type, content = self.status_queue.get_nowait()
                if msg_type == "status":
                    self.update_status_ui(content)
                elif msg_type == "detail":
                    self.detail_val.configure(text=content)
                elif msg_type == "command":
                    self.cmd_text.configure(text=f'"{content.capitalize()}"', fg="#FFFFFF")
                elif msg_type == "response":
                    self.resp_text.configure(text=content, fg="#FFFFFF")
                elif msg_type == "button_reset":
                    self.reset_button_ui()
        except queue.Empty:
            pass
        self.root.after(80, self.poll_queue)

    def update_status_ui(self, status):
        """Update status label and colors depending on Jarvis's mode."""
        self.current_status = status
        self.status_val.configure(text=status.upper())
        
        if status == "Listening":
            self.status_val.configure(fg="#00E5FF")  # neon cyan
        elif status == "Speaking":
            self.status_val.configure(fg="#00E676")  # vibrant green
        elif status == "Idle":
            self.status_val.configure(fg="#FFEB3B")  # yellow
            self.detail_val.configure(text="Awaiting speech input...")
        elif status == "Offline":
            self.status_val.configure(fg="#757575")  # gray
            self.detail_val.configure(text="Click START to activate voice control.")

    def animate_pulse(self):
        """Handles visualizer animations on the canvas depending on engine status."""
        if not self.running:
            # Draw gray/inactive ring
            self.draw_circle(30, "#333333")
            self.root.after(100, self.animate_pulse)
            return
            
        status = self.current_status
        if status == "Listening":
            # Dynamic pulse expansion/contraction (cyan)
            self.pulse_val += self.pulse_dir * 1.5
            if self.pulse_val > 50 or self.pulse_val < 25:
                self.pulse_dir *= -1
            self.draw_circle(self.pulse_val, "#00E5FF")
        elif status == "Speaking":
            # Faster, wider speaking wave pulse (green)
            self.pulse_val += self.pulse_dir * 2.8
            if self.pulse_val > 55 or self.pulse_val < 20:
                self.pulse_dir *= -1
            self.draw_circle(self.pulse_val, "#00E676")
        else:
            # Inactive idle pulse (green-gray shadow)
            self.draw_circle(25, "#00C853")
            
        self.root.after(40, self.animate_pulse)

    def draw_circle(self, radius, color):
        """Redraws the animated circle centered on the canvas."""
        self.canvas.delete("all")
        cx, cy = 60, 60
        # Draw outer glowing ring
        self.canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=color, outline="")
        # Draw inner core dot
        self.canvas.create_oval(cx - 15, cy - 15, cx + 15, cy + 15, fill="#121212", outline="")


def main():
    root = tk.Tk()
    app = JarvisGUI(root)
    
    # Handle window close button gracefully
    def on_closing():
        app.running = False
        root.destroy()
        sys.exit(0)
        
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
