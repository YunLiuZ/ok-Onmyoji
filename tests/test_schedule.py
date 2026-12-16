import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

from PySide6.QtWidgets import QApplication
from ok import og
from ok.util.config import Config

from src.globals import ALL_TASK_NAMES, Globals
from src.tasks.AutoScheduleRunner import Schedule, ScheduleBook, TimedTask
from src.tasks.ExplorationTask import ExplorationTask
from src.ui.ScheduleTab import ScheduleTab


EXPLORE = "战斗-困难二十八"
RAID = "日常-战斗-个人突破"
WHEN = datetime(2026, 12, 31, 23, 50)


class TestSchedule(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(Config, "config_folder", temp.name))
        self.book = ScheduleBook(WHEN)

    def test_once_and_same_time_order(self):
        first = Schedule(EXPLORE, WHEN)
        second = Schedule(RAID, WHEN)
        self.assertTrue(self.book.add(first))
        self.assertFalse(self.book.add(first))
        self.assertTrue(self.book.add(second))
        self.assertIsNone(self.book.take_due(WHEN - timedelta(seconds=1)))
        self.assertEqual(self.book.take_due(WHEN), first)
        self.assertEqual(self.book.take_due(WHEN), second)
        self.assertIsNone(ScheduleBook(WHEN).take_due(WHEN))

    def test_daily_keeps_clock_time_after_delay(self):
        daily = Schedule(EXPLORE, WHEN, True)
        self.book.add(daily)
        later = WHEN + timedelta(minutes=30)
        self.assertEqual(self.book.take_due(later), daily)
        self.assertIsNone(self.book.take_due(later))
        self.assertEqual(ScheduleBook(later).entries, [Schedule(EXPLORE, WHEN + timedelta(days=1), True)])

    def test_reopen_skips_missed_times_and_keeps_current_minute(self):
        self.book.add(Schedule(EXPLORE, WHEN))
        self.book.add(Schedule(RAID, WHEN, True))
        tomorrow = WHEN + timedelta(days=1)
        book = ScheduleBook(tomorrow + timedelta(seconds=15))
        self.assertEqual(book.entries, [Schedule(RAID, tomorrow, True)])
        book.remove(book.entries[0])
        self.assertFalse(ScheduleBook(tomorrow).entries)

    def test_adding_daily_after_today_scheduled_time(self):
        self.assertEqual(Schedule(RAID, WHEN).next_daily(WHEN + timedelta(minutes=1)).when,
                         WHEN + timedelta(days=1))

    def make_tab(self):
        self.enterContext(patch.dict(os.environ, QT_QPA_PLATFORM="offscreen"))
        self.qt = QApplication.instance() or QApplication([])
        app = MagicMock()
        app.tr.side_effect = lambda text: text
        self.enterContext(patch.object(og, "app", app))
        self.enterContext(patch.object(og, "my_app", MagicMock()))
        self.controller = app.start_controller
        self.controller.starting = False
        self.controller.is_task_pending.return_value = False
        self.controller.start.side_effect = lambda task: setattr(task, "_enabled", True)
        tab = ScheduleTab()
        self.addCleanup(tab.close)
        tab.executor = MagicMock(current_task=None, exclusive_owner=None)
        self.task = TimedTask(tab.executor, app)
        self.task.after_init()
        tab.executor.get_task_by_class.return_value = self.task
        return tab

    def test_hidden_page_dispatches_only_when_free(self):
        tab = self.make_tab()
        tab.choices.setCurrentIndex(ALL_TASK_NAMES.index(EXPLORE))
        tab.add.click()
        tab.choices.setCurrentIndex(ALL_TASK_NAMES.index(RAID))
        tab.add.click()
        self.assertTrue(tab.timer.isActive())
        self.assertTrue(tab.isHidden())
        due = tab.book.entries[0].when
        with patch("src.ui.ScheduleTab.datetime") as clock:
            clock.now.return_value = due - timedelta(seconds=1)
            tab._tick()
            self.controller.start.assert_not_called()
            clock.now.return_value = due
            tab.executor.current_task = object()
            tab._tick()
            self.controller.start.assert_not_called()
            tab.executor.current_task = None
            tab._tick()
            tab._tick()
            self.controller.start.assert_called_once_with(self.task)
            self.assertEqual(self.task.target, EXPLORE)
            with patch.object(ExplorationTask, "run_safe", return_value=True) as run:
                self.task.run()
                run.assert_called_once()
            self.task.disable()
            tab._tick()
            self.assertEqual(self.controller.start.call_count, 2)
            self.assertEqual(self.task.target, RAID)
            tab.stop.click()
            tab._tick()
            self.assertFalse(self.task.enabled)
            self.assertIn("已停止", tab.status.text())
            self.assertFalse(tab.book.entries)

    def test_cancel_while_starting(self):
        tab = self.make_tab()
        tab.book.add(Schedule(RAID, datetime.now() - timedelta(minutes=1)))
        self.controller.start.side_effect = None
        tab._tick()
        self.controller.is_task_pending.return_value = True
        tab._tick()
        self.controller.start.assert_called_once()
        tab.stop.click()
        self.controller.cancel_task.assert_called_once_with(self.task)

    def test_log_page_uses_instance_file(self):
        window = MagicMock(config={"instance_id": 2})
        Globals.on_show_main_window(None, window)
        self.assertEqual(window.log_page.log_file, Path.cwd() / "logs" / "2" / "ok-script.log")

    def test_logs_reservation_wait_and_execution_once(self):
        with self.assertLogs("ok", level="INFO") as captured:
            tab = self.make_tab()
            tab.choices.setCurrentIndex(ALL_TASK_NAMES.index(EXPLORE))
            tab.add.click()
            self.assertIn("定时已开启", tab.heading.text())
            due = tab.book.entries[0].when
            with patch("src.ui.ScheduleTab.datetime") as clock:
                clock.now.return_value = due
                tab.executor.current_task = object()
                for _ in range(5):
                    tab._tick()
                tab.executor.current_task = None
                tab._tick()
                with patch.object(ExplorationTask, "run_safe", return_value=True):
                    self.task.run()
                self.task.disable()
                tab._tick()
                tab._tick()
        messages = "\n".join(line for line in captured.output if "[定时任务]" in line)
        for event in ("定时器已启动", "预约已生效", "正在排队等待", "正在启动", "开始执行", "执行成功"):
            self.assertEqual(messages.count(event), 1, messages)
        self.assertIn(EXPLORE, messages)
        self.assertIn(due.strftime("%Y-%m-%d %H:%M"), messages)
