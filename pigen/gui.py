import os
import time
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from multiprocessing import Process, Queue as MPQueue, Event
from worker import worker_entry


class DisplayBuffer:
    __slots__ = ("_chunks", "_lock", "total_len")

    def __init__(self):
        self._chunks = []
        self._lock = threading.Lock()
        self.total_len = 0

    def push(self, s: str):
        if not s:
            return
        with self._lock:
            self._chunks.append(s)
            self.total_len += len(s)

    def pop_batch(self, max_chars: int) -> str:
        with self._lock:
            if not self._chunks:
                return ""
            out = []
            remaining = max_chars
            while self._chunks and remaining > 0:
                chunk = self._chunks[0]
                if len(chunk) <= remaining:
                    out.append(chunk)
                    remaining -= len(chunk)
                    self._chunks.pop(0)
                else:
                    out.append(chunk[:remaining])
                    self._chunks[0] = chunk[remaining:]
                    remaining = 0
            return "".join(out)


class EngineSelection:
    CHUDNOVSKY = "Chudnovsky (Speedster)"
    NILAKANTHA = "Nilakantha (Visualizer)"
    MACHIN = "Machin-like (Classic)"


class PiGenApp:
    __slots__ = (
        "root",
        "algo_var",
        "digits_var",
        "status_var",
        "turbo_mode",
        "buffer",
        "mp_queue",
        "mp_ctl",
        "worker_proc",
        "text",
        "logo_label",
        "start_btn",
        "save_path",
        "telemetry_canvas",
        "cpu_level",
        "ram_level",
        "animation_active",
    )

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PIGen — Triple-Engine Pi Generation Suite")
        self.root.geometry("1024x720")
        self.root.configure(bg="#f3f3f3")

        self.algo_var = tk.StringVar(value=EngineSelection.CHUDNOVSKY)
        self.digits_var = tk.StringVar(value="100000")
        self.status_var = tk.StringVar(value="Idle")
        self.turbo_mode = False
        self.buffer = DisplayBuffer()
        self.mp_queue = None
        self.mp_ctl = None
        self.worker_proc = None
        self.text = None
        self.logo_label = None
        self.start_btn = None
        self.save_path = None
        self.telemetry_canvas = None
        self.cpu_level = 0.0
        self.ram_level = 0.0
        self.animation_active = False

        self._setup_styles()
        self._build_ui()
        self.root.after(200, self._poll_worker_queue)
        self.root.after(500, self._update_telemetry)
        self.root.after(16, self._update_frame)

    def _setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Win11.TLabel", background="#f3f3f3", foreground="#222222", font=("Segoe UI", 10))
        style.configure("Win11.Heading.TLabel", background="#f3f3f3", foreground="#111111", font=("Segoe UI", 11, "bold"))
        style.configure("Win11.TEntry", fieldbackground="#ffffff", foreground="#222222")
        style.configure("Win11.TCombobox", fieldbackground="#ffffff", foreground="#222222")
        style.configure("Win11.TButton", font=("Segoe UI", 10), padding=8)
        style.configure("Win11.Primary.TButton", background="#2563eb", foreground="#ffffff", padding=10)
        style.map(
            "Win11.Primary.TButton",
            background=[("active", "#1e4ed8")],
            foreground=[("active", "#ffffff")],
        )

    def _build_ui(self):
        top = tk.Frame(self.root, bg="#f3f3f3")
        top.pack(side=tk.TOP, fill=tk.X, padx=16, pady=12)

        self.logo_label = tk.Label(top, text="π", fg="#111111", bg="#f3f3f3")
        try:
            self.logo_label.configure(font=("Times New Roman", 48, "bold"))
        except Exception:
            self.logo_label.configure(font=("Serif", 48, "bold"))
        self.logo_label.pack(side=tk.LEFT, padx=(0, 16))

        algo_label = ttk.Label(top, text="Algorithm", style="Win11.Heading.TLabel")
        algo_label.pack(side=tk.LEFT)
        algo_cb = ttk.Combobox(top, textvariable=self.algo_var, width=28, state="readonly", style="Win11.TCombobox")
        algo_cb["values"] = (EngineSelection.CHUDNOVSKY, EngineSelection.NILAKANTHA, EngineSelection.MACHIN)
        algo_cb.pack(side=tk.LEFT, padx=8)

        digits_label = ttk.Label(top, text="Digits", style="Win11.Heading.TLabel")
        digits_label.pack(side=tk.LEFT, padx=(16, 0))
        digits_entry = ttk.Entry(top, textvariable=self.digits_var, width=14, style="Win11.TEntry")
        digits_entry.pack(side=tk.LEFT, padx=8)

        self.start_btn = ttk.Button(top, text="Start", command=self._start, style="Win11.Primary.TButton")
        self.start_btn.pack(side=tk.LEFT, padx=8)

        save_btn = ttk.Button(top, text="Choose Output...", command=self._choose_output, style="Win11.TButton")
        save_btn.pack(side=tk.LEFT, padx=8)

        status_label = ttk.Label(top, textvariable=self.status_var, style="Win11.TLabel")
        status_label.pack(side=tk.RIGHT)

        mid = tk.Frame(self.root, bg="#f3f3f3")
        mid.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=16, pady=(8, 12))

        left = tk.Frame(mid, bg="#f3f3f3")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        right = tk.Frame(mid, bg="#f3f3f3", width=220)
        right.pack(side=tk.RIGHT, fill=tk.Y)

        self.text = tk.Text(left, wrap=tk.NONE, fg="#111111", bg="#ffffff", insertbackground="#111111", highlightthickness=1, highlightbackground="#e5e5e5")
        try:
            self.text.configure(font=("Consolas", 12))
        except Exception:
            self.text.configure(font=("Courier New", 12))
        self.text.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.text.insert(tk.END, "Ready.\n")

        self.telemetry_canvas = tk.Canvas(right, bg="#f3f3f3", highlightthickness=0, height=180)
        self.telemetry_canvas.pack(side=tk.TOP, fill=tk.X, padx=4, pady=4)

        self._draw_gauges()

    def _draw_gauges(self):
        c = self.telemetry_canvas
        c.delete("all")
        c.create_text(10, 12, anchor="w", fill="#444444", text="CPU Load", font=("Segoe UI", 10))
        c.create_rectangle(10, 28, 210, 48, outline="#d1d5db")
        c.create_rectangle(10, 28, 10 + int(200 * self.cpu_level), 48, fill="#2563eb", outline="")
        c.create_text(215, 38, anchor="w", fill="#666666", text=f"{int(self.cpu_level*100)}%", font=("Segoe UI", 9))

        c.create_text(10, 72, anchor="w", fill="#444444", text="RAM Use", font=("Segoe UI", 10))
        c.create_rectangle(10, 88, 210, 108, outline="#d1d5db")
        c.create_rectangle(10, 88, 10 + int(200 * self.ram_level), 108, fill="#22c55e", outline="")
        c.create_text(215, 98, anchor="w", fill="#666666", text=f"{int(self.ram_level*100)}%", font=("Segoe UI", 9))

    def _choose_output(self):
        path = filedialog.asksaveasfilename(
            title="Choose Output File",
            defaultextension=".txt",
            filetypes=[("Text file", "*.txt"), ("Binary file", "*.bin"), ("All files", "*.*")],
        )
        if path:
            self.save_path = path
            self.status_var.set(f"Output: {os.path.basename(path)}")

    def _start(self):
        try:
            n = int(self.digits_var.get().strip())
            if n <= 0:
                raise ValueError
        except Exception:
            self.status_var.set("Invalid digit count")
            return

        self.turbo_mode = n > 100_000_000
        self.animation_active = not self.turbo_mode and n <= 1_000_000
        self.buffer = DisplayBuffer()
        self.text.delete("1.0", tk.END)
        self.text.insert(tk.END, "Calculating π...\n")
        self.status_var.set("Running")

        if self.worker_proc and self.worker_proc.is_alive():
            self.status_var.set("Worker already running")
            return

        self.mp_queue = MPQueue(maxsize=64)
        self.mp_ctl = Event()
        engine = self.algo_var.get()
        digits = n
        batch = 1000
        out_path = self.save_path if self.turbo_mode else None

        self.worker_proc = Process(target=worker_entry, args=(engine, digits, batch, out_path, self.mp_queue, self.mp_ctl))
        self.worker_proc.daemon = True
        self.worker_proc.start()

    def _poll_worker_queue(self):
        if self.mp_queue is not None:
            try:
                while True:
                    msg = self.mp_queue.get_nowait()
                    if isinstance(msg, str):
                        if self.animation_active:
                            self.buffer.push(msg)
                        else:
                            pass
                    elif isinstance(msg, dict):
                        if "status" in msg:
                            self.status_var.set(msg["status"])
                        if msg.get("done"):
                            self.status_var.set("Completed")
                            if not self.animation_active and self.save_path and os.path.exists(self.save_path):
                                threading.Thread(target=self._replay_from_file, daemon=True).start()
                            self.worker_proc = None
                            self.mp_queue = None
                            self.mp_ctl = None
                            break
                    else:
                        pass
            except queue.Empty:
                pass
        self.root.after(200, self._poll_worker_queue)

    def _replay_from_file(self):
        if not self.save_path or not os.path.exists(self.save_path):
            return
        try:
            with open(self.save_path, "rb") as f:
                while True:
                    chunk = f.read(1024 * 64)
                    if not chunk:
                        break
                    self.buffer.push(chunk.decode("ascii", errors="ignore"))
                    time.sleep(0.005)
        except Exception:
            pass

    def _update_telemetry(self):
        cpu = 0.0
        ram = 0.0
        try:
            import psutil

            cpu = psutil.cpu_percent(interval=None) / 100.0
            ram = psutil.virtual_memory().percent / 100.0
        except Exception:
            cpu = 0.0
            ram = 0.0
        self.cpu_level = cpu
        self.ram_level = ram
        self._draw_gauges()
        self.root.after(500, self._update_telemetry)

    def _update_frame(self):
        if self.animation_active:
            s = self.buffer.pop_batch(4096)
            if s:
                self.text.insert(tk.END, s)
                self.text.see(tk.END)
        self.root.after(16, self._update_frame)

    def run(self):
        self.root.mainloop()
