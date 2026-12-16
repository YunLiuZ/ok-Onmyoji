"""按用户指定的顺序重复执行一组任务。"""
from ok import TaskDisabledException

from src.globals import TASK_MAP
from src.tasks.BaseOmjTask import BaseOmjTask


class TaskLoop(BaseOmjTask):
    MAX_ROUNDS = 9999

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "任务循环"
        self.visible = False  # 由 TaskLoopTab 配置和启动
        self.default_config.update({"_order": [], "_rounds": 1})
        self.status = ""

    @property
    def order(self):
        return [name for name in self.config.get("_order", [])
                if isinstance(name, str) and name in TASK_MAP]

    @property
    def rounds(self):
        return min(self.MAX_ROUNDS, max(1, self.config.get("_rounds", 1)))

    def _report(self, message):
        self.status = message
        self.info_set(self.tr("任务循环"), message)

    def run(self):
        order, rounds = self.order, self.rounds
        if not order:
            self._report(self.tr("请先添加任务"))
            return

        self._clear_flags()
        failures = 0
        try:
            for current in range(1, rounds + 1):
                for index, name in enumerate(order, 1):
                    if not self.enabled:
                        raise TaskDisabledException()
                    self._report(self.tr("第 {current}/{rounds} 轮 · {index}/{total} · {name}").format(
                        current=current, rounds=rounds, index=index, total=len(order), name=self.tr(name)))
                    # 每次创建新实例，重置战斗计数。执行器始终跟踪父任务，以便暂停和停止整组任务。
                    task = TASK_MAP[name](self.executor, self._app)
                    task.after_init(executor=self.executor, scene=self.scene)
                    if not task.run_safe():
                        failures += 1
                        self.log_warning(f"第 {current} 轮 {name} 失败，继续下一任务")
                    if not self.enabled:
                        raise TaskDisabledException()
        except TaskDisabledException:
            if self.enabled:
                self.disable()
            self._report(self.tr("循环已停止"))
            raise
        except Exception:
            self._report(self.tr("循环异常中断"))
            raise
        self._report(self.tr("已完成 {rounds} 轮，失败 {failures} 次").format(
            rounds=rounds, failures=failures))
