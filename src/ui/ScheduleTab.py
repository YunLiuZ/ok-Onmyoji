"""选择任务与执行时间，添加即生效。"""
from datetime import datetime, timedelta

from PySide6.QtCore import QDate, QTime, QTimer
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel, CheckBox, ComboBox, DateEdit, FluentIcon, PrimaryPushButton,
    PushButton, SubtitleLabel, TimeEdit, TitleLabel,
)

from ok import og
from ok.gui.widget.CustomTab import CustomTab
from ok.ui.qt.tasks.tasks_page import start_pending, start_task, stop_task
from src.globals import ALL_TASK_NAMES
from src.tasks.AutoScheduleRunner import Schedule, ScheduleBook, TimedTask


class ScheduleTab(CustomTab):
    icon = "calendar"

    @property
    def name(self):
        return "定时任务"

    def __init__(self):
        super().__init__()
        now = datetime.now()
        self.book = ScheduleBook(now)
        self.active = None
        self._waiting = None
        self.add_widget(TitleLabel(self.tr(self.name)))
        hint = BodyLabel(self.tr("添加后自动生效。请保持程序运行，可以切换页面。其他任务运行时，定时任务会排队等待。"))
        hint.setWordWrap(True)
        self.add_widget(hint)

        form = QVBoxLayout()
        form.setSpacing(12)
        self.choices = ComboBox()
        self.choices.addItems([self.tr(name) for name in ALL_TASK_NAMES])
        form.addWidget(self.choices)

        row = QHBoxLayout()
        default = now + timedelta(minutes=5)
        self.date = DateEdit()
        self.date.setDisplayFormat("yyyy-MM-dd")
        self.date.setMinimumDate(QDate.currentDate())
        self.date.setDate(default.date())
        self.time = TimeEdit()
        self.time.setDisplayFormat("HH:mm")
        self.time.setTime(QTime(default.hour, default.minute))
        self.daily = CheckBox(self.tr("每天重复"))
        self.daily.toggled.connect(self.date.setHidden)
        row.addWidget(self.date)
        row.addWidget(self.time)
        row.addWidget(self.daily)
        row.addStretch()
        form.addLayout(row)
        actions = QHBoxLayout()
        self.add = PrimaryPushButton(FluentIcon.ADD, self.tr("添加定时任务"))
        self.add.clicked.connect(self._add)
        actions.addWidget(self.add)
        self.feedback = BodyLabel()
        self.feedback.setWordWrap(True)
        actions.addWidget(self.feedback, 1)
        form.addLayout(actions)
        self.addLayout(form)

        status = QHBoxLayout()
        self.status = BodyLabel()
        self.status.setWordWrap(True)
        self.status.hide()
        status.addWidget(self.status, 1)
        self.stop = PushButton(self.tr("停止任务"))
        self.stop.clicked.connect(self._stop)
        self.stop.hide()
        status.addWidget(self.stop)
        self.addLayout(status)

        self.heading = SubtitleLabel()
        self.add_widget(self.heading)
        self.rows = QVBoxLayout()
        self.rows.setSpacing(8)
        self.addLayout(self.rows)
        self._render()

        # 页面在主窗口初始化时创建，切换页面后仍继续计时。
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)
        entries = self.book.entries
        self.logger.info(f"[定时任务] 定时器已启动，待执行 {len(entries)} 项"
                         + (f"，最近一项为 {self._describe(entries[0])}" if entries else ""))

    def _describe(self, entry):
        mode = "每天" if entry.daily else "仅一次"
        return f"{self.tr(entry.name)}（{mode}，{entry.when:%Y-%m-%d %H:%M}）"

    def _add(self):
        now = datetime.now()
        when = datetime.combine(self.date.date().toPython(), self.time.time().toPython())
        name = ALL_TASK_NAMES[self.choices.currentIndex()]
        entry = Schedule(name, when, self.daily.isChecked())
        if entry.daily:
            entry = entry.next_daily(now)
        elif when <= now:
            self.feedback.setText(self.tr("请选择未来的时间"))
            return
        if not self.book.add(entry):
            self.feedback.setText(self.tr("该任务在这个时间已有预约"))
            return
        self.logger.info(f"[定时任务] 预约已生效，{self._describe(entry)}")
        self.feedback.clear()
        self._render()

    def _remove(self, entry):
        self.book.remove(entry)
        self.logger.info(f"[定时任务] 已移除 {self._describe(entry)}")
        self.feedback.clear()
        self._render()

    def _render(self):
        count = len(self.book.entries)
        self.heading.setText(self.tr("定时已开启 · 待执行 {count} 项").format(count=count)
                             if count else self.tr("待执行"))
        while self.rows.count():
            old = self.rows.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        if not self.book.entries:
            self.rows.addWidget(BodyLabel(self.tr("暂无定时任务")))
        for entry in self.book.entries:
            widget = QWidget()
            row = QHBoxLayout(widget)
            row.setContentsMargins(0, 4, 0, 4)
            title = BodyLabel(self.tr(entry.name))
            title.setWordWrap(True)
            row.addWidget(title, 1)
            row.addWidget(BodyLabel(self.tr("每天") if entry.daily else self.tr("仅一次")))
            row.addSpacing(12)
            row.addWidget(BodyLabel(entry.when.strftime("%Y-%m-%d  %H:%M")))
            row.addSpacing(12)
            remove = PushButton(self.tr("移除"))
            remove.clicked.connect(lambda checked=False, item=entry: self._remove(item))
            row.addWidget(remove)
            self.rows.addWidget(widget)

    def _stop(self):
        if self.active and (self.active.enabled or start_pending(self.active)):
            stop_task(self.active)
            self.active.result = "已停止"
            self.stop.setEnabled(False)

    def _tick(self):
        now = datetime.now()
        if self.active:
            task = self.active
            if task.running or task.enabled or start_pending(task):
                state = "执行中" if task.running else "等待执行"
                self.status.setText(f"{self.tr(task.target)} · {self.tr(state)}")
            else:
                result = task.result or "未能启动"
                self.status.setText(f"{self.tr(task.target)} · {self.tr(result)}")
                log = self.logger.warning if result in ("未能启动", "执行失败") else self.logger.info
                log(f"[定时任务] {self.tr(task.target)} {result}")
                self.active = None
                self.stop.hide()

        if not self.book.entries or self.book.entries[0].when > now or not self.executor:
            self._waiting = None
            return
        task = self.get_task(TimedTask)
        if (self.active or self.executor.current_task or og.app.start_controller.starting
                or self.executor.exclusive_owner or not task or task.running or task.enabled or start_pending(task)):
            entry = self.book.entries[0]
            if self._waiting != entry:
                self.logger.info(f"[定时任务] {self._describe(entry)} 已到时间，正在排队等待")
                self._waiting = entry
            return
        self._waiting = None
        entry = self.book.take_due(now)
        self.logger.info(f"[定时任务] {self._describe(entry)} 已到时间，正在启动")
        task.target = entry.name
        task.result = ""
        self.active = task
        self.status.setText(f"{self.tr(entry.name)} · {self.tr('等待执行')}")
        self.status.show()
        self.stop.setEnabled(True)
        self.stop.show()
        self._render()
        start_task(task, self)
