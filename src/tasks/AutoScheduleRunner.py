"""按本地时间预约任务。定时表只由 UI 线程读写，游戏操作交给执行器。"""
from dataclasses import dataclass
from datetime import datetime, timedelta

from ok import TaskDisabledException
from ok.util.config import Config

from src.globals import TASK_MAP
from src.tasks.BaseOmjTask import BaseOmjTask


@dataclass(frozen=True)
class Schedule:
    name: str
    when: datetime
    daily: bool = False

    def next_daily(self, now):
        when = datetime.combine(now.date(), self.when.time())
        if when <= now:
            when += timedelta(days=1)
        return Schedule(self.name, when, True)


class ScheduleBook:
    def __init__(self, now):
        # 保留旧间隔配置，不把过去的调度自动转成新预约。
        self.config = Config("TimedSchedules", {"entries": []})
        self.entries = []
        minute = now.replace(second=0, microsecond=0)
        for item in self.config["entries"]:
            try:
                entry = Schedule(item["name"], datetime.strptime(item["when"], "%Y-%m-%d %H:%M"),
                                 item["daily"])
            except (KeyError, TypeError, ValueError):
                continue
            if not isinstance(entry.name, str) or entry.name not in TASK_MAP or not isinstance(entry.daily, bool):
                continue
            # 关闭程序期间错过的任务不补跑。当前这一分钟仍可以执行。
            if entry.when < minute:
                if not entry.daily:
                    continue
                entry = entry.next_daily(minute - timedelta(minutes=1))
            if entry not in self.entries:
                self.entries.append(entry)
        self._save()

    def _save(self):
        self.entries.sort(key=lambda entry: entry.when)
        self.config["entries"] = [
            {"name": e.name, "when": e.when.strftime("%Y-%m-%d %H:%M"), "daily": e.daily}
            for e in self.entries
        ]

    def add(self, entry):
        if any(e.name == entry.name and e.when.time() == entry.when.time()
               and (e.daily or entry.daily or e.when == entry.when) for e in self.entries):
            return False
        self.entries.append(entry)
        self._save()
        return True

    def remove(self, entry):
        self.entries.remove(entry)
        self._save()

    def take_due(self, now):
        if not self.entries or self.entries[0].when > now:
            return None
        entry = self.entries.pop(0)
        if entry.daily:
            self.entries.append(entry.next_daily(now))
        self._save()
        return entry


class TimedTask(BaseOmjTask):
    """到点后按普通一次性任务启动，沿用子任务的登录检查和配置。"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "定时任务"
        self.visible = False
        self.target = None
        self.result = ""

    def run(self):
        if self.target not in TASK_MAP:
            return
        self._clear_flags()
        self.log_info(f"[定时任务] 开始执行 {self.tr(self.target)}")
        self.info_set(self.tr("定时任务"), self.tr(self.target))
        try:
            task = TASK_MAP[self.target](self.executor, self._app)
            task.after_init(executor=self.executor, scene=self.scene)
            ok = task.run_safe()
            if not self.enabled:
                raise TaskDisabledException()
            self.result = "执行成功" if ok else "执行失败"
        except TaskDisabledException:
            if self.enabled:
                self.disable()
            self.result = "已停止"
            raise
        except Exception:
            self.result = "执行失败"
            raise
