import os
from pathlib import Path

from PySide6.QtCore import QObject

from ok import Logger, get_path_relative_to_exe
from ok.util.config import Config

logger = Logger.get_logger(__name__)

# ── 全局任务注册（新增任务只改这里）──
from src.tasks.DailyTask import DailyTask
from src.tasks.ExplorationTask import ExplorationTask
from src.tasks.DelegationTask import DelegationTask
from src.tasks.SoulZonesTask import SoulZonesTask
from src.tasks.AreaBossTask import AreaBossTask
from src.tasks.RealmRaidTask import RealmRaidTask
from src.tasks.GameEventsBattleTask import GameEventsBattleTask
from src.tasks.UtilizeTask import UtilizeTask
from src.tasks.OrchidsTask import OrchidsTask
from src.tasks.DemonEncounter import DemonEncounter
from src.tasks.ExperienceYoukaiTask import ExperienceYoukaiTask
from src.tasks.GoldYoukaiTask import GoldYoukaiTask
from src.tasks.SecretTask import SecretTask
from src.tasks.UberBossTask import UberBossTask
from src.tasks.HuntTask import HuntTask
from src.tasks.GoryouRealmTask import GoryouRealmTask

TASK_MAP = {
    "日常-签到": DailyTask,
    "日常-同心之兰": OrchidsTask,
    "日常-式神委派": DelegationTask,
    "日常-寄养": UtilizeTask,
    "日常-逢魔之时":DemonEncounter,
    "日常-战斗-地域鬼王": AreaBossTask,
    "日常-战斗-个人突破": RealmRaidTask,
    "日常-战斗-经验妖怪": ExperienceYoukaiTask,
    "日常-战斗-金币妖怪": GoldYoukaiTask,
    "日常-寮内-狩猎战": HuntTask,
    "战斗-魂土": SoulZonesTask,
    "战斗-困难二十八": ExplorationTask,
    "战斗-御灵": GoryouRealmTask,
    "周常-秘闻竞速":SecretTask,
    "活动-战斗-当期爬塔": GameEventsBattleTask,
    "活动-战斗-超鬼王": UberBossTask,
}

ALL_TASK_NAMES = list(TASK_MAP.keys())


class Globals(QObject):

    def __init__(self, exit_event):
        super().__init__()
        self.logged_in = False      # 登录状态
        self.onetime_failed = False # onetime 任务失败 → AutoRecover 恢复 + 重试
        self.schedule_failed = False# 调度器触发的任务失败 → AutoRecover 只恢复，调度器自己重试
        self.failed_task = ""       # 是哪个任务挂了
        self.fail_count = {}        # {task_name: int} 连续失败计数
        self.pending_tasks = []     # [(order, name), ...] 待续跑的任务列表
        self.home_ui = 2            # 庭院皮肤：1=旧皮肤，2=新皮肤（默认）

        from src.state import StateManager
        self.state = StateManager(
            get_path_relative_to_exe(os.path.join(Config.config_folder, "daily_state.json"))
        )

    def on_show_main_window(self, window):
        # main.py 和 main_debug.py 按实例写日志，日志页也要读取同一个文件。
        instance = window.config.get("instance_id", 1)
        window.log_page.log_file = Path.cwd() / "logs" / str(instance) / "ok-script.log"

