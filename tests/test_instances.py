import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from contextlib import chdir
from unittest.mock import MagicMock, call, patch

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from ok import og

from src import instances
from src.ui.MyTab import MyTab


class TestInstanceGuard(unittest.TestCase):
    def test_instance_guard_and_commands_across_processes(self):
        namespace = uuid.uuid4().hex
        with patch.object(instances, "_ROOT", namespace):
            guard = instances.claim_instance(2)
            self.assertEqual(instances.instance_status(2), "启动中")
            commands = instances.InstanceCommands(2)
            self.assertEqual(instances.instance_status(2), "运行中")
            self.assertEqual(instances.instance_status(3), "未启动")
            script = (
                f"from src import instances as i; i._ROOT = '{namespace}'; "
                "assert i.request(2, 'quit'); i.claim_instance(2); raise RuntimeError('duplicate')"
            )
            subprocess.run([sys.executable, "-c", script], check=True, timeout=10,
                           creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertTrue(commands.received("show"))
            self.assertFalse(commands.received("show"))
            self.assertTrue(commands.received("quit"))
            del commands
            guard.Close()
            self.assertEqual(instances.instance_status(2), "未启动")


class TestMultiWindow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(chdir(temp.name))
        self.enterContext(patch.dict(os.environ, QT_QPA_PLATFORM="offscreen"))
        self.qt = QApplication.instance() or QApplication([])
        self.enterContext(patch.object(instances, "_ROOT", uuid.uuid4().hex))
        self.enterContext(patch.object(og, "config", {"instance_id": 1}))
        app = MagicMock()
        app.tr.side_effect = lambda text: text
        self.enterContext(patch.object(og, "app", app))
        self.launch = self.enterContext(patch("src.ui.MyTab.launch_instance"))
        self.launch.return_value.poll.return_value = None
        self.tab = MyTab()
        self.addCleanup(self.tab.close)

    def test_batch_skips_running_and_rechecks_queue(self):
        running = instances.InstanceCommands(2)
        for n in (2, 3, 4, 5):
            self.tab.rows[n][0].click()
        self.tab.launch.click()
        self.launch.assert_called_once_with(3)
        self.assertEqual(self.tab.queue, [4, 5])
        self.assertTrue(self.tab.batch.isActive())
        other = instances.InstanceCommands(4)
        self.tab._launch_next()
        self.assertEqual(self.launch.call_args_list, [call(3), call(5)])
        self.assertFalse(self.tab.batch.isActive())
        self.tab.rows[2][3].click()
        self.assertTrue(running.received("show"))
        self.assertFalse(other.received("show"))

    def test_cancel_pending_and_recover_after_failure(self):
        self.tab.select_all.click()
        self.assertNotIn(1, self.tab._selected())
        self.launch.side_effect = OSError("failed")
        with self.assertLogs("ok", level="ERROR"):
            self.tab.launch.click()
        self.assertEqual(self.tab.rows[2][2].text(), "启动失败")
        self.tab.cancel.click()
        self.assertFalse(self.tab.queue)
        self.assertFalse(self.tab.batch.isActive())
        self.launch.side_effect = None
        self.tab.rows[2][3].click()
        self.assertEqual(self.tab.rows[2][2].text(), "启动中")
        self.launch.return_value.poll.return_value = 1
        self.tab._refresh()
        self.assertEqual(self.tab.rows[2][2].text(), "启动失败")

    def test_notes_and_selection_persist(self):
        self.tab.rows[3][0].click()
        QTest.keyClicks(self.tab.rows[3][1], "Test account")
        self.tab.settings.sync()
        restored = MyTab()
        self.addCleanup(restored.close)
        self.assertEqual(restored._selected(), [3])
        self.assertEqual(restored.rows[3][1].text(), "Test account")

    def test_close_selected_excludes_current_and_unselected(self):
        selected = instances.InstanceCommands(2)
        unselected = instances.InstanceCommands(3)
        self.tab.rows[2][0].click()
        with patch("src.ui.MyTab.MessageBox") as dialog:
            dialog.return_value.exec.return_value = True
            self.tab.close_selected.click()
        self.assertTrue(selected.received("quit"))
        self.assertFalse(unselected.received("quit"))
        self.assertFalse(self.tab.commands.received("quit"))
