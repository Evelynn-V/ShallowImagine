"""The offline ShallowImagine desktop application."""

from __future__ import annotations

import html
import sys

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QPlainTextEdit,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from harness.models import Result
from harness.persona import PERSONAS
from harness.pipeline import ShallowImagion


EXAMPLES = {
    "下班前开会": "老板总在下班前开会，怎么办？",
    "过年被催婚": "过年被亲戚催婚，怎么回答？",
}
MODES = {"对照": "同题换行业", "短句": "短回复", "带解析": "回复与误读"}
ACCENT = "#2A4DDD"

STYLE = """
QWidget { color: #15203A; }
QWidget#window { background: #F7F8FC; }
QFrame#header { background: #FCFCFF; border-bottom: 1px solid #DFE3F1; }
QFrame#composer { background: #E9EDFF; border: 1px solid #E4E9FC; border-radius: 23px; }
QFrame#card { background: #FFFFFF; border: 1px solid #DBE2F2; border-radius: 17px; }
QFrame#line { background: #E5EAF4; border: none; max-height: 1px; }
QFrame#segments { background: #FFFFFF; border: 1px solid #DEE5F3; border-radius: 13px; }
QFrame#trace { background: #F1F4FF; border: none; border-radius: 10px; }
QLabel#brand { font-size: 24px; font-weight: 700; }
QLabel#wordmark { color: #687492; font-size: 15px; }
QLabel#muted { color: #596787; font-size: 13px; }
QLabel#headline { color: #131E3D; font-size: 35px; font-weight: 700; }
QLabel#section { color: #131E3D; font-size: 28px; font-weight: 700; }
QLabel#domain { color: #172349; font-size: 21px; font-weight: 700; }
QLabel#body { color: #26324C; font-size: 17px; }
QLabel#traceText { color: #334577; font-size: 14px; }
QPlainTextEdit { background: #FAFBFF; color: #172349; border: 1px solid #CCD7F1;
  border-radius: 12px; padding: 13px 12px; font-size: 17px; selection-background-color: #D7E0FF;
  selection-color: #15203A; }
QPlainTextEdit:focus { border-color: #5774E8; }
QPushButton { background: transparent; border: 1px solid transparent; font-size: 14px;
  border-radius: 8px; padding: 5px 8px; }
QPushButton:focus { border-color: #6681DE; }
QPushButton#example { background: #F7F8FF; border-color: #D4DDF7; color: #3C4B75; }
QPushButton#example:hover, QPushButton#copy:hover, QPushButton#explain:hover { background: #E4EBFF; }
QPushButton#primary { background: #2A4DDD; color: white; border-radius: 12px;
  font-size: 18px; font-weight: 650; padding: 12px 13px; }
QPushButton#primary:hover { background: #2445CF; }
QPushButton#primary:pressed { background: #1C38B5; }
QPushButton#primary:focus { border: 2px solid #142A91; padding: 11px 12px; }
QPushButton#segment { color: #48577B; border-radius: 9px; padding: 7px 13px; }
QPushButton#segment:hover { background: #EFF3FF; }
QPushButton#segment:checked { background: #E5EBFF; color: #2344C2; font-weight: 700; }
QPushButton#copy, QPushButton#explain { color: #304FBE; }
QComboBox { background: #FAFBFF; border: 1px solid #CCD7F1; border-radius: 10px;
  padding: 6px 10px; min-height: 24px; font-size: 15px; }
QComboBox:focus { border-color: #6681DE; }
QComboBox::drop-down { border: none; width: 29px; }
QComboBox QAbstractItemView { background: white; color: #172349;
  selection-background-color: #E3EBFF; selection-color: #172349; outline: none; }
QScrollArea { border: none; background: transparent; }
QWidget#feed { background: #F7F8FC; }
QScrollBar:vertical { background: transparent; border: none; width: 8px; margin: 4px 0; }
QScrollBar::handle:vertical { background: #BCC8E5; border-radius: 4px; min-height: 25px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""


def label(text: str, style: str) -> QLabel:
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(style)
    return widget


def button(text: str, style: str) -> QPushButton:
    widget = QPushButton(text)
    widget.setObjectName(style)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    return widget


def line() -> QFrame:
    widget = QFrame()
    widget.setObjectName("line")
    widget.setFixedHeight(1)
    return widget


def brand_mark() -> QPixmap:
    image = QPixmap(96, 96)
    image.setDevicePixelRatio(2)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(ACCENT))
    painter.drawRoundedRect(1, 1, 46, 46, 13, 13)
    pen = QPen(QColor("white"), 2.4)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    for start, end in (
        ((13, 35), (35, 13)), ((13, 35), (13, 26)), ((13, 35), (21, 35)),
        ((35, 13), (27, 13)), ((35, 13), (35, 22)),
    ):
        painter.drawLine(QPointF(*start), QPointF(*end))
    painter.end()
    return image


class RoleSelector(QComboBox):
    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor("#526284"), 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        x, y = self.width() - 16, self.height() / 2
        painter.drawLine(QPointF(x - 4, y - 2), QPointF(x, y + 2))
        painter.drawLine(QPointF(x, y + 2), QPointF(x + 4, y - 2))
        painter.end()


class AnswerCard(QFrame):
    def __init__(self, reply: Result, *, show_trace: bool) -> None:
        super().__init__()
        self.setObjectName("card")
        self.reply = reply
        sheet = QVBoxLayout(self)
        sheet.setContentsMargins(21, 15, 21, 12)
        sheet.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(10)
        dot = QFrame()
        dot.setFixedSize(11, 11)
        dot.setStyleSheet(f"background: {ACCENT}; border-radius: 5px;")
        header.addWidget(dot)
        header.addWidget(label(reply.meta.get("target_domain_name") or "回复", "domain"))
        header.addStretch()
        self.copy = button("复制", "copy")
        self.copy.clicked.connect(self.copy_reply)
        header.addWidget(self.copy)
        sheet.addLayout(header)

        body = QLabel()
        body.setObjectName("body")
        body.setTextFormat(Qt.TextFormat.RichText)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        body.setWordWrap(True)
        text = html.escape(reply.text).replace("\n", "<br>")
        body.setText(f'<p style="line-height: 155%; margin: 0">{text}</p>')
        sheet.addWidget(body)

        mappings = reply.meta.get("mappings", ())
        if mappings:
            self.trace = QFrame()
            self.trace.setObjectName("trace")
            trace_layout = QVBoxLayout(self.trace)
            trace_layout.setContentsMargins(12, 8, 12, 9)
            trace_layout.setSpacing(4)
            for mapping in mappings:
                item = label(f"{mapping['from']}  →  {mapping['to']}", "traceText")
                item.setWordWrap(True)
                trace_layout.addWidget(item)
            sheet.addWidget(self.trace)
            sheet.addWidget(line())
            self.explain = button("", "explain")
            self.explain.clicked.connect(lambda: self.show_explanation(self.trace.isHidden()))
            sheet.addWidget(self.explain, alignment=Qt.AlignmentFlag.AlignRight)
            self.show_explanation(show_trace)
        elif show_trace:
            detail = label("这条回复使用了通用类比。", "muted")
            sheet.addWidget(detail)

    def show_explanation(self, visible: bool) -> None:
        self.trace.setVisible(visible)
        self.explain.setText("收起误读  ↑" if visible else "查看误读  →")

    def copy_reply(self) -> None:
        QApplication.clipboard().setText(self.reply.text)
        self.copy.setText("已复制")


class DesktopApp(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("浅度想象 · ShallowImagine")
        self.setWindowIcon(QIcon(brand_mark()))
        self.setObjectName("window")
        self.resize(1060, 655)
        self.setMinimumSize(765, 570)
        self.agent = ShallowImagion()
        self.cards: list[AnswerCard] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self.make_header())

        workspace = QHBoxLayout()
        workspace.setContentsMargins(25, 24, 25, 24)
        workspace.setSpacing(21)
        workspace.addWidget(self.make_composer(), 32)
        workspace.addWidget(self.make_results(), 68)
        root.addLayout(workspace, 1)

        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        shortcut.activated.connect(self.generate)
        self.question.setPlainText(EXAMPLES["下班前开会"])
        self.mode_buttons.button(0).setChecked(True)
        self.generate()

    def make_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header")
        bar = QHBoxLayout(header)
        bar.setContentsMargins(27, 12, 27, 12)
        bar.setSpacing(12)
        mark = QLabel()
        mark.setPixmap(brand_mark().scaled(76, 76, Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation))
        bar.addWidget(mark)
        bar.addWidget(label("浅度想象", "brand"))
        bar.addWidget(label("ShallowImagine", "wordmark"))
        bar.addStretch()
        bar.addWidget(label("离线运行 · 仅供娱乐", "muted"))
        return header

    def make_composer(self) -> QFrame:
        composer = QFrame()
        composer.setObjectName("composer")
        composer.setMinimumWidth(247)
        panel = QVBoxLayout(composer)
        panel.setContentsMargins(21, 19, 21, 19)
        panel.setSpacing(11)
        panel.addWidget(label("今天想把\n什么答歪？", "headline"))
        panel.addSpacing(7)

        self.question = QPlainTextEdit()
        self.question.setAccessibleName("你的问题")
        self.question.setPlaceholderText("输入一个日常问题")
        self.question.setTabChangesFocus(True)
        self.question.setFixedHeight(114)
        panel.addWidget(self.question)

        examples = QHBoxLayout()
        examples.setSpacing(6)
        for name, question in EXAMPLES.items():
            example = button(name, "example")
            example.clicked.connect(lambda _checked=False, value=question: self.use_example(value))
            examples.addWidget(example)
        examples.addStretch()
        panel.addLayout(examples)
        panel.addSpacing(6)

        role_label = label("角色", "muted")
        self.voice = RoleSelector()
        self.voice.setAccessibleName("角色")
        role_label.setBuddy(self.voice)
        for key, persona in PERSONAS.items():
            self.voice.addItem(persona.name, key)
        panel.addWidget(role_label)
        panel.addWidget(self.voice)
        panel.addSpacing(6)
        self.submit = button("生成回复  ↗", "primary")
        self.submit.clicked.connect(self.generate)
        panel.addWidget(self.submit)
        panel.addStretch()
        self.status = label("Ctrl + Enter 生成", "muted")
        self.status.setWordWrap(True)
        panel.addWidget(self.status)
        return composer

    def make_results(self) -> QWidget:
        workspace = QWidget()
        results = QVBoxLayout(workspace)
        results.setContentsMargins(0, 0, 0, 0)
        results.setSpacing(13)
        headline = QHBoxLayout()
        self.results_title = label("同题换行业", "section")
        headline.addWidget(self.results_title)
        headline.addStretch()
        segments = QFrame()
        segments.setObjectName("segments")
        choices = QHBoxLayout(segments)
        choices.setContentsMargins(3, 3, 3, 3)
        choices.setSpacing(1)
        self.mode_buttons = QButtonGroup(self)
        for index, name in enumerate(MODES):
            choice = button(name, "segment")
            choice.setCheckable(True)
            self.mode_buttons.addButton(choice, index)
            choices.addWidget(choice)
        self.mode_buttons.idClicked.connect(lambda _index: self.generate())
        headline.addWidget(segments)
        results.addLayout(headline)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        feed = QWidget()
        feed.setObjectName("feed")
        self.feed = QVBoxLayout(feed)
        self.feed.setContentsMargins(0, 0, 3, 0)
        self.feed.setSpacing(12)
        self.feed.addStretch()
        self.scroll.setWidget(feed)
        results.addWidget(self.scroll)
        return workspace

    def use_example(self, question: str) -> None:
        self.question.setPlainText(question)
        self.generate()

    def generate(self) -> None:
        question = self.question.toPlainText().strip()
        if not question:
            self.status.setText("先写一个问题，再生成回复。")
            self.question.setFocus()
            return
        persona = self.voice.currentData()
        mode = self.mode_buttons.checkedButton().text()
        replies = (
            self.agent.compare_short(question, persona=persona)
            if mode == "对照"
            else [self.agent.generate(question, persona=persona, short=True)]
        )
        for card in self.cards:
            self.feed.removeWidget(card)
            card.hide()
            card.deleteLater()
        self.cards = [AnswerCard(reply, show_trace=mode == "带解析") for reply in replies]
        for index, card in enumerate(self.cards):
            self.feed.insertWidget(index, card)
        self.results_title.setText(MODES[mode])
        self.status.setText(
            "已切换到纯虚构场景。" if replies[0].meta["guarded"] else "Ctrl + Enter 生成"
        )
        self.scroll.verticalScrollBar().setValue(0)


def make_application() -> QApplication:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setStyleSheet(STYLE)
    return app


def main() -> None:
    app = make_application()
    window = DesktopApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
