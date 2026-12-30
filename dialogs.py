"""알림에 쓰는 작은 입력 창들."""
from PySide6.QtCore import Qt, QTime
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QTimeEdit)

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


class RoomDialog(_Form):
    """쪽지 방에 들어가기: 닉네임과 방 코드"""

    def __init__(self, name, room, new_code, why="", pick=lambda text: ""):
        super().__init__("쪽지 방")
        self.name, self.room = QLineEdit(name), QLineEdit(room)
        self.name.setMaxLength(10)
        self.name.setPlaceholderText("동료가 알아볼 이름")
        self.room.setMaxLength(1000)               # 초대문을 통째로 붙여 넣어도 잘리지 않게
        self.room.setMinimumWidth(190)
        self.room.setPlaceholderText("받은 메시지를 붙여 넣으세요")
        self.room.textEdited.connect(lambda s: self.room.setText(pick(s) or s))
        row, make = QHBoxLayout(), QPushButton("새 방 만들기")
        make.setAutoDefault(False)
        make.setVisible(new_code is not None)
        make.clicked.connect(lambda: self.room.setText(new_code()))
        row.addWidget(self.room)
        row.addWidget(make)
        self.form.addRow("닉네임", self.name)
        self.form.addRow("초대 코드", row)
        self.form.addRow(QLabel(why or "같은 초대 코드를 넣은 사람끼리 쪽지를 주고받아요.\n코드는 같이 쓸 사람에게만 알려 주세요."))
        self.finish()
        self.save.setText("들어가기")
        for x in (self.name, self.room):
            x.textChanged.connect(self.check)
        self.check()
        (self.room if name else self.name).setFocus()

    def check(self):
        self.save.setEnabled(bool(self.name.text().strip()) and len(self.room.text().strip()) >= 6)

    def values(self):
        return self.name.text().strip(), self.room.text().strip()


class SendDialog(_Form):
    """받는 사람과 짧은 글. people: [(아이디, 보이는 이름)]"""

    def __init__(self, people, title="쪽지 보내기", limit=60):
        super().__init__(title)
        self.to, self.text = QComboBox(), QLineEdit()
        for key, label in people:
            self.to.addItem(label, key)
        self.text.setMaxLength(limit)
        self.text.setMinimumWidth(270)
        self.text.setPlaceholderText("예: 커피 마시러 갈래?")
        self.form.addRow("받는 사람", self.to)
        self.form.addRow("쪽지", self.text)
        self.finish()
        self.save.setText("보내기")
        self.save.setEnabled(False)
        self.text.textChanged.connect(lambda s: self.save.setEnabled(bool(s.strip())))
        self.text.setFocus()

    def values(self):
        return self.to.currentData(), self.text.text().strip()


def confirm(text, yes, no):
    """예/아니요를 묻는다. yes를 눌렀으면 True"""
    box = QMessageBox(QMessageBox.Icon.Question, "바탕화면 동물", text)
    box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
    ok = box.addButton(yes, QMessageBox.ButtonRole.YesRole)
    box.addButton(no, QMessageBox.ButtonRole.NoRole)
    box.setDefaultButton(ok)
    box.exec()
    return box.clickedButton() is ok


def inform(text):
    box = QMessageBox(QMessageBox.Icon.Information, "바탕화면 동물", text)
    box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
    box.exec()
