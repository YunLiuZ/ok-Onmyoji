import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from PySide6.QtWidgets import QApplication
from ok import TaskDisabledException, og
from ok.util.config import Config

from src.globals import ALL_TASK_NAMES
from src.tasks.BaseOmjTask import BaseOmjTask
from src.tasks.ExplorationTask import ExplorationTask
from src.tasks.RealmRaidTask import RealmRaidTask
from src.tasks.TaskLoop import TaskLoop
from src.ui.TaskLoopTab import TaskLoopTab


EXPLORE = "战斗-困难二十八"
RAID = "日常-战斗-个人突破"


class TestTaskLoop(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(Config, "config_folder", temp.name))
        self.app = MagicMock()
        self.app.tr.side_effect = lambda text: text
        self.app.start_controller.is_task_pending.return_value = False
        self.enterContext(patch.object(og, "app", self.app))
        self.enterContext(patch.object(og, "my_app", MagicMock()))
        self.executor = MagicMock()
        self.loop = TaskLoop(self.executor, self.app)
        self.loop.after_init()
        self.executor.get_task_by_class.return_value = self.loop
        self.executor.current_task = self.loop
        self.loop._enabled = True
        self.loop.config["_order"] = [EXPLORE, RAID]
        self.loop.config["_rounds"] = 3

    def test_complete_rounds_with_fresh_tasks_and_saved_settings(self):
        explore = ExplorationTask(self.executor, self.app)
        explore.after_init()
        explore.config["AttackNumber"] = "5"
        calls = []

        def run(task):
            self.assertIs(self.executor.current_task, self.loop)
            calls.append(task)
            return True

        with patch.object(BaseOmjTask, "run_safe", run):
            self.loop.run()
        self.assertEqual([type(task) for task in calls], [ExplorationTask, RealmRaidTask] * 3)
        self.assertEqual(len(set(map(id, calls))), 6)
        self.assertEqual([task.AttackNumber for task in calls[::2]], [5, 5, 5])
        self.assertEqual(self.loop.status, "已完成 3 轮，失败 0 次")

    def test_failed_task_does_not_skip_next_round(self):
        with patch.object(BaseOmjTask, "run_safe", side_effect=[True, False] * 3) as run:
            self.loop.run()
        self.assertEqual(run.call_count, 6)
        self.assertEqual(self.loop.status, "已完成 3 轮，失败 3 次")

    def test_stop_during_child_prevents_next_task(self):
        def stop():
            self.loop.disable()
            return True

        with patch.object(BaseOmjTask, "run_safe", side_effect=stop) as run:
            with self.assertRaises(TaskDisabledException):
                self.loop.run()
        run.assert_called_once()
        self.assertEqual(self.loop.status, "循环已停止")

    def test_stale_order_does_not_run(self):
        self.loop.config["_order"] = ["已移除的任务"]
        with patch.object(BaseOmjTask, "run_safe") as run:
            self.loop.run()
        run.assert_not_called()

    def test_editor_persistence_and_start_stop(self):
        self.enterContext(patch.dict(os.environ, QT_QPA_PLATFORM="offscreen"))
        app = QApplication.instance() or QApplication([])
        self.loop._enabled = False
        self.loop.config["_order"] = []
        tab = TaskLoopTab()
        self.addCleanup(tab.close)
        tab.executor = self.executor
        tab.show()
        app.processEvents()
        self.assertFalse(tab.toggle.isEnabled())
        for name in (RAID, EXPLORE, RAID):
            tab.choices.setCurrentIndex(ALL_TASK_NAMES.index(name))
            tab._add()
        tab.remove.click()
        tab.up.click()
        tab.rounds.setValue(2)
        saved = TaskLoop(self.executor, self.app)
        saved.after_init()
        self.assertEqual(saved.order, [EXPLORE, RAID])
        self.assertEqual(saved.rounds, 2)

        controller = self.app.start_controller
        controller.start.side_effect = lambda task: setattr(task, "_enabled", True)
        tab.toggle.click()
        controller.start.assert_called_once_with(self.loop)
        self.assertFalse(tab.editor.isEnabled())
        tab.toggle.click()
        self.assertFalse(self.loop.enabled)
        self.assertTrue(tab.editor.isEnabled())
