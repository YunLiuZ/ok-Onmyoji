"""任务循环的顺序、轮数和运行控制。"""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel, ComboBox, FluentIcon, ListWidget, PrimaryPushButton,
    PushButton, SpinBox, TitleLabel,
)

from ok.core.icons import Icon
from ok.gui.widget.CustomTab import CustomTab
from ok.ui.qt.tasks.tasks_page import start_pending, start_task, stop_task
from src.globals import ALL_TASK_NAMES
from src.tasks.TaskLoop import TaskLoop


class TaskLoopTab(CustomTab):
    icon = Icon.SYNC

    @property
    def name(self):
        return "任务循环"

    def __init__(self):
        super().__init__()
        self.task = None
        self.add_widget(TitleLabel(self.tr(self.name)))
        hint = BodyLabel(self.tr("按列表顺序执行，全部执行一次算一轮。每项沿用原任务设置，失败后继续下一项。"))
        hint.setWordWrap(True)
        self.add_widget(hint)

        self.editor = QWidget()
        layout = QVBoxLayout(self.editor)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        picker = QHBoxLayout()
        self.choices = ComboBox()
        self.choices.addItems([self.tr(name) for name in ALL_TASK_NAMES])
        picker.addWidget(self.choices, 1)
        add = PushButton(FluentIcon.ADD, self.tr("添加任务"))
        add.clicked.connect(self._add)
        picker.addWidget(add)
        layout.addLayout(picker)

        self.queue = ListWidget()
        self.queue.setFixedHeight(210)
        layout.addWidget(self.queue)
        actions = QHBoxLayout()
        self.up = PushButton(FluentIcon.UP, self.tr("上移"))
        self.down = PushButton(FluentIcon.DOWN, self.tr("下移"))
        self.remove = PushButton(FluentIcon.DELETE, self.tr("移除"))
        self.up.clicked.connect(lambda: self._move(-1))
        self.down.clicked.connect(lambda: self._move(1))
        self.remove.clicked.connect(self._remove)
        for button in (self.up, self.down, self.remove):
            actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)
        self.queue.currentRowChanged.connect(self._selection_changed)
        self.add_widget(self.editor)

        controls = QHBoxLayout()
        controls.addWidget(BodyLabel(self.tr("循环次数")))
        self.rounds = SpinBox()
        self.rounds.setRange(1, TaskLoop.MAX_ROUNDS)
        self.rounds.valueChanged.connect(self._save_rounds)
        controls.addWidget(self.rounds)
        controls.addStretch()
        self.toggle = PrimaryPushButton()
        self.toggle.clicked.connect(self._toggle)
        controls.addWidget(self.toggle)
        self.addLayout(controls)
        self.status = BodyLabel()
        self.status.setWordWrap(True)
        self.add_widget(self.status)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh)

    def showEvent(self, event):
        super().showEvent(event)
        self.task = self.get_task(TaskLoop)
        self.rounds.setValue(self.task.rounds)
        self._render(self.queue.currentRow())
        self.timer.start(500)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def _render(self, row):
        self.queue.clear()
        for i, name in enumerate(self.task.order, 1):
            self.queue.addItem(f"{i}.  {self.tr(name)}")
        self.queue.setCurrentRow(min(max(0, row), self.queue.count() - 1))
        self._selection_changed(self.queue.currentRow())
        self._refresh()

    def _selection_changed(self, row):
        self.up.setEnabled(row > 0)
        self.down.setEnabled(0 <= row < self.queue.count() - 1)
        self.remove.setEnabled(row >= 0)

    def _add(self):
        order = self.task.order
        order.append(ALL_TASK_NAMES[self.choices.currentIndex()])
        self.task.config["_order"] = order
        self._render(len(order) - 1)

    def _move(self, offset):
        row = self.queue.currentRow()
        order = self.task.order
        order.insert(row + offset, order.pop(row))
        self.task.config["_order"] = order
        self._render(row + offset)

    def _remove(self):
        row = self.queue.currentRow()
        order = self.task.order
        order.pop(row)
        self.task.config["_order"] = order
        self._render(row)

    def _save_rounds(self, value):
        self.task.config["_rounds"] = value

    def _toggle(self):
        if self.task.enabled or start_pending(self.task):
            stop_task(self.task)
            self.task.status = self.tr("循环已停止")
        elif not self.task.running and self.task.order:
            self.task.status = ""
            start_task(self.task, self)
        self._refresh()

    def _refresh(self):
        active = self.task.enabled or start_pending(self.task)
        busy = active or self.task.running
        self.editor.setEnabled(not busy)
        self.rounds.setEnabled(not busy)
        self.toggle.setText(self.tr("停止循环") if busy else self.tr("开始循环"))
        self.toggle.setEnabled(active or (not busy and self.queue.count() > 0))
        if active and not self.task.running:
            message = self.tr("等待执行")
        elif not self.queue.count():
            message = self.tr("请先添加任务")
        else:
            message = self.task.status
        self.status.setText(message)
