"""Desktop GUI. Run:  python app.py"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import storage
from engine import AdvisoryAgent

INK, ACCENT, MUTED = "#1f2937", "#0f766e", "#cbd5e1"
LEVELS = ["Beginner", "Intermediate", "Advanced"]


class AdvisorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Career & Course Advisory System")
        self.geometry("1080x700")
        self.minsize(960, 640)
        self.agent = AdvisoryAgent()
        self.last = None          # (profile, result) waiting to be saved

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground=INK)
        style.configure("Head.TLabel", font=("Segoe UI", 15, "bold"), foreground=ACCENT)
        style.configure("Accent.TButton", background=ACCENT, foreground="white")
        style.map("Accent.TButton", background=[("active", "#115e59")])

        ttk.Label(self, text="AI-Driven Career & Course Advisor",
                  style="Title.TLabel").pack(anchor="w", padx=16, pady=(12, 6))
        body = ttk.Frame(self, padding=(16, 0, 16, 16))
        body.pack(fill="both", expand=True)
        self._build_form(body)
        tabs = ttk.Notebook(body)
        tabs.pack(side="left", fill="both", expand=True, padx=(16, 0))
        self.tabs = tabs
        self._build_result_tab(tabs)
        self._build_history_tab(tabs)
        self.refresh_history()

    # ---------- layout ----------
    def _build_form(self, parent):
        form = ttk.LabelFrame(parent, text="Student profile", padding=12)
        form.pack(side="left", fill="y")
        self.vars = {}
        fields = [("name", "Full name", ""),
                  ("skills", "Technical skills", "e.g. Python, pandas, SQL"),
                  ("subjects", "Favourite subjects", "e.g. statistics, maths"),
                  ("interests", "Core interests", "e.g. data analysis, research")]
        for key, label, hint in fields:
            ttk.Label(form, text=label).pack(anchor="w", pady=(8, 0))
            self.vars[key] = tk.StringVar()
            ttk.Entry(form, textvariable=self.vars[key], width=34).pack(anchor="w")
            if hint:
                ttk.Label(form, text=hint, foreground="#6b7280").pack(anchor="w")
        ttk.Label(form, text="Skill level").pack(anchor="w", pady=(8, 0))
        self.vars["level"] = tk.StringVar(value=LEVELS[0])
        ttk.Combobox(form, textvariable=self.vars["level"], values=LEVELS,
                     state="readonly", width=32).pack(anchor="w")
        ttk.Button(form, text="Get advice", style="Accent.TButton",
                   command=self.run_advice).pack(fill="x", pady=(18, 4))
        ttk.Button(form, text="Save record", command=self.save_record).pack(fill="x", pady=4)
        ttk.Button(form, text="Clear", command=self.clear).pack(fill="x", pady=4)
        self.bind("<Return>", lambda _e: self.run_advice())

    def _build_result_tab(self, tabs):
        tab = ttk.Frame(tabs, padding=12)
        tabs.add(tab, text="Advice")
        self.headline = ttk.Label(tab, text="Fill the profile and press Get advice",
                                  style="Head.TLabel")
        self.headline.pack(anchor="w")
        self.note = ttk.Label(tab, text="", wraplength=640)
        self.note.pack(anchor="w", pady=(2, 8))

        ttk.Label(tab, text="Score for every domain").pack(anchor="w")
        self.chart = tk.Canvas(tab, height=160, background="white", highlightthickness=0)
        self.chart.pack(fill="x", pady=(2, 8))

        ttk.Label(tab, text="Why this domain").pack(anchor="w")
        self.why = ttk.Treeview(tab, columns=("term", "field", "points"),
                                show="headings", height=5)
        for col, text in (("term", "Matched term"), ("field", "Found in"), ("points", "Points")):
            self.why.heading(col, text=text)
        self.why.pack(fill="x", pady=(2, 8))

        ttk.Label(tab, text="Your course roadmap").pack(anchor="w")
        self.roadmap = tk.Text(tab, height=6, wrap="word", relief="flat", padx=8, pady=6)
        self.roadmap.pack(fill="both", expand=True)
        self.roadmap.config(state="disabled")

    def _build_history_tab(self, tabs):
        tab = ttk.Frame(tabs, padding=12)
        tabs.add(tab, text="Saved records")
        bar = ttk.Frame(tab)
        bar.pack(fill="x")
        ttk.Label(bar, text="Search name or domain:").pack(side="left")
        self.query = tk.StringVar()
        self.query.trace_add("write", lambda *_: self.refresh_history())
        ttk.Entry(bar, textvariable=self.query, width=28).pack(side="left", padx=6)
        ttk.Button(bar, text="Export CSV", command=self.export).pack(side="right")
        cols = ("timestamp", "name", "level", "domain")
        self.history = ttk.Treeview(tab, columns=cols, show="headings")
        for col in cols:
            self.history.heading(col, text=col.title())
            self.history.column(col, width=190 if col in ("name", "domain") else 120)
        self.history.pack(fill="both", expand=True, pady=(8, 0))

    # ---------- actions ----------
    def run_advice(self):
        profile = {k: v.get().strip() for k, v in self.vars.items()}
        if not any(c.isalpha() for c in profile["name"]):
            messagebox.showwarning("Missing name", "Please enter your full name.")
            return
        if not (profile["skills"] or profile["subjects"] or profile["interests"]):
            messagebox.showwarning("Missing details",
                                   "Enter at least one skill, subject or interest.")
            return
        result = self.agent.advise(profile["level"], profile["skills"],
                                   profile["subjects"], profile["interests"])
        self.last = (profile, result) if result["domain"] else None
        self.show(result)

    def show(self, result):
        if result["domain"]:
            self.headline.config(
                text=f"{result['domain']}  ({result['share']}% of all matched points)")
        else:
            self.headline.config(text="No recommendation yet")
        self.note.config(text=result["note"])
        self._draw_chart(result["ranking"])
        self.why.delete(*self.why.get_children())
        for term, field, points in result["evidence"]:
            self.why.insert("", "end", values=(term, field, points))
        lines = [f"{i}. {c}" for i, c in enumerate(result["courses"], 1)]
        if result["project"]:
            lines.append(f"\nPractice project: {result['project']}")
        self.roadmap.config(state="normal")
        self.roadmap.delete("1.0", "end")
        self.roadmap.insert("1.0", "\n".join(lines))
        self.roadmap.config(state="disabled")
        self.tabs.select(0)

    def _draw_chart(self, ranking):
        self.chart.delete("all")
        self.chart.update_idletasks()
        width = max(self.chart.winfo_width(), 500)
        top = max(ranking[0][1], 1)
        for i, (domain, score) in enumerate(ranking):
            y = 6 + i * 25
            bar = (width - 250) * score / top
            self.chart.create_text(8, y + 9, text=domain, anchor="w", fill=INK)
            self.chart.create_rectangle(190, y, 190 + bar, y + 18, width=0,
                                        fill=ACCENT if i == 0 and score else MUTED)
            self.chart.create_text(196 + bar, y + 9, text=str(score), anchor="w", fill=INK)

    def save_record(self):
        if not self.last:
            messagebox.showinfo("Nothing to save", "Get advice first.")
            return
        try:
            storage.save(*self.last)
        except OSError as err:
            messagebox.showerror("Save failed", str(err))
            return
        self.last = None          # prevents saving the same advice twice
        self.refresh_history()
        messagebox.showinfo("Saved", "Record added to records.jsonl")

    def refresh_history(self):
        q = self.query.get().lower()
        self.history.delete(*self.history.get_children())
        for r in reversed(storage.load()):
            if q in r["name"].lower() or q in r["domain"].lower():
                self.history.insert("", "end", values=(
                    r["timestamp"].replace("T", " "), r["name"], r["level"], r["domain"]))

    def export(self):
        target = filedialog.asksaveasfilename(defaultextension=".csv",
                                              filetypes=[("CSV", "*.csv")])
        if target:
            count = storage.export_csv(target)
            messagebox.showinfo("Exported", f"{count} record(s) written.")

    def clear(self):
        for key, var in self.vars.items():
            var.set(LEVELS[0] if key == "level" else "")
        self.last = None
        self.headline.config(text="Fill the profile and press Get advice")
        self.note.config(text="")
        self.chart.delete("all")
        self.why.delete(*self.why.get_children())
        self.roadmap.config(state="normal")
        self.roadmap.delete("1.0", "end")
        self.roadmap.config(state="disabled")


if __name__ == "__main__":
    AdvisorApp().mainloop()
