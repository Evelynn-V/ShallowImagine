"""Standalone desktop interface for the offline ShallowImagine generator."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from harness.models import Result
from harness.persona import PERSONAS
from harness.pipeline import ShallowImagion


PAPER = "#F4F1E9"
WHITE = "#FFFDF8"
INK = "#1C2823"
MUTED = "#495B50"
LINE = "#CBD2C4"
GREEN = "#214538"
HIGHLIGHT = "#DDE9D8"
FONT = "Microsoft YaHei UI"

FORMATS = {"同题换行业": "compare", "短回复": "short", "长回复": "long"}
VOICES = {persona.name: key for key, persona in PERSONAS.items()}
EXAMPLES = {
    "下班前开会": "老板总在下班前开会，怎么办？",
    "过年被催婚": "过年被亲戚催婚，怎么回答？",
    "异地恋": "异地恋还有必要继续吗？",
}


class ReplyCard(ttk.Frame):
    def __init__(self, parent: tk.Misc, reply: Result, status: tk.StringVar) -> None:
        super().__init__(parent, style="Card.TFrame", padding=(16, 13))
        self.reply = reply
        self.status = status
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        ttk.Label(
            self, text=reply.meta.get("target_domain_name") or "回复",
            style="Domain.TLabel",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self.body = tk.Text(
            self, width=1, height=4, wrap="char", undo=False, borderwidth=0,
            background=WHITE, foreground=INK, font=(FONT, 12),
            spacing2=5, spacing3=4, highlightthickness=0, padx=2, pady=2,
        )
        self.body.insert("1.0", reply.text)
        self.body.configure(state="disabled")
        self.body.grid(row=1, column=0, sticky="nsew")
        if reply.meta.get("format") != "short":
            scroll = ttk.Scrollbar(self, orient="vertical", command=self.body.yview)
            self.body.configure(yscrollcommand=scroll.set)
            scroll.grid(row=1, column=1, sticky="ns")

        self.actions = ttk.Frame(self, style="Surface.TFrame")
        self.actions.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(9, 0))
        ttk.Button(self.actions, text="复制回复", command=self.copy).pack(side="left")

        lines = []
        shared = reply.meta.get("shared_property")
        if shared and shared != "结构相似、本体不同":
            lines.append(f"联系 · {shared}")
        for mapping in reply.meta.get("mappings", ()):
            lines.append(f"{mapping['from']} → {mapping['to']}")
        if lines:
            self.trace = ttk.Label(
                self, text="\n".join(lines), style="Trace.TLabel",
                padding=(9, 6), justify="left",
            )
            self.trace.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
            self.trace.grid_remove()
            self.trace_button = ttk.Button(
                self.actions, text="它怎么想歪的？", command=self.toggle_trace,
            )
            self.trace_button.pack(side="left", padx=(6, 0))
            self.bind("<Configure>", self.resize_trace)

    def resize_trace(self, event: tk.Event) -> None:
        self.trace.configure(wraplength=max(100, event.width - 54))

    def copy(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.reply.text)
        self.status.set("已复制回复。")

    def toggle_trace(self) -> None:
        if self.trace.winfo_manager():
            self.trace.grid_remove()
            self.trace_button.configure(text="它怎么想歪的？")
        else:
            self.trace.grid()
            self.trace_button.configure(text="收起误读说明")


class DesktopApp(ttk.Frame):
    def __init__(self, root: tk.Tk) -> None:
        super().__init__(root, padding=(24, 18, 24, 16))
        self.pack(fill="both", expand=True)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        self.agent = ShallowImagion()
        self.reply_format = tk.StringVar(value="同题换行业")
        self.voice = tk.StringVar(value=PERSONAS["default"].name)
        self.status = tk.StringVar(value="输入问题，或选一个示例。")
        self.cards: list[ReplyCard] = []

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ttk.Label(header, text="浅度想象", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="ShallowImagine", style="Wordmark.TLabel").pack(
            side="left", padx=(12, 0), pady=(8, 0)
        )
        ttk.Label(header, text="离线恶搞 · 仅供娱乐", style="Trace.TLabel", padding=(8, 4)).pack(
            side="right"
        )

        form = ttk.Frame(self, style="Card.TFrame", padding=(16, 12))
        form.grid(row=1, column=0, sticky="ew", pady=(0, 13))
        form.columnconfigure(0, weight=1)
        ttk.Label(form, text="今天想把什么问题答歪？", style="Domain.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        self.question = tk.Text(
            form, width=1, height=3, wrap="char", undo=True, borderwidth=0,
            background=PAPER, foreground=INK, insertbackground=INK, font=(FONT, 12),
            highlightthickness=1, highlightbackground=LINE, highlightcolor=GREEN,
            padx=9, pady=7,
        )
        self.question.grid(row=1, column=0, sticky="ew")
        self.question.bind("<Control-Return>", self.submit_shortcut)

        examples = ttk.Frame(form, style="Surface.TFrame")
        examples.grid(row=2, column=0, sticky="ew", pady=(6, 8))
        for name, question in EXAMPLES.items():
            ttk.Button(examples, text=name, command=lambda q=question: self.use_example(q)).pack(
                side="left", padx=(0, 7)
            )

        options = ttk.Frame(form, style="Surface.TFrame")
        options.grid(row=3, column=0, sticky="ew")
        for label, variable, values in (
            ("回答形式", self.reply_format, tuple(FORMATS)),
            ("开口的人", self.voice, tuple(VOICES)),
        ):
            ttk.Label(options, text=label, style="Card.TLabel").pack(side="left", padx=(0, 5))
            ttk.Combobox(
                options, textvariable=variable, values=values, state="readonly", width=12,
            ).pack(side="left", padx=(0, 12))
        ttk.Button(options, text="让它开口", style="Primary.TButton", command=self.generate).pack(
            side="right"
        )

        ttk.Label(self, text="回答", style="Section.TLabel").grid(row=2, column=0, sticky="w")
        self.replies = ttk.Frame(self)
        self.replies.grid(row=3, column=0, sticky="nsew", pady=(7, 9))
        self.replies.rowconfigure(0, weight=1)
        ttk.Label(self, textvariable=self.status, style="Status.TLabel").grid(
            row=4, column=0, sticky="w"
        )
        ttk.Label(self, text="Ctrl+Enter 生成", style="Status.TLabel").grid(
            row=4, column=0, sticky="e"
        )
        self.question.focus_set()

    def use_example(self, question: str) -> None:
        self.question.delete("1.0", "end")
        self.question.insert("1.0", question)
        self.question.focus_set()
        self.generate()

    def submit_shortcut(self, _event: tk.Event) -> str:
        self.generate()
        return "break"

    def generate(self) -> None:
        question = self.question.get("1.0", "end-1c").strip()
        if not question:
            self.status.set("请先输入一个问题。")
            self.question.focus_set()
            return

        persona = VOICES[self.voice.get()]
        reply_format = FORMATS[self.reply_format.get()]
        if reply_format == "compare":
            replies = self.agent.compare_short(question, persona=persona)
        else:
            replies = [self.agent.generate(question, persona=persona, short=reply_format == "short")]

        for card in self.cards:
            card.destroy()
        self.cards.clear()
        for col in range(2):
            self.replies.columnconfigure(col, weight=int(col < len(replies)), uniform="replies")
        for col, reply in enumerate(replies):
            card = ReplyCard(self.replies, reply, self.status)
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0))
            self.cards.append(card)
        if replies[0].meta["guarded"]:
            self.status.set("已切换到纯虚构场景。")
        else:
            self.status.set(f"已生成 {len(replies)} 条回复。")


def make_window() -> tuple[tk.Tk, DesktopApp]:
    root = tk.Tk()
    root.title("浅度想象 · ShallowImagine")
    root.geometry("870x650")
    root.minsize(720, 560)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), foreground=INK, background=PAPER)
    style.configure("Card.TFrame", background=WHITE, borderwidth=1, relief="solid", bordercolor=LINE)
    style.configure("Surface.TFrame", background=WHITE)
    style.configure("Card.TLabel", background=WHITE)
    style.configure("Title.TLabel", font=(FONT, 25, "bold"), foreground=GREEN)
    style.configure("Wordmark.TLabel", font=("Segoe UI", 12), foreground=MUTED)
    style.configure("Domain.TLabel", font=(FONT, 12, "bold"), background=WHITE, foreground=GREEN)
    style.configure("Section.TLabel", font=(FONT, 11, "bold"), foreground=GREEN)
    style.configure("Status.TLabel", foreground=MUTED)
    style.configure("Trace.TLabel", background=HIGHLIGHT, foreground=GREEN)
    style.configure("TButton", padding=(9, 3), background=PAPER, bordercolor=LINE)
    style.map("TButton", background=[("active", HIGHLIGHT)])
    style.configure("Primary.TButton", padding=(18, 5), foreground=WHITE, background=GREEN)
    style.map("Primary.TButton", background=[("active", "#2F5A4A")])
    return root, DesktopApp(root)


def main() -> None:
    root, _app = make_window()
    root.mainloop()


if __name__ == "__main__":
    main()
