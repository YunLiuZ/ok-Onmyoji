"""管理独立运行的脚本窗口。"""
from functools import partial
from pathlib import Path

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel, CheckBox, FluentIcon, LineEdit, MessageBox, PrimaryPushButton,
    PushButton, TitleLabel,
)

from ok import og
from ok.gui.widget.CustomTab import CustomTab
from src.instances import INSTANCE_IDS, InstanceCommands, instance_status, launch_instance, request


class MyTab(CustomTab):
    icon = FluentIcon.PEOPLE

    @property
    def name(self):
        return "多开管理"

    def __init__(self):
        super().__init__()
        self.current = og.config["instance_id"]
        self.commands = InstanceCommands(self.current)
        self.settings = QSettings(str(Path.cwd() / "configs" / "instances.ini"), QSettings.IniFormat)
        self.queue = []
        self.starting = {}
        self.failed = set()
        self.rows = {}

        header = QHBoxLayout()
        header.addWidget(TitleLabel(self.tr(self.name)))
        header.addStretch()
        self.count = BodyLabel()
        header.addWidget(self.count)
        self.addLayout(header)
        hint = BodyLabel(self.tr("勾选要打开的脚本窗口。已运行的编号会自动跳过，备注和勾选会自动保存。"))
        hint.setWordWrap(True)
        self.add_widget(hint)

        actions = QHBoxLayout()
        self.select_all = CheckBox(self.tr("全选"))
        self.select_all.clicked.connect(self._select_all)
        actions.addWidget(self.select_all)
        actions.addStretch()
        self.launch = PrimaryPushButton(FluentIcon.PLAY, self.tr("一键启动"))
        self.launch.clicked.connect(self._launch_selected)
        actions.addWidget(self.launch)
        self.cancel = PushButton(self.tr("取消待启动"))
        self.cancel.clicked.connect(self._cancel_pending)
        actions.addWidget(self.cancel)
        self.close_selected = PushButton(FluentIcon.CLOSE, self.tr("关闭选中"))
        self.close_selected.clicked.connect(self._close_selected)
        actions.addWidget(self.close_selected)
        self.addLayout(actions)

        table = QWidget()
        grid = QGridLayout(table)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(1, 1)
        for col, title in enumerate(("编号", "账号备注", "窗口状态", "操作")):
            grid.addWidget(BodyLabel(self.tr(title)), 0, col)
        for n in INSTANCE_IDS:
            check = CheckBox(f"#{n}")
            check.setEnabled(n != self.current)
            check.setChecked(n != self.current and self.settings.value(self._key(n), False, type=bool))
            check.toggled.connect(partial(self._remember, n))
            note = LineEdit()
            note.setPlaceholderText(self.tr("添加备注"))
            note.setMaxLength(60)
            note.setText(self.settings.value(f"notes/{n}", "", type=str))
            note.textEdited.connect(partial(self._save_note, n))
            status = BodyLabel()
            action = PushButton()
            action.clicked.connect(partial(self._action, n))
            self.rows[n] = (check, note, status, action)
            for col, widget in enumerate(self.rows[n]):
                grid.addWidget(widget, n, col)
        self.add_widget(table)
        self.feedback = BodyLabel()
        self.feedback.setWordWrap(True)
        self.add_widget(self.feedback)

        self.batch = QTimer(self)
        self.batch.setInterval(1500)
        self.batch.timeout.connect(self._launch_next)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._poll)
        self.timer.start(500)
        self._refresh()

    def _key(self, n):
        return f"selected/{self.current}/{n}"

    def _remember(self, n, checked):
        self.settings.setValue(self._key(n), checked)
        self._refresh()

    def _save_note(self, n, text):
        self.settings.setValue(f"notes/{n}", text.strip())

    def _select_all(self, checked):
        for n, (box, *_) in self.rows.items():
            if n != self.current:
                box.setChecked(checked)

    def _selected(self):
        return [n for n, row in self.rows.items() if n != self.current and row[0].isChecked()]

    def _state(self, n):
        if n == self.current:
            return "当前窗口"
        state = instance_status(n)
        if state == "运行中":
            self.failed.discard(n)
            if self.starting.pop(n, None) is not None:
                self.logger.info(f"[多开] #{n} 窗口已就绪")
            return state
        if n in self.starting:
            code = self.starting[n].poll()
            if code is None:
                return "启动中"
            self.starting.pop(n)
            if state == "未启动":
                self.failed.add(n)
                self.logger.warning(f"[多开] #{n} 启动失败，退出码 {code}")
        if state == "未启动":
            if n in self.queue:
                return "等待启动"
            if n in self.failed:
                return "启动失败"
        return state

    def _refresh(self):
        selected = self._selected()
        self.select_all.setChecked(len(selected) == len(self.rows) - 1)
        running = 0
        can_launch = can_close = False
        for n, (_, _, label, action) in self.rows.items():
            state = self._state(n)
            ready = state == "运行中"
            available = state in ("未启动", "启动失败")
            running += int(ready or n == self.current)
            can_launch |= n in selected and available
            can_close |= n in selected and ready
            label.setText(self.tr(state))
            action.setText(self.tr("查看") if ready or n == self.current else self.tr("启动"))
            action.setEnabled(available or ready)
        self.count.setText(self.tr("运行中 {count} / {total}").format(count=running, total=len(self.rows)))
        self.launch.setVisible(not self.queue)
        self.launch.setEnabled(can_launch)
        self.cancel.setVisible(bool(self.queue))
        self.close_selected.setEnabled(can_close)

    def _action(self, n):
        state = self._state(n)
        if state == "运行中":
            request(n, "show")
        elif state in ("未启动", "启动失败"):
            self.feedback.clear()
            self._start(n)
        self._refresh()

    def _launch_selected(self):
        if self.queue:
            return
        self.queue = [n for n in self._selected() if self._state(n) in ("未启动", "启动失败")]
        self.feedback.clear()
        self._launch_next()

    def _launch_next(self):
        while self.queue:
            n = self.queue.pop(0)
            if self._state(n) in ("未启动", "启动失败"):
                self._start(n)
                break
        if self.queue:
            self.batch.start()
        else:
            self.batch.stop()
        self._refresh()

    def _cancel_pending(self):
        self.batch.stop()
        self.logger.info(f"[多开] 已取消待启动的窗口 {self.queue}")
        self.queue.clear()
        self._refresh()

    def _start(self, n):
        try:
            self.failed.discard(n)
            self.starting[n] = launch_instance(n)
            self.logger.info(f"[多开] 正在启动 #{n}，PID {self.starting[n].pid}")
        except OSError as exc:
            self.failed.add(n)
            self.feedback.setText(f"#{n} {self.tr('启动失败')} · {exc}")
            self.logger.error(f"[多开] #{n} 启动失败", exc)

    def _close_selected(self):
        numbers = [n for n in self._selected() if self._state(n) == "运行中"]
        if not numbers:
            return
        message = self.tr("确认关闭脚本窗口 {numbers}？这些窗口中的任务将停止，游戏保持运行。")
        dialog = MessageBox(self.tr("关闭选中"), message.format(numbers=", ".join(f"#{n}" for n in numbers)), self.window())
        if dialog.exec():
            for n in numbers:
                if request(n, "quit"):
                    self.logger.info(f"[多开] 已请求关闭 #{n}")

    def _poll(self):
        if self.commands.received("quit"):
            self.logger.info("[多开] 收到退出请求")
            og.app.quit()
            return
        if self.commands.received("show"):
            og.main_window.bring_to_front()
        if self.isVisible() or self.starting:
            self._refresh()

    def showEvent(self, event):
        super().showEvent(event)
        self.settings.sync()
        for n, (_, note, *_) in self.rows.items():
            note.setText(self.settings.value(f"notes/{n}", "", type=str))
        self._refresh()
