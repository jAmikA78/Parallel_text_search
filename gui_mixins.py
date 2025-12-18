import tkinter as tk
from tkinter import ttk, messagebox
import time
import json
import os
import multiprocessing
import threading
from datetime import datetime

from file_utils import read_file_lines
from search import sequential_search, parallel_search


class HistoryMixin:
    def load_history(self):
        """Load search history from file"""
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r') as f:
                    self.search_history = json.load(f)
        except:
            self.search_history = []

    def save_history(self):
        """Save search history to file"""
        try:
            with open(self.history_file, 'w') as f:
                json.dump(self.search_history[-50:], f, indent=2)  # Keep last 50 entries
        except:
            pass

    def add_to_history(self, result):
        """Add a search result to history"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        history_entry = {
            "timestamp": timestamp,
            "file": self.file_path.get(),
            "target": self.target.get(),
            "method": result.get("method", ""),
            "time": result.get("time", 0),
            "count": result.get("count", 0),
            "chunk_size": self.chunk_size.get(),
            "workers": self.max_workers.get(),
            "use_processes": self.use_processes.get()
        }
        self.search_history.append(history_entry)
        self.save_history()
        self.update_history_list()

    def update_history_list(self):
        """Update the history listbox"""
        self.history_listbox.delete(0, tk.END)
        for entry in reversed(self.search_history[-20:]):  # Show last 20
            display_text = f"{entry['timestamp']} - {entry['method']}: {entry['count']} matches in {entry['time']:.3f}s"
            self.history_listbox.insert(tk.END, display_text)

    def load_selected_history(self):
        """Load selected history entry into search fields"""
        selection = self.history_listbox.curselection()
        if selection:
            idx = len(self.search_history) - selection[0] - 1
            entry = self.search_history[idx]
            self.file_path.set(entry["file"])
            self.target.set(entry["target"])
            self.chunk_size.set(entry["chunk_size"])
            self.max_workers.set(entry["workers"])
            self.use_processes.set(entry["use_processes"])

    def clear_history(self):
        """Clear search history"""
        if messagebox.askyesno("Clear History", "Are you sure you want to clear all search history?"):
            self.search_history = []
            self.save_history()
            self.update_history_list()


class DisplayMixin:
    def _display_result(self, info):
        self.txt.delete("1.0", tk.END)

        # Header
        self.txt.insert(tk.END, f"🔍 {info['method']} Results\n", "header")
        self.txt.insert(tk.END, f"{'='*50}\n\n")

        # Statistics
        time_tag = "time_good" if info['time'] < 1 else "time_ok" if info['time'] < 5 else "time_slow"
        self.txt.insert(tk.END, "📊 Statistics:\n", "subheader")
        self.txt.insert(tk.END, f"  • Matches found: {info['count']:,}\n")
        self.txt.insert(tk.END, f"  • Time taken: ", "stats")
        self.txt.insert(tk.END, f"{info['time']:.4f} seconds\n", time_tag)
        self.txt.insert(tk.END, f"  • File: {self.file_path.get()}\n", "stats")
        self.txt.insert(tk.END, f"  • Search term: '{self.target.get()}'\n\n", "stats")

        # Matches
        if info['matches']:
            self.txt.insert(tk.END, f"📝 Matches (showing {len(info['matches'])} of {info['count']:,}):\n", "subheader")
            self.txt.insert(tk.END, f"{'-'*50}\n\n")

            target = self.target.get()
            for line_num, line_text in info['matches']:
                # Format line number
                start = f"{line_num:6d} │ "
                self.txt.insert(tk.END, start, "stats")

                # Highlight matches in line
                pos = 0
                lower_line = line_text.lower()
                lower_target = target.lower()

                while True:
                    idx = lower_line.find(lower_target, pos)
                    if idx == -1:
                        self.txt.insert(tk.END, line_text[pos:] + "\n")
                        break
                    self.txt.insert(tk.END, line_text[pos:idx])
                    self.txt.insert(tk.END, line_text[idx:idx+len(target)], "match")
                    pos = idx + len(target)
        else:
            self.txt.insert(tk.END, "❌ No matches found.\n")

        # Update summary tab
        self._update_summary(info)

    def _display_compare(self, info):
        self.txt.delete("1.0", tk.END)

        # Header
        self.txt.insert(tk.END, "⚡ Performance Comparison\n", "header")
        self.txt.insert(tk.END, f"{'='*50}\n\n")

        # Statistics
        self.txt.insert(tk.END, "📊 Comparison Results:\n", "subheader")

        # Sequential
        seq_time_tag = "time_good" if info['seq_time'] < 1 else "time_ok" if info['seq_time'] < 5 else "time_slow"
        self.txt.insert(tk.END, "  Sequential Search:\n")
        self.txt.insert(tk.END, "    • Time: ", "stats")
        self.txt.insert(tk.END, f"{info['seq_time']:.4f}s\n", seq_time_tag)
        self.txt.insert(tk.END, f"    • Matches: {info['seq_count']:,}\n\n", "stats")

        # Parallel
        par_time_tag = "time_good" if info['par_time'] < 1 else "time_ok" if info['par_time'] < 5 else "time_slow"
        workers = self.max_workers.get()

        self.txt.insert(tk.END, "  Parallel Search:\n")
        self.txt.insert(tk.END, "    • Time: ", "stats")
        self.txt.insert(tk.END, f"{info['par_time']:.4f}s\n", par_time_tag)
        self.txt.insert(tk.END, f"    • Matches: {info['par_count']:,}\n", "stats")
        self.txt.insert(tk.END, f"    • Workers: {workers} "
                                f"({'Processes' if self.use_processes.get() else 'Threads'})\n")
        self.txt.insert(tk.END, f"    • Chunk size: {self.chunk_size.get()}\n\n", "stats")

        # Calculations
        if info['seq_time'] > 0 and info['par_time'] > 0 and workers > 0:
            speedup = info['seq_time'] / info['par_time']
            efficiency = (speedup / workers) * 100
            redundancy = workers - speedup
            utilization = efficiency / 100

            self.txt.insert(
                tk.END,
                f"⚡ Speedup: {speedup:.2f}x\n",
                "time_good" if speedup > 1 else "time_slow"
            )

            self.txt.insert(
                tk.END,
                f"📈 Efficiency: {efficiency:.1f}%\n",
                "time_good" if efficiency >= 60 else "time_ok"
            )

            self.txt.insert(
                tk.END,
                f"🔁 Redundancy: {redundancy:.2f}\n",
                "time_ok"
            )

            self.txt.insert(
                tk.END,
                f"🧠 Utilization: {utilization:.2f}\n\n",
                "time_good" if utilization >= 0.6 else "time_ok"
            )

        # Formulas Section
        self.txt.insert(tk.END, "📐 Formulas Used:\n", "subheader")
        self.txt.insert(tk.END, "-" * 50 + "\n")
        self.txt.insert(tk.END, "Speedup     = ts / tp\n")
        self.txt.insert(tk.END, "Efficiency  = ts / (n x tp) \n")
        self.txt.insert(tk.END, "Redundancy  = W(n) / W(1)\n")
        self.txt.insert(tk.END, "Utilization = W(n) / (n x tp)\n")


        # Draw chart
        self._draw_comparison_chart(info)

        # Update summary
        self._update_comparison_summary(info)

    def _draw_comparison_chart(self, info):
        """Draw comparison chart"""
        labels = ["Sequential", f"Parallel\n({self.max_workers.get()} workers)"]
        values = [info['seq_time'], info['par_time']]

        self.chart_canvas.draw_bar_chart(
            labels=labels,
            values=values,
            title="Search Time Comparison (seconds)"
        )

        # Update stats label
        if info['par_time'] > 0 and info['seq_time'] > 0:
            speedup = info['seq_time'] / info['par_time']
            self.stats_label.config(
                text=f"Speedup: {speedup:.2f}x • Efficiency: {(speedup/self.max_workers.get()*100):.1f}% • Time saved: {(info['seq_time']-info['par_time']):.3f}s"
            )

    def _update_summary(self, info):
        """Update summary tab for single search"""
        self.summary_text.delete("1.0", tk.END)

        self.summary_text.insert(tk.END, "📋 Search Summary\n\n", "title")

        self.summary_text.insert(tk.END, "🔍 Search Details\n", "section")
        self.summary_text.insert(tk.END, f"  Method: ", "item")
        self.summary_text.insert(tk.END, f"{info['method']}\n", "value")
        self.summary_text.insert(tk.END, f"  File: ", "item")
        self.summary_text.insert(tk.END, f"{self.file_path.get()}\n", "value")
        self.summary_text.insert(tk.END, f"  Search term: ", "item")
        self.summary_text.insert(tk.END, f"'{self.target.get()}'\n\n", "value")

        self.summary_text.insert(tk.END, "📊 Performance\n", "section")
        self.summary_text.insert(tk.END, f"  Time taken: ", "item")
        time_text = f"{info['time']:.4f} seconds\n"
        if info['time'] < 0.1:
            self.summary_text.insert(tk.END, time_text, ("value", "good"))
        elif info['time'] < 1:
            self.summary_text.insert(tk.END, time_text, ("value", "warning"))
        else:
            self.summary_text.insert(tk.END, time_text, "value")

        self.summary_text.insert(tk.END, f"  Matches found: ", "item")
        self.summary_text.insert(tk.END, f"{info['count']:,}\n", "value")

        if info['count'] > 0:
            avg_time_per_match = info['time'] / info['count'] if info['count'] > 0 else 0
            self.summary_text.insert(tk.END, f"  Avg time per match: ", "item")
            self.summary_text.insert(tk.END, f"{avg_time_per_match:.6f}s\n\n", "value")

    def _update_comparison_summary(self, info):
        """Update summary tab for comparison"""
        self.summary_text.delete("1.0", tk.END)

        self.summary_text.insert(tk.END, "📊 Performance Comparison Summary\n\n", "title")

        self.summary_text.insert(tk.END, "⚡ Results\n", "section")

        # Sequential
        self.summary_text.insert(tk.END, "  Sequential Search:\n", "item")
        self.summary_text.insert(tk.END, f"    • Time: {info['seq_time']:.4f}s\n", "value")
        self.summary_text.insert(tk.END, f"    • Matches: {info['seq_count']:,}\n", "value")

        # Parallel
        self.summary_text.insert(tk.END, "\n  Parallel Search:\n", "item")
        self.summary_text.insert(tk.END, f"    • Time: {info['par_time']:.4f}s\n", "value")
        self.summary_text.insert(tk.END, f"    • Matches: {info['par_count']:,}\n", "value")
        self.summary_text.insert(tk.END, f"    • Workers: {self.max_workers.get()}\n", "value")
        self.summary_text.insert(tk.END, f"    • Chunk size: {self.chunk_size.get()}\n", "value")

        # Analysis
        if info['par_time'] > 0 and info['seq_time'] > 0:
            speedup = info['seq_time'] / info['par_time']
            time_saved = info['seq_time'] - info['par_time']
            efficiency = (speedup / self.max_workers.get()) * 100

            self.summary_text.insert(tk.END, "\n📈 Analysis\n", "section")

            self.summary_text.insert(tk.END, f"  Speedup factor: ", "item")
            speedup_text = f"{speedup:.2f}x"
            if speedup > 1.5:
                self.summary_text.insert(tk.END, speedup_text + " 🚀\n", ("value", "good"))
            elif speedup > 1:
                self.summary_text.insert(tk.END, speedup_text + " ⚡\n", ("value", "warning"))
            else:
                self.summary_text.insert(tk.END, speedup_text + " ⚠️\n", "value")

            self.summary_text.insert(tk.END, f"  Time saved: ", "item")
            self.summary_text.insert(tk.END, f"{time_saved:.3f}s\n", "value")

            self.summary_text.insert(tk.END, f"  Parallel efficiency: ", "item")
            efficiency_text = f"{efficiency:.1f}%"
            if efficiency > 70:
                self.summary_text.insert(tk.END, efficiency_text + " ✅\n", ("value", "good"))
            elif efficiency > 40:
                self.summary_text.insert(tk.END, efficiency_text + " ⚠️\n", ("value", "warning"))
            else:
                self.summary_text.insert(tk.END, efficiency_text + " ❌\n", "value")

            # Recommendation
            self.summary_text.insert(tk.END, "\n💡 Recommendation\n", "section")
            if speedup > 1.2:
                self.summary_text.insert(tk.END, "  Use parallel search for this workload.\n", "good")
            elif self.max_workers.get() > multiprocessing.cpu_count():
                self.summary_text.insert(tk.END, f"  Try reducing workers to {multiprocessing.cpu_count()} or less.\n", "warning")
            else:
                self.summary_text.insert(tk.END, "  Sequential search may be sufficient for this case.\n", "item")


class WorkerMixin:
    def _seq_worker(self):
        try:
            t0 = time.perf_counter()
            lines = read_file_lines(self.file_path.get())
            if self.stop_event.is_set(): return
            self.out_q.put(("info", f"Total lines loaded: {len(lines):,}"))

            found = sequential_search(lines, self.target.get())
            if self.stop_event.is_set(): return
            t1 = time.perf_counter()

            result = {
                "method": "Sequential Search",
                "time": t1 - t0,
                "count": len(found),
                "matches": found[:self.max_display_lines.get()]
            }
            self.current_results = result
            self.out_q.put(("result", result))
            self.out_q.put(("add_history", result))

        except Exception as e:
            self.out_q.put(("error", str(e)))

    def _par_worker(self):
        try:
            t0 = time.perf_counter()
            lines = read_file_lines(self.file_path.get())
            if self.stop_event.is_set(): return
            self.out_q.put(("info", f"Total lines loaded: {len(lines):,}"))

            def progress_cb(frac):
                if self.stop_event.is_set():
                    raise KeyboardInterrupt
                self.out_q.put(("progress", frac))

            found = parallel_search(
                lines, self.target.get(),
                chunk_size=self.chunk_size.get(),
                max_workers=self.max_workers.get(),
                use_processes=self.use_processes.get(),
                progress_callback=progress_cb
            )
            t1 = time.perf_counter()

            result = {
                "method": f"Parallel Search ({self.max_workers.get()} {'Processes' if self.use_processes.get() else 'Threads'})",
                "time": t1 - t0,
                "count": len(found),
                "matches": found[:self.max_display_lines.get()]
            }
            self.current_results = result
            self.out_q.put(("result", result))
            self.out_q.put(("add_history", result))

        except Exception as e:
            self.out_q.put(("error", str(e)))

    def _compare_worker(self):
        try:
            lines = read_file_lines(self.file_path.get())
            if self.stop_event.is_set(): return
            self.out_q.put(("info", f"Lines loaded: {len(lines):,}"))

            # Sequential
            t0 = time.perf_counter()
            seq_matches = sequential_search(lines, self.target.get())
            seq_time = time.perf_counter() - t0
            if self.stop_event.is_set(): return

            self.out_q.put(("info", f"Sequential search completed: {seq_time:.4f}s"))

            # Parallel
            def progress_cb(frac):
                if self.stop_event.is_set():
                    raise KeyboardInterrupt
                self.out_q.put(("progress", frac))

            t0 = time.perf_counter()
            par_matches = parallel_search(
                lines, self.target.get(),
                chunk_size=self.chunk_size.get(),
                max_workers=self.max_workers.get(),
                use_processes=self.use_processes.get(),
                progress_callback=progress_cb
            )
            par_time = time.perf_counter() - t0

            result = {
                "method": "Comparison",
                "seq_time": seq_time,
                "par_time": par_time,
                "seq_count": len(seq_matches),
                "par_count": len(par_matches),
                "seq_matches": seq_matches[:self.max_display_lines.get()],
                "par_matches": par_matches[:self.max_display_lines.get()]
            }
            self.current_results = result
            self.out_q.put(("compare", result))

        except Exception as e:
            self.out_q.put(("error", str(e)))


class ActionMixin:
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

    def export_results(self):
        """Export current results to file"""
        if not self.current_results:
            messagebox.showwarning("No Results", "No results to export.")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                if filename.endswith('.json'):
                    with open(filename, 'w') as f:
                        json.dump(self.current_results, f, indent=2)
                else:
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(f"Search Results\n")
                        f.write(f"File: {self.file_path.get()}\n")
                        f.write(f"Target: {self.target.get()}\n")
                        f.write(f"Method: {self.current_results.get('method', 'N/A')}\n")
                        f.write(f"Time: {self.current_results.get('time', 0):.4f}s\n")
                        f.write(f"Matches: {self.current_results.get('count', 0)}\n")
                        f.write("-" * 50 + "\n\n")
                        for line_num, line_text in self.current_results.get('matches', []):
                            f.write(f"{line_num:6d} | {line_text}\n")
                messagebox.showinfo("Export Successful", f"Results exported to {filename}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export: {str(e)}")

    def _validate_inputs(self):
        if not self.file_path.get():
            messagebox.showwarning("Missing File", "Please select a file to search.")
            return False
        if not self.target.get().strip():
            messagebox.showwarning("Missing Term", "Please enter a search term.")
            return False
        return True

    def start_sequential(self):
        if not self._validate_inputs(): return
        self._start_search("sequential")

    def start_parallel(self):
        if not self._validate_inputs(): return
        self._start_search("parallel")

    def start_compare(self):
        if not self._validate_inputs(): return
        self._start_search("compare")

    def _start_search(self, mode):
        self.clear()
        self.stop_event.clear()
        self._set_buttons_running(True)
        self.progress["value"] = 0
        self.progress_label.config(text="0%")

        if mode == "sequential":
            self.search_thread = threading.Thread(target=self._seq_worker, daemon=True)
            self.status_label.config(text="Running sequential search...", foreground="blue")
        elif mode == "parallel":
            self.search_thread = threading.Thread(target=self._par_worker, daemon=True)
            self.status_label.config(text="Running parallel search...", foreground="green")
        else:  # compare
            self.search_thread = threading.Thread(target=self._compare_worker, daemon=True)
            self.status_label.config(text="Running comparison...", foreground="purple")

        self.search_thread.start()

    def _set_buttons_running(self, running):
        state = "disabled" if running else "normal"
        for child in self.root.winfo_children():
            if isinstance(child, ttk.Button):
                child.config(state=state)
        self.stop_btn.config(state="normal" if running else "disabled")