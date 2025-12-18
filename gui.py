import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import queue
import time
import multiprocessing
from datetime import datetime
import json
import os

from file_utils import read_file_lines
from search import sequential_search, parallel_search
from chart_canvas import ChartCanvas
from gui_mixins import HistoryMixin, DisplayMixin, WorkerMixin, ActionMixin


class ParallelSearchGUI(HistoryMixin, DisplayMixin, WorkerMixin, ActionMixin):
    def __init__(self, root):
        self.root = root
        root.title("Parallel Text Search Tool v2.0")
        root.geometry("1200x800")
        root.minsize(1000, 700)
    def __init__(self, root):
        self.root = root
        root.title("Parallel Text Search Tool v2.0")
        root.geometry("1200x800")
        root.minsize(1000, 700)
        
        # Variables
        self.file_path = tk.StringVar()
        self.target = tk.StringVar()
        self.chunk_size = tk.IntVar(value=500)
        self.max_workers = tk.IntVar(value=max(2, multiprocessing.cpu_count()))
        self.use_processes = tk.BooleanVar(value=False)
        self.theme = tk.StringVar(value="light")
        self.max_display_lines = tk.IntVar(value=200)
        self.search_history = []
        self.current_results = None
        
        # State
        self.search_thread = None
        self.stop_event = threading.Event()
        
        # Queue for thread → GUI communication
        self.out_q = queue.Queue()
        
        # History file
        self.history_file = "search_history.json"
        self.load_history()
        
        self.style = ttk.Style()
        self._setup_style()
        self._build_ui()
        self.apply_theme()
        self._poll_queue()
        
    def _setup_style(self):
        self.style.theme_use("clam")
        
        self.light_colors = {
            "bg": "#f5f7fa",
            "fg": "#2c3e50",
            "frame": "#ffffff",
            "select_bg": "#3498db",
            "select_fg": "#ffffff",
            "text_bg": "#ffffff",
            "text_fg": "#2c3e50",
            "highlight": "#f1c40f",
            "chart_bg": "#ffffff",
            "success": "#27ae60",
            "warning": "#e67e22",
            "error": "#e74c3c"
        }
        
        self.dark_colors = {
            "bg": "#1a1a2e",
            "fg": "#ecf0f1",
            "frame": "#16213e",
            "select_bg": "#0f3460",
            "select_fg": "#ecf0f1",
            "text_bg": "#0f3460",
            "text_fg": "#ecf0f1",
            "highlight": "#f1c40f",
            "chart_bg": "#0f3460",
            "success": "#2ecc71",
            "warning": "#f39c12",
            "error": "#e74c3c"
        }
        
    def _build_ui(self):
        # Configure grid weights
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
        # Main container
        main_container = ttk.Frame(self.root, padding="10")
        main_container.grid(row=0, column=0, sticky="nsew")
        main_container.grid_rowconfigure(1, weight=1)
        main_container.grid_columnconfigure(0, weight=1)
        
        # ===== Header =====
        header_frame = ttk.Frame(main_container)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        ttk.Label(header_frame, text="🔍 Parallel Text Search Tool", 
                 font=("Arial", 16, "bold")).pack(side="left")
        
        # Theme selector
        theme_frame = ttk.Frame(header_frame)
        theme_frame.pack(side="right")
        ttk.Label(theme_frame, text="Theme:").pack(side="left", padx=(0, 5))
        ttk.Combobox(
            theme_frame,
            textvariable=self.theme,
            values=["light", "dark"],
            state="readonly",
            width=8
        ).pack(side="left")
        theme_frame.winfo_children()[-1].bind("<<ComboboxSelected>>", self.apply_theme)
        
        # ===== Main Paned Window =====
        main_paned = ttk.PanedWindow(main_container, orient="horizontal")
        main_paned.grid(row=1, column=0, sticky="nsew")
        
        # Left Panel - Configuration
        left_panel = ttk.Frame(main_paned)
        main_paned.add(left_panel, weight=1)
        
        # Right Panel - Results
        right_panel = ttk.Frame(main_paned)
        main_paned.add(right_panel, weight=2)
        
        # ===== LEFT PANEL: Configuration =====
        config_notebook = ttk.Notebook(left_panel)
        config_notebook.pack(fill="both", expand=True)
        
        # Tab 1: Search Configuration
        search_tab = ttk.Frame(config_notebook)
        config_notebook.add(search_tab, text="Search")
        
        # File selection
        file_frame = ttk.LabelFrame(search_tab, text="File Selection", padding="10")
        file_frame.pack(fill="x", pady=(0, 10))
        
        ttk.Label(file_frame, text="File Path:").grid(row=0, column=0, sticky="w", pady=5)
        file_entry = ttk.Entry(file_frame, textvariable=self.file_path, width=40)
        file_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        ttk.Button(file_frame, text="Browse", command=self.choose_file, width=10)\
            .grid(row=0, column=2, padx=5)
        
        # Search term
        term_frame = ttk.LabelFrame(search_tab, text="Search Term", padding="10")
        term_frame.pack(fill="x", pady=(0, 10))
        
        ttk.Label(term_frame, text="Search for:").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Entry(term_frame, textvariable=self.target, width=40)\
            .grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        # Performance Settings
        perf_frame = ttk.LabelFrame(search_tab, text="Performance Settings", padding="10")
        perf_frame.pack(fill="x", pady=(0, 10))
        
        # Chunk size
        ttk.Label(perf_frame, text="Chunk Size:").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Spinbox(perf_frame, from_=100, to=10000, increment=100, 
                   textvariable=self.chunk_size, width=15).grid(row=0, column=1, sticky="w", padx=5, pady=5)
        ttk.Label(perf_frame, text="lines per chunk").grid(row=0, column=2, sticky="w", padx=5)
        
        # Workers
        ttk.Label(perf_frame, text="Workers:").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Spinbox(perf_frame, from_=1, to=multiprocessing.cpu_count() * 4, 
                   textvariable=self.max_workers, width=15).grid(row=1, column=1, sticky="w", padx=5, pady=5)
        ttk.Label(perf_frame, text=f"(CPU: {multiprocessing.cpu_count()})").grid(row=1, column=2, sticky="w", padx=5)
        
        # Checkboxes
        ttk.Checkbutton(perf_frame, text="Use Processes instead of Threads", 
                       variable=self.use_processes).grid(row=2, column=0, columnspan=3, sticky="w", pady=10)
        
        ttk.Label(perf_frame, text="Max Display Lines:").grid(row=3, column=0, sticky="w", pady=5)
        ttk.Spinbox(perf_frame, from_=50, to=10000, increment=50, 
                   textvariable=self.max_display_lines, width=15).grid(row=3, column=1, sticky="w", padx=5, pady=5)
        
        # Tab 2: History
        history_tab = ttk.Frame(config_notebook)
        config_notebook.add(history_tab, text="History")
        
        history_frame = ttk.Frame(history_tab)
        history_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.history_listbox = tk.Listbox(history_frame, height=15, font=("Arial", 10))
        scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_listbox.yview)
        self.history_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.history_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        btn_frame = ttk.Frame(history_frame)
        btn_frame.pack(fill="x", pady=(10, 0))
        
        ttk.Button(btn_frame, text="Load Selected", command=self.load_selected_history).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Clear History", command=self.clear_history).pack(side="left", padx=2)
        
        # Action Buttons
        action_frame = ttk.Frame(left_panel)
        action_frame.pack(fill="x", pady=(10, 0))
        
        ttk.Button(action_frame, text="Sequential Search", command=self.start_sequential,
                  style="Accent.TButton").pack(side="left", fill="x", expand=True, padx=2)
        ttk.Button(action_frame, text="Parallel Search", command=self.start_parallel,
                  style="Accent.TButton").pack(side="left", fill="x", expand=True, padx=2)
        ttk.Button(action_frame, text="Compare Both", command=self.start_compare,
                  style="Accent.TButton").pack(side="left", fill="x", expand=True, padx=2)
        
        # Control Buttons
        control_frame = ttk.Frame(left_panel)
        control_frame.pack(fill="x", pady=(10, 0))
        
        self.stop_btn = ttk.Button(control_frame, text="Stop", command=self.stop_search, 
                                  state="disabled", style="Stop.TButton")
        self.stop_btn.pack(side="left", fill="x", expand=True, padx=2)
        
        ttk.Button(control_frame, text="Clear Results", command=self.clear).pack(side="left", fill="x", expand=True, padx=2)
        ttk.Button(control_frame, text="Export Results", command=self.export_results).pack(side="left", fill="x", expand=True, padx=2)
        
        # Progress
        progress_frame = ttk.Frame(left_panel)
        progress_frame.pack(fill="x", pady=(20, 0))
        
        self.progress = ttk.Progressbar(progress_frame, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x", pady=(0, 5))
        
        self.progress_label = ttk.Label(progress_frame, text="0%", font=("Arial", 9))
        self.progress_label.pack(anchor="center")
        
        self.status_label = ttk.Label(left_panel, text="Ready", font=("Arial", 9), foreground="gray")
        self.status_label.pack(fill="x", pady=(10, 0))
        
        # ===== RIGHT PANEL: Results =====
        results_notebook = ttk.Notebook(right_panel)
        results_notebook.pack(fill="both", expand=True)
        
        # Tab 1: Text Results
        text_tab = ttk.Frame(results_notebook)
        results_notebook.add(text_tab, text="Text Results")
        
        self.txt = scrolledtext.ScrolledText(
            text_tab,
            wrap="word",
            font=("Consolas", 10),
            undo=True,
            height=20
        )
        self.txt.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Configure text tags
        self.txt.tag_configure("match", background=self.light_colors["highlight"], foreground="black")
        self.txt.tag_configure("header", font=("Segoe UI", 12, "bold"), foreground="#2c3e50")
        self.txt.tag_configure("subheader", font=("Segoe UI", 10, "bold"), foreground="#3498db")
        self.txt.tag_configure("time_good", foreground=self.light_colors["success"])
        self.txt.tag_configure("time_ok", foreground=self.light_colors["warning"])
        self.txt.tag_configure("time_slow", foreground=self.light_colors["error"])
        self.txt.tag_configure("stats", font=("Consolas", 9), foreground="#7f8c8d")
        
        # Tab 2: Chart View
        chart_tab = ttk.Frame(results_notebook)
        results_notebook.add(chart_tab, text="Charts")
        
        # Chart container
        chart_container = ttk.Frame(chart_tab)
        chart_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Comparison chart
        self.chart_canvas = ChartCanvas(chart_container, width=600, height=400)
        self.chart_canvas.pack(fill="both", expand=True, pady=(0, 20))
        
        # Stats frame
        stats_frame = ttk.LabelFrame(chart_container, text="Performance Statistics", padding="10")
        stats_frame.pack(fill="x", pady=(0, 10))
        
        self.stats_label = ttk.Label(stats_frame, text="No comparison data available", 
                                    font=("Arial", 10))
        self.stats_label.pack()
        
        # Tab 3: Summary
        summary_tab = ttk.Frame(results_notebook)
        results_notebook.add(summary_tab, text="Summary")
        
        self.summary_text = scrolledtext.ScrolledText(
            summary_tab,
            wrap="word",
            font=("Arial", 10),
            height=20
        )
        self.summary_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Configure summary tags
        self.summary_text.tag_configure("title", font=("Arial", 14, "bold"), foreground="#2c3e50")
        self.summary_text.tag_configure("section", font=("Arial", 11, "bold"), foreground="#3498db")
        self.summary_text.tag_configure("item", font=("Arial", 10))
        self.summary_text.tag_configure("value", font=("Arial", 10, "bold"))
        self.summary_text.tag_configure("good", foreground=self.light_colors["success"])
        self.summary_text.tag_configure("warning", foreground=self.light_colors["warning"])
        
        # Configure column weights
        file_frame.columnconfigure(1, weight=1)
        term_frame.columnconfigure(1, weight=1)
        perf_frame.columnconfigure(1, weight=0)
        
        # Configure button styles
        self.style.configure("Accent.TButton", font=("Arial", 10, "bold"))
        self.style.configure("Stop.TButton", font=("Arial", 10, "bold"), foreground="white", background="#e74c3c")
        self.style.map("Stop.TButton", background=[("active", "#c0392b")])
        
    def apply_theme(self, event=None):
        colors = self.dark_colors if self.theme.get() == "dark" else self.light_colors
        
        # Apply to root
        self.root.configure(bg=colors["bg"])
        
        # Apply styles
        self.style.configure("TFrame", background=colors["bg"])
        self.style.configure("TLabel", background=colors["bg"], foreground=colors["fg"])
        self.style.configure("TButton", background=colors["frame"], foreground=colors["fg"])
        self.style.configure("TLabelframe", background=colors["bg"], foreground=colors["fg"])
        self.style.configure("TLabelframe.Label", background=colors["bg"], foreground=colors["fg"])
        self.style.configure("TNotebook", background=colors["bg"])
        self.style.configure("TNotebook.Tab", background=colors["frame"], foreground=colors["fg"])
        self.style.map("TNotebook.Tab", background=[("selected", colors["select_bg"])])
        
        # Apply to text widgets
        self.txt.configure(
            bg=colors["text_bg"],
            fg=colors["text_fg"],
            insertbackground=colors["fg"],
            selectbackground=colors["select_bg"],
            selectforeground=colors["select_fg"]
        )
        
        self.summary_text.configure(
            bg=colors["text_bg"],
            fg=colors["text_fg"],
            insertbackground=colors["fg"],
            selectbackground=colors["select_bg"],
            selectforeground=colors["select_fg"]
        )
        
        # Apply to chart
        self.chart_canvas.configure(bg=colors["chart_bg"])
        
        # Apply to listbox
        self.history_listbox.configure(
            bg=colors["text_bg"],
            fg=colors["text_fg"],
            selectbackground=colors["select_bg"],
            selectforeground=colors["select_fg"]
        )
        
        # Update match highlight
        self.txt.tag_configure("match", background=colors["highlight"])
        
    def choose_file(self):
        fp = filedialog.askopenfilename(
            title="Select text file",
            filetypes=[("Text files", "*.txt"), ("Log files", "*.log"), 
                      ("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if fp:
            self.file_path.set(fp)
            
    def clear(self):
        """Clear current results but keep history"""
        self.txt.delete("1.0", tk.END)
        self.summary_text.delete("1.0", tk.END)
        self.chart_canvas.delete("all")
        self.stats_label.config(text="No comparison data available")
        self.progress["value"] = 0
        self.progress_label.config(text="0%")
        self.status_label.config(text="Ready")
        self.current_results = None
        
    def stop_search(self):
        self.stop_event.set()
        self.status_label.config(text="Stopping...", foreground="orange")
        
    # ======== Queue Polling ========
    def _poll_queue(self):
        try:
            while True:
                kind, data = self.out_q.get_nowait()
                
                if kind == "info":
                    self.status_label.config(text=data)
                elif kind == "progress":
                    progress_value = data * 100
                    self.progress["value"] = progress_value
                    self.progress_label.config(text=f"{progress_value:.1f}%")
                elif kind == "result":
                    self._display_result(data)
                    self._set_buttons_running(False)
                    self.progress["value"] = 100
                    self.progress_label.config(text="100%")
                    self.status_label.config(text="Search completed!", foreground="green")
                elif kind == "compare":
                    self._display_compare(data)
                    self._set_buttons_running(False)
                    self.progress["value"] = 100
                    self.progress_label.config(text="100%")
                    self.status_label.config(text="Comparison completed!", foreground="green")
                elif kind == "add_history":
                    self.add_to_history(data)
                elif kind == "error":
                    messagebox.showerror("Error", data)
                    self._set_buttons_running(False)
                    self.status_label.config(text="Error occurred", foreground="red")
                    
        except queue.Empty:
            pass
            
        self.root.after(100, self._poll_queue)
        

