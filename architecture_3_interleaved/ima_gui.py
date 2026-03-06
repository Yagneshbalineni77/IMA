"""
=============================================================================
IMA Generator — Tkinter GUI
=============================================================================
Run with:  python ima_gui.py
=============================================================================
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import json, os, subprocess, sys, threading
from generator import intelligent_architecture_selector
from tradeoff_analyzer import generate_tradeoff_report

# ── Color palette ─────────────────────────────────────────────────────────
BG      = "#0d1117"
PANEL   = "#161b22"
BORDER  = "#30363d"
ACCENT  = "#238636"
ACCENT2 = "#1f6feb"
TEXT    = "#e6edf3"
MUTED   = "#8b949e"
RED     = "#f85149"
GOLD    = "#d29922"
GREEN   = "#3fb950"
CYAN    = "#79c0ff"
FONT_UI = ("Segoe UI", 10)
FONT_H  = ("Segoe UI", 12, "bold")
FONT_MONO = ("Consolas", 9)


ARCH_COLORS = {
    "monolithic":  "#58a6ff",
    "banked":      "#3fb950",
    "interleaved": "#d29922",
    "multi_port":  "#bc8cff",
    "replicated":  "#ff7b72",
}


class IMAGui(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Intelligent Memory Architect (IMA) Generator")
        self.configure(bg=BG)
        self.geometry("1200x780")
        self.minsize(1000, 650)
        self.resizable(True, True)

        self._build_header()
        self._build_body()
        self._build_statusbar()

    # ── Header ────────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = tk.Frame(self, bg=PANEL, height=52)
        hdr.pack(fill="x", side="top")
        tk.Label(hdr, text="⚡ Intelligent Memory Architect (IMA) Generator",
                 bg=PANEL, fg=CYAN, font=("Segoe UI", 14, "bold")).pack(side="left", padx=20, pady=14)
        tk.Label(hdr, text="v2.0 — All 6 Architectures",
                 bg=PANEL, fg=MUTED, font=FONT_UI).pack(side="left")

    # ── Main body ─────────────────────────────────────────────────────────
    def _build_body(self):
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=(10, 0))

        # Left: inputs
        left = tk.Frame(body, bg=PANEL, bd=1, relief="flat", width=370)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        self._build_inputs(left)

        # Right: outputs
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        self._build_outputs(right)

    # ── Input panel ───────────────────────────────────────────────────────
    def _build_inputs(self, parent):
        tk.Label(parent, text="INPUT PARAMETERS", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=16, pady=(14, 4))

        canvas = tk.Canvas(parent, bg=PANEL, highlightthickness=0)
        scroll = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        frame  = tk.Frame(canvas, bg=PANEL)

        frame.bind("<Configure>",
                   lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=frame, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True, padx=8)
        scroll.pack(side="right", fill="y")

        self.vars = {}

        params = [
            ("memory_size",    "Memory Size (KB)",    "int",    64,   [4,8,16,32,64,128,256,512,1024,2048]),
            ("data_width",     "Data Width (bits)",   "int",    32,   [8,16,32,64,128,256]),
            ("num_ports",      "Total Ports",         "int",    2,    list(range(1, 9))),
            ("read_ports",     "Read Ports",          "int",    1,    list(range(0, 9))),
            ("write_ports",    "Write Ports",         "int",    1,    list(range(0, 9))),
            ("priority",       "Priority",            "str",    "bandwidth", ["bandwidth","latency","power"]),
            ("clock_frequency","Clock Freq (MHz)",    "int",    500,  [50,100,150,200,250,300,400,500,600,800,1000,1200,1500,2000,2500,3000]),
            ("access_pattern", "Access Pattern",      "str",    "sequential", ["sequential","random"]),
            ("max_banks",      "Max Banks",           "int",    4,    [1,2,4,8,16,32]),
            ("pipeline_depth", "Pipeline Depth",      "int",    1,    list(range(0, 6))),
            ("arbiter_type",   "Arbiter Type",        "str",    "round_robin", ["round_robin","priority","age_based","none"]),
        ]

        for key, label, dtype, default, choices in params:
            row = tk.Frame(frame, bg=PANEL)
            row.pack(fill="x", padx=8, pady=4)
            tk.Label(row, text=label, bg=PANEL, fg=TEXT, font=FONT_UI,
                     anchor="w", width=20).pack(side="left")
            var = tk.StringVar(value=str(default))
            self.vars[key] = (var, dtype)
            cb = ttk.Combobox(row, textvariable=var, values=[str(c) for c in choices],
                              width=12, state="readonly", font=FONT_UI)
            cb.pack(side="right")

        # Buttons
        btn_frame = tk.Frame(parent, bg=PANEL)
        btn_frame.pack(fill="x", padx=12, pady=12)

        self._btn(btn_frame, "⚙  Generate Architecture", self._run_generator,
                  ACCENT, "white").pack(fill="x", pady=(0, 6))
        self._btn(btn_frame, "🔬  Run Simulation", self._run_simulation,
                  ACCENT2, "white").pack(fill="x", pady=(0, 6))
        self._btn(btn_frame, "💾  Export config.json", self._export_json,
                  PANEL, MUTED, relief="solid").pack(fill="x")

    def _btn(self, parent, text, cmd, bg, fg, relief="flat"):
        return tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg,
                         font=("Segoe UI", 10, "bold"), relief=relief,
                         cursor="hand2", pady=8, activebackground=bg,
                         activeforeground=fg, bd=1)

    # ── Output panel ──────────────────────────────────────────────────────
    def _build_outputs(self, parent):
        # Top: result card
        card = tk.Frame(parent, bg=PANEL, bd=1, relief="flat")
        card.pack(fill="x", pady=(0, 10))

        self.arch_label = tk.Label(card, text="Architecture: —",
                                   bg=PANEL, fg=CYAN,
                                   font=("Segoe UI", 18, "bold"))
        self.arch_label.pack(anchor="w", padx=20, pady=(16, 2))

        self.stats_label = tk.Label(card, text="Run the generator to see results.",
                                    bg=PANEL, fg=MUTED, font=FONT_UI)
        self.stats_label.pack(anchor="w", padx=20, pady=(0, 16))

        # Notebook: Decision Log / Tradeoff Analysis
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook",        background=BG,    borderwidth=0)
        style.configure("TNotebook.Tab",    background=PANEL, foreground=MUTED,
                        padding=[12, 6],    font=FONT_UI)
        style.map("TNotebook.Tab",
                  background=[("selected", BG)],
                  foreground=[("selected", CYAN)])

        nb = ttk.Notebook(parent)
        nb.pack(fill="both", expand=True)

        # Tab 1: Decision Log
        tab1 = tk.Frame(nb, bg=BG)
        nb.add(tab1, text="  Decision Log  ")
        self.log_box = scrolledtext.ScrolledText(
            tab1, bg="#010409", fg=TEXT, font=FONT_MONO,
            insertbackground=CYAN, relief="flat", padx=12, pady=10)
        self.log_box.pack(fill="both", expand=True)
        self.log_box.insert("end", "Waiting for input...\n")
        self.log_box.configure(state="disabled")

        # Tab 2: Tradeoff Analysis
        tab2 = tk.Frame(nb, bg=BG)
        nb.add(tab2, text="  Tradeoff Analysis  ")
        self.tradeoff_box = scrolledtext.ScrolledText(
            tab2, bg="#010409", fg=TEXT, font=FONT_MONO,
            insertbackground=CYAN, relief="flat", padx=12, pady=10)
        self.tradeoff_box.pack(fill="both", expand=True)
        self.tradeoff_box.insert("end", "Waiting for input...\n")
        self.tradeoff_box.configure(state="disabled")

        # Tab 3: Simulation Output
        tab3 = tk.Frame(nb, bg=BG)
        nb.add(tab3, text="  Simulation  ")
        self.sim_box = scrolledtext.ScrolledText(
            tab3, bg="#010409", fg=GREEN, font=FONT_MONO,
            insertbackground=CYAN, relief="flat", padx=12, pady=10)
        self.sim_box.pack(fill="both", expand=True)
        self.sim_box.insert("end", "Click 'Run Simulation' after generating an architecture.\n")
        self.sim_box.configure(state="disabled")

    # ── Status bar ────────────────────────────────────────────────────────
    def _build_statusbar(self):
        bar = tk.Frame(self, bg=BORDER, height=26)
        bar.pack(fill="x", side="bottom")
        self.status_var = tk.StringVar(value="Ready.")
        tk.Label(bar, textvariable=self.status_var, bg=BORDER, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left", padx=12)

    # ── Actions ───────────────────────────────────────────────────────────
    def _get_config(self):
        config = {}
        for key, (var, dtype) in self.vars.items():
            val = var.get()
            try:
                config[key] = int(val) if dtype == "int" else val
            except ValueError:
                config[key] = val
        return config

    def _run_generator(self):
        config = self._get_config()
        self._set_status("Running IMA Decision Engine...")
        try:
            result = intelligent_architecture_selector(config)
            self.last_result = result
            self.last_config = config
            self._display_result(result)
            self._display_tradeoff(config, result)
            self._set_status(f"✅  Architecture selected: {result['architecture'].upper()}")
        except Exception as e:
            messagebox.showerror("Generator Error", str(e))
            self._set_status(f"❌  Error: {e}")

    def _display_result(self, r):
        arch  = r["architecture"]
        color = ARCH_COLORS.get(arch, CYAN)
        self.arch_label.configure(
            text=f"Architecture: {arch.upper().replace('_', '-')}",
            fg=color)
        self.stats_label.configure(
            text=(f"Banks: {r['num_banks']}  │  Ports: {r['num_ports']}  │  "
                  f"ADDR_WIDTH: {r['addr_width']} bits  │  "
                  f"Pipeline: {r['pipeline_depth']}  │  Arbiter: {r['arbiter_type']}"))

        lines = "\n".join(f"  {i+1}. {l}" for i, l in enumerate(r["decision_log"]))
        peak_bw = r["num_banks"] * r["data_width"] * r["clock"] / 1e3
        summary = (
            f"{'=' * 58}\n"
            f"  IMA DECISION ENGINE OUTPUT\n"
            f"{'=' * 58}\n"
            f"  Architecture   : {arch.upper()}\n"
            f"  DATA_WIDTH     : {r['data_width']} bits\n"
            f"  ADDR_WIDTH     : {r['addr_width']} bits\n"
            f"  NUM_BANKS      : {r['num_banks']}\n"
            f"  NUM_PORTS      : {r['num_ports']}\n"
            f"  ARBITER        : {r['arbiter_type']}\n"
            f"  PIPELINE_DEPTH : {r['pipeline_depth']}\n"
            f"  Peak BW est.   : {peak_bw:.1f} GB/s\n"
            f"{'=' * 58}\n\n"
            f"  Decision Log:\n{lines}\n"
        )
        self._set_textbox(self.log_box, summary)

    def _display_tradeoff(self, config, result):
        report = generate_tradeoff_report(config, result)
        self._set_textbox(self.tradeoff_box, report)

    def _run_simulation(self):
        if not hasattr(self, "last_result"):
            messagebox.showwarning("No Architecture", "Please run the generator first.")
            return
        self._set_status("Launching simulation...")
        self._set_textbox(self.sim_box, "Starting Icarus Verilog simulation...\n")
        threading.Thread(target=self._sim_thread, daemon=True).start()

    def _sim_thread(self):
        try:
            from sim_runner import run_simulation
            log = run_simulation(self.last_result)
            self._set_textbox(self.sim_box, log)
            self._set_status("✅  Simulation complete. GTKWave launched.")
        except Exception as e:
            self._set_textbox(self.sim_box, f"Simulation error:\n{e}")
            self._set_status(f"❌  Simulation failed: {e}")

    def _export_json(self):
        config = self._get_config()
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
            initialfile="config.json")
        if path:
            with open(path, "w") as f:
                json.dump(config, f, indent=4)
            self._set_status(f"✅  Exported to {path}")

    def _set_textbox(self, box, text):
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("end", text)
        box.configure(state="disabled")

    def _set_status(self, msg):
        self.status_var.set(msg)
        self.update_idletasks()


if __name__ == "__main__":
    app = IMAGui()
    app.mainloop()
