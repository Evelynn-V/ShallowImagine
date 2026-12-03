"""Standalone desktop interface for the offline ShallowImagine generator."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from app.desktop_theme import ACCENT, FONT, SURFACE, TEXT, TRACE, apply_theme, apply_window_caption
from harness.models import Result
from harness.persona import PERSONAS
from harness.pipeline import ShallowImagion


FORMATS = {"同题换行业": "compare", "短回复": "short", "长回复": "long"}
VOICES = {persona.name: key for key, persona in PERSONAS.items()}
EXAMPLES = {
    "下班前开会": "老板总在下班前开会，怎么办？",
    "过年被催婚": "过年被亲戚催婚，怎么回答？",
    "异地恋": "异地恋还有必要继续吗？",
}


class ReplyCard(ttk.Frame):
    def __init__(self, parent: tk.Misc, reply: Result, status: tk.StringVar) -> None:
        super().__init__(parent, style="Panel.TFrame", padding=(18, 15, 18, 10))
        self.reply = reply
        self.status = status
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        heading = ttk.Frame(self, style="Surface.TFrame")
        heading.grid(row=0, column=0, sticky="w", pady=(0, 10))
        tk.Frame(heading, width=4, height=22, background=ACCENT).pack(side="left", padx=(0, 10))
        ttk.Label(
            heading, text=reply.meta.get("target_domain_name") or "回复",
            style="Domain.TLabel",
        ).pack(side="left")

        self.body = tk.Text(
            self, width=1, height=3, wrap="char", undo=False, borderwidth=0,
            background=SURFACE, foreground=TEXT, font=(FONT, 13),
            selectbackground=TRACE, selectforeground=TEXT,
            spacing2=6, spacing3=5, highlightthickness=0, padx=0, pady=0,
        )
        self.body.insert("1.0", reply.text)
        self.body.tag_configure(
            "trace", background=TRACE, foreground=TEXT, font=(FONT, 10),
            lmargin1=9, lmargin2=9, spacing1=2, spacing3=2,
        )
        self.body.mark_set("trace_start", "end-1c")
        self.body.mark_gravity("trace_start", "left")
        self.body.configure(state="disabled")
        self.body.grid(row=1, column=0, sticky="nsew")
        self.scroll = ttk.Scrollbar(
            self, orient="vertical", command=self.body.yview, style="Panel.Vertical.TScrollbar",
        )
        self.body.configure(yscrollcommand=self.update_scrollbar)

        self.actions = ttk.Frame(self, style="Surface.TFrame")
        ttk.Separator(self, style="Panel.TSeparator").grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(7, 3),
        )
        self.actions.grid(row=4, column=0, columnspan=2, sticky="ew")

        lines = []
        shared = reply.meta.get("shared_property")
        if shared and shared != "结构相似、本体不同":
            lines.append(f"联系 · {shared}")
        for mapping in reply.meta.get("mappings", ()):
            lines.append(f"{mapping['from']} → {mapping['to']}")
        if lines:
            self.trace_text = "\n".join(lines)
            self.trace_open = False
            self.trace_button = ttk.Button(
                self.actions, text="查看误读", command=self.toggle_trace, style="Quiet.TButton",
            )
            self.trace_button.pack(side="left", padx=(0, 13))
        ttk.Button(self.actions, text="复制", command=self.copy, style="Quiet.TButton").pack(side="left")

    def update_scrollbar(self, first: str, last: str) -> None:
        self.scroll.set(first, last)
        if float(first) == 0 and float(last) == 1:
            self.scroll.grid_remove()
        elif not self.scroll.winfo_manager():
            self.scroll.grid(row=1, column=1, sticky="ns", padx=(5, 0))

    def copy(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.reply.text)
        self.status.set("已复制回复。")

    def toggle_trace(self) -> None:
        self.body.configure(state="normal")
        if self.trace_open:
            self.body.delete("trace_start", "end-1c")
            self.body.yview_moveto(0)
            self.trace_button.configure(text="查看误读")
        else:
            self.body.insert("end-1c", "\n\n")
            self.body.insert("end-1c", self.trace_text, "trace")
            self.trace_button.configure(text="收起误读")
        self.trace_open = not self.trace_open
        self.body.configure(state="disabled")
        if self.trace_open:
            self.body.see("trace.first")


class DesktopApp(ttk.Frame):
    def __init__(self, root: tk.Tk) -> None:
        super().__init__(root, padding=(29, 16, 29, 18))
        self.pack(fill="both", expand=True)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        self.agent = ShallowImagion()
        self.reply_format = tk.StringVar(value="同题换行业")
        self.voice = tk.StringVar(value=PERSONAS["default"].name)
        self.status = tk.StringVar()
        self.result_title = tk.StringVar(value=self.reply_format.get())
        self.result_hint = tk.StringVar(value="同一个问题，两套行业逻辑。")
        self.cards: list[ReplyCard] = []

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        ttk.Label(header, text="浅度想象", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="ShallowImagine", style="Wordmark.TLabel").pack(
            side="left", padx=(15, 0), pady=(8, 0)
        )
        ttk.Label(header, text="离线 · 仅供娱乐", style="Muted.TLabel").pack(side="right")

        form = ttk.Frame(self, style="Panel.TFrame", padding=(19, 13, 19, 12))
        form.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        form.columnconfigure(0, weight=1)
        ttk.Label(form, text="你的问题", style="Field.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )
        editor = ttk.Frame(form, style="Editor.TFrame", padding=(13, 9))
        editor.grid(row=1, column=0, sticky="ew")
        self.question = tk.Text(
            editor, width=1, height=3, wrap="char", undo=True, borderwidth=0,
            background=SURFACE, foreground=TEXT, insertbackground=ACCENT, font=(FONT, 15),
            selectbackground=TRACE, selectforeground=TEXT, highlightthickness=0, padx=0, pady=0,
        )
        self.question.pack(fill="both", expand=True)
        self.question.bind("<FocusIn>", lambda _event: editor.configure(style="FocusedEditor.TFrame"))
        self.question.bind("<FocusOut>", lambda _event: editor.configure(style="Editor.TFrame"))
        self.question.bind("<Tab>", self.move_focus)
        self.question.bind("<Shift-Tab>", self.move_focus)
        root.bind("<Control-Return>", self.submit_shortcut)

        examples = ttk.Frame(form, style="Surface.TFrame")
        examples.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        for name, question in EXAMPLES.items():
            ttk.Button(
                examples, text=name, command=lambda q=question: self.use_example(q),
                style="Quiet.TButton",
            ).pack(side="left", padx=(0, 10))
        ttk.Button(examples, text="生成回复  ↗", style="Primary.TButton", command=self.generate).pack(
            side="right"
        )

        toolbar = ttk.Frame(self)
        toolbar.grid(row=2, column=0, sticky="ew")
        ttk.Label(toolbar, textvariable=self.result_title, style="Section.TLabel").pack(side="left")
        ttk.Label(toolbar, textvariable=self.result_hint, style="Muted.TLabel").pack(
            side="left", padx=(12, 0), pady=(4, 0),
        )
        voice = ttk.Combobox(
            toolbar, textvariable=self.voice, values=tuple(VOICES), state="readonly",
            width=10, style="Options.TCombobox",
        )
        voice.pack(side="right", padx=(9, 0))
        voice.bind("<<ComboboxSelected>>", self.submit_shortcut)
        self.format_choice = ttk.Combobox(
            toolbar, values=tuple(FORMATS), state="readonly", width=11, style="Options.TCombobox",
        )
        self.format_choice.set("回答形式")
        self.format_choice.pack(side="right")
        self.format_choice.bind("<<ComboboxSelected>>", self.change_format)

        self.replies = ttk.Frame(self)
        self.replies.grid(row=3, column=0, sticky="nsew", pady=(12, 14))
        self.replies.rowconfigure(0, weight=1)
        ttk.Label(self, textvariable=self.status, style="Muted.TLabel").grid(
            row=4, column=0, sticky="w"
        )
        ttk.Label(self, text="Ctrl + Enter 生成", style="Muted.TLabel").grid(
            row=4, column=0, sticky="e"
        )
        self.question.insert("1.0", EXAMPLES["下班前开会"])
        self.generate()
        self.status.set("")

    def use_example(self, question: str) -> None:
        self.question.delete("1.0", "end")
        self.question.insert("1.0", question)
        self.generate()

    def change_format(self, _event: tk.Event) -> None:
        self.reply_format.set(self.format_choice.get())
        self.generate()

    def move_focus(self, event: tk.Event) -> str:
        target = self.question.tk_focusPrev() if event.state & 1 else self.question.tk_focusNext()
        target.focus_set()
        return "break"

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
        label = self.reply_format.get()
        reply_format = FORMATS[label]
        if reply_format == "compare":
            replies = self.agent.compare_short(question, persona=persona)
        else:
            replies = [self.agent.generate(question, persona=persona, short=reply_format == "short")]
        self.result_title.set(label)
        self.result_hint.set("同一个问题，两套行业逻辑。" if reply_format == "compare" else "")

        for card in self.cards:
            card.destroy()
        self.cards.clear()
        for col in range(2):
            self.replies.columnconfigure(col, weight=int(col < len(replies)), uniform="replies")
        for col, reply in enumerate(replies):
            card = ReplyCard(self.replies, reply, self.status)
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 13, 0))
            self.cards.append(card)
        if replies[0].meta["guarded"]:
            self.status.set("已切换到纯虚构场景。")
        else:
            self.status.set(f"已生成 {len(replies)} 条回复。")


def make_window() -> tuple[tk.Tk, DesktopApp]:
    root = tk.Tk()
    root.withdraw()
    root.title("浅度想象 · ShallowImagine")
    root.geometry("960x630")
    root.minsize(680, 520)
    apply_theme(root)
    app = DesktopApp(root)
    root.update_idletasks()
    apply_window_caption(root)
    root.deiconify()
    return root, app


def main() -> None:
    root, _app = make_window()
    root.mainloop()


if __name__ == "__main__":
    main()
