"""同一工作目录下，每个编号只允许一个脚本进程。"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import win32api
import win32con
import win32event
import winerror


INSTANCE_IDS = range(1, 11)
_ROOT = hashlib.sha256(os.path.normcase(str(Path.cwd().resolve())).encode()).hexdigest()[:24]


def _name(number, kind):
    return rf"Local\ok-Onmyoji-{_ROOT}-{number}-{kind}"


def _open(number, kind):
    try:
        if kind == "process":
            return win32event.OpenMutex(win32con.SYNCHRONIZE, False, _name(number, kind))
        return win32event.OpenEvent(win32con.EVENT_MODIFY_STATE, False, _name(number, kind))
    except win32api.error as exc:
        if exc.winerror == winerror.ERROR_FILE_NOT_FOUND:
            return None
        raise


def request(number, command):
    handle = _open(number, command)
    if handle is None:
        return False
    try:
        win32event.SetEvent(handle)
        return True
    finally:
        handle.Close()


def claim_instance(number):
    """入口保留句柄直到进程退出，异常退出后也由系统释放。"""
    guard = win32event.CreateMutex(None, False, _name(number, "process"))
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        guard.Close()
        request(number, "show")
        raise SystemExit(0)
    return guard


def instance_status(number):
    for kind, state in (("show", "运行中"), ("process", "启动中")):
        try:
            handle = _open(number, kind)
        except win32api.error as exc:
            if exc.winerror == winerror.ERROR_ACCESS_DENIED:
                return "权限不足"
            raise
        if handle is not None:
            handle.Close()
            return state
    return "未启动"


class InstanceCommands:
    """只接受显示窗口和正常退出两种请求，在该实例的 Qt 主线程处理。"""

    def __init__(self, number):
        self.events = {
            command: win32event.CreateEvent(None, False, False, _name(number, command))
            for command in ("show", "quit")
        }

    def received(self, command):
        return win32event.WaitForSingleObject(self.events[command], 0) == win32event.WAIT_OBJECT_0


def launch_instance(number):
    main_py = Path(__file__).resolve().parents[1] / "main.py"
    return subprocess.Popen(
        [sys.executable, str(main_py), "--instance", str(number)],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
