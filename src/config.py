import os
import sys

import numpy as np
from ok import ConfigOption

version = "dev"
#不需要修改version, Github Action打包会自动修改


def _get_instance_id():
    """从命令行 --instance N 或环境变量 OK_INSTANCE 获取实例编号，默认1。"""
    for i, arg in enumerate(sys.argv):
        if arg == '--instance' and i + 1 < len(sys.argv):
            return int(sys.argv[i + 1])
    env = os.environ.get("OK_INSTANCE", "")
    return int(env) if env.isdigit() else 1


_instance_id = _get_instance_id()
_instance_suffix = f"/instance_{_instance_id}" if _instance_id > 1 else ""

key_config_option = ConfigOption('Game Hotkey Config', { #全局配置示例
    'Echo Key': 'q',
    'Liberation Key': 'r',
    'Resonance Key': 'e',
    'Tool Key': 't',
}, description='In Game Hotkey for Skills')

character_config = ConfigOption('角色信息', {
    '角色': '',
}, description='当前控制哪个角色，所有任务共用。设置一次即可。')


def make_bottom_right_black(frame): #可选. 某些游戏截图时遮挡UID使用
    """
    Changes a portion of the frame's pixels at the bottom right to black.

    Args:
        frame: The input frame (NumPy array) from OpenCV.

    Returns:
        The modified frame with the bottom-right corner blackened.  Returns the original frame
        if there's an error (e.g., invalid frame).
    """
    try:
        height, width = frame.shape[:2]  # Get height and width

        # Calculate the size of the black rectangle
        black_width = int(0.13 * width)
        black_height = int(0.025 * height)

        # Calculate the starting coordinates of the rectangle
        start_x = width - black_width
        start_y = height - black_height

        # Create a black rectangle (NumPy array of zeros)
        black_rect = np.zeros((black_height, black_width, frame.shape[2]), dtype=frame.dtype)  # Ensure same dtype

        # Replace the bottom-right portion of the frame with the black rectangle
        frame[start_y:height, start_x:width] = black_rect

        return frame
    except Exception as e:
        print(f"Error processing frame: {e}")
        return frame

