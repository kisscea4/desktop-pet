"""알림에 쓰는 작은 입력 창들."""
from PySide6.QtCore import Qt, QTime
from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QTimeEdit

NOTE_MAX = 40


def _time(hhmm):
    edit = QTimeEdit(QTime.fromString(hhmm, "HH:mm"))
    edit.setDisplayFormat("HH:mm")
    edit.setMinimumWidth(90)
    return edit


class _Form(QDialog):
    def __init__(self, title):
        super().__init__(None, Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowCloseButtonHint)
        self.setWindowTitle(title)
        self.form = QFormLayout(self)
        self.form.setContentsMargins(18, 16, 18, 14)
        self.form.setSpacing(10)

    def finish(self):
        box = QDialogButtonBox()
        self.save = box.addButton("저장", QDialogButtonBox.ButtonRole.AcceptRole)
        box.addButton("취소", QDialogButtonBox.ButtonRole.RejectRole)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        self.form.addRow(box)

    def showEvent(self, e):
        super().showEvent(e)
        self.raise_()
        self.activateWindow()


class DayDialog(_Form):
    """점심·퇴근 시간 입력과 켜고 끄기"""

    def __init__(self, data):
        super().__init__("점심·퇴근 알림")
        self.rows = {}
        for key, label in (("lunch", "점심"), ("leave", "퇴근")):
            on, edit, row = QCheckBox("켜기"), _time(data[key + "_at"]), QHBoxLayout()
            on.setChecked(data[key])
            edit.timeChanged.connect(lambda _, box=on: box.setChecked(True))     # 시간을 바꾸면 켜려는 것
            row.addWidget(edit)
            row.addWidget(on)
            self.form.addRow(label, row)
            self.rows[key] = on, edit
        self.form.addRow(QLabel("평일에만 알려요. 퇴근은 10분 전에도 알려요."))
        self.finish()

    def values(self):
        out = {}
        for key, (on, edit) in self.rows.items():
            out[key], out[key + "_at"] = on.isChecked(), edit.time().toString("HH:mm")
        return out


class NoteDialog(_Form):
    """시간과 한 줄 메모"""

    def __init__(self, hhmm):
        super().__init__("메모 알림")
        self.edit, self.text = _time(hhmm), QLineEdit()
        self.text.setMaxLength(NOTE_MAX)
        self.text.setMinimumWidth(240)
        self.text.setPlaceholderText("예: 회의 자료 보내기")
        self.form.addRow("시간", self.edit)
        self.form.addRow("메모", self.text)
        self.form.addRow(QLabel("이미 지난 시간이면 내일 알려요."))
        self.finish()
        self.save.setEnabled(False)
        self.text.textChanged.connect(lambda s: self.save.setEnabled(bool(s.strip())))
        self.text.setFocus()

    def values(self):
        return self.edit.time().toString("HH:mm"), self.text.text().strip()