config = {
    'check_mutex': False, 
    'custom_tasks':True, # enable creating and editing custom tasks
    'debug': False,  # Optional, default: False
    'use_gui': True, # 目前只支持True
    'config_folder': f'configs{_instance_suffix}',  # 多开时自动使用子目录（如 configs/instance_2）
    'instance_id': _instance_id,  # 多开实例编号，用于日志等分目录
    'global_configs': [key_config_option, character_config],
    # 'screenshot_processor': make_bottom_right_black, # 在截图的时候对frame进行修改, 可选
    'gui_icon': 'icons/icon.png', #窗口图标, 最好不需要修改文件名
    'wait_until_before_delay': 0,
    'wait_until_check_delay': 0,
    'wait_until_settle_time': 0.5, #调用 wait_until时候, 在第一次满足条件的时候, 会等待再次检测, 以避免某些滑动动画没到预定位置就在动画路径中被检测到
    'ocr': { #可选, 使用的OCR库
        'lib': 'onnxocr',
        'auto_simplify': True, #自动繁体转简体, 需要ppocrv5等可以识别繁体的库
        'params': {
            'use_openvino': True,
        }
    },
    'windows': {  # Windows游戏请填写此设置
        'exe': ['onmyoji.exe','MuMuNxDevice.exe'],
        # optional, if set, will search the exe only
        # 'hwnd_class': 'UnrealWindow', #增加重名检查准确度
        'interaction': ['PostMessage'], # Genshin:某些操作可以后台, 部分游戏支持 PostMessage:可后台点击, 极少游戏支持 ForegroundPostMessage:前台使用PostMessage Pynput/PyDirect:仅支持前台使用
        'capture_method': ['WGC', 'BitBlt_RenderFull'],  # Windows版本支持的话, 优先使用WGC, 否则使用BitBlt_Full. 支持的capture有 BitBlt, WGC, BitBlt_RenderFull, DXGI
        'check_hdr': False, #当用户开启AutoHDR时候提示用户, 但不禁止使用
        'force_no_hdr': False, #True=当用户开启AutoHDR时候禁止使用
        'require_bg': True # 要求使用后台截图
    },
    'adb': {  # Windows游戏请填写此设置, mumu模拟器使用原生截图和input,速度极快. 其他模拟器和真机使用adb,截图速度较慢
        # optional, if set, will start the pacakge and ensure installed
        'packages': ['com.netease.onmyoji.wyzymnqsd_cps','com.netease.onmyoji',]
    },
    'start_timeout': 60,  # default 60
    'window_size': { #ok-script窗口大小
        'width': 1200,
        'height': 800,
        'min_width': 600,
        'min_height': 450,
    },
    'supported_resolution': {
        'ratio': '16:9', #支持的游戏分辨率
        'min_size': (1280, 720), #支持的最低游戏分辨率
        'resize_to': [(2560, 1440), (1920, 1080), (1600, 900), (1280, 720)], #可选, 如果非16:9自动缩放为 resize_to
    },
    'links': { # 关于里显示的链接, 可选
            'default': {
                'github': 'https://github.com/YunLiuZ/ok-Onmyoji',
            }
        },
    'screenshots_folder': f"screenshots/instance_{_instance_id}",
    'custom_tabs': [
        ['src.ui.MyTab', 'MyTab'],
        ['src.ui.ScheduleTab', 'ScheduleTab'],
        ['src.ui.TaskLoopTab', 'TaskLoopTab'],
    ],
    'gui_title': f'ok-Onmyoji #{_instance_id}',  #窗口名
    'template_matching': { # 可选, 如使用OpenCV的模板匹配
        'coco_feature_json': os.path.join('assets', 'coco_annotations.json'), #coco格式标记, 需要png图片, 在debug模式运行后, 会对进行切图仅保留被标记部分以减少图片大小
        'default_horizontal_variance': 0.002, #默认x偏移, 查找不传box的时候, 会根据coco坐标, match偏移box内的
        'default_vertical_variance': 0.002, #默认y偏移
        'default_threshold': 0.8, #默认threshold
    },
    'version': version, #版本
    'my_app': ['src.globals', 'Globals'], #可选. 全局单例对象, 可以存放加载的模型, 使用og.my_app调用
    'onetime_tasks': [  # 用户点击触发的任务
        # ── 日常 ──
        ["src.tasks.TaskScheduler", "TaskScheduler"],
        ["src.tasks.DailyTask", "DailyTask"],
        ["src.tasks.DelegationTask", "DelegationTask"],
        ["src.tasks.UtilizeTask", "UtilizeTask"],
        ["src.tasks.OrchidsTask", "OrchidsTask"],
        ["src.tasks.WantedQuestsTask", "WantedQuestsTask"],



        # ── 日常-战斗 ──
        ["src.tasks.AreaBossTask", "AreaBossTask"],
        ["src.tasks.RealmRaidTask", "RealmRaidTask"],
        ["src.tasks.GoldYoukaiTask", "GoldYoukaiTask"],
        ["src.tasks.ExperienceYoukaiTask", "ExperienceYoukaiTask"],

        ["src.tasks.DemonEncounter", "DemonEncounter"],

        # ── 日常-寮内 ──
        ["src.tasks.HuntTask", "HuntTask"],

        # ── 战斗 ──
        ["src.tasks.SoulZonesTask", "SoulZonesTask"],
        ["src.tasks.ExplorationTask", "ExplorationTask"],
        ["src.tasks.AwakeTask", "AwakeTask"],
        ["src.tasks.GoryouRealmTask", "GoryouRealmTask"],
        ["src.tasks.HeroTask", "HeroTask"],

        # ── 周常 ──
        ["src.tasks.SecretTask", "SecretTask"],
        ["src.tasks.DuelTask", "DuelTask"],
        # ["src.tasks.SixRealmsTask", "SixRealmsTask"],

        # ── 活动 ──
        ["src.tasks.GameEventsBattleTask", "GameEventsBattleTask"],
        ["src.tasks.UberBossTask", "UberBossTask"],


        # ── 其他 ──
        ["src.tasks.RestartGameTask", "RestartGameTask"],
        ["ok", "DiagnosisTask"],
        ["src.tasks.TaskLoop", "TaskLoop"],
        ["src.tasks.AutoScheduleRunner", "TimedTask"],
    ],
    'trigger_tasks': [
        # ["src.tasks.AutoRecover", "AutoRecover"],
        # ["src.tasks.AutoLoginTask", "AutoLoginTask"],

    ],
}
