import math
import random
import re
import time
from datetime import datetime, timedelta
from typing import List

import numpy as np

from ok import BaseTask, Logger, og, CannotFindException, TaskDisabledException

class BaseOmjTask(BaseTask):
    def into_explore(self):
        if self.home_ui == 1:
            if not self.wait_click_feature('Home_Explore', threshold=0.7,
                                            box=self.B('Home_Explore'),
                                            raise_if_not_found=False, time_out=6, after_sleep=1):
                self.log_warning("找不到探索")
                return False
        elif self.home_ui == 2:
            if not self.wait_click_feature('Fox_Home_Explore', threshold=0.7,
                                            box=self.box_of_screen(0.55, 0.27, 0.63, 0.44),
                                            raise_if_not_found=False, time_out=6, after_sleep=1):
                self.log_warning("找不到fox探索")
                return False
    def into_town(self):
        if self.home_ui == 1:
            if not self.wait_click_feature('Home_Town', threshold=0.8,
                                           time_out=6, box=self.B('Home_Town'),
                                           raise_if_not_found=False):
                self.log_warning("找不到町中")
                return False
        elif self.home_ui == 2:
            self.sleep(1)
            self.click_rect_random((0.79, 0.45, 0.81, 0.53))
            self.log_info("进入町中")



    def wait_click_feature(self, feature, *args, relative_x=None, relative_y=None, **kwargs):
        """重写框架方法：默认在匹配框内随机位置点击，而非固定中心。"""
        if relative_x is None:
            relative_x = random.uniform(0.15, 0.85)
        if relative_y is None:
            relative_y = random.uniform(0.15, 0.85)
        result = super().wait_click_feature(feature, *args,
                                            relative_x=relative_x,
                                            relative_y=relative_y, **kwargs)
        if result:
            self.log_info(f"随机点击相对位置: {relative_x:.3f}, {relative_y:.3f}")
        return result

    def wait_click_ocr(self, *args, after_sleep=0, recheck_time=0, **kwargs):
        """重写框架方法：OCR 识别后随机点击匹配框内位置，而非中心。"""
        result = super().wait_ocr(*args, **kwargs)
        if result is not None:
            rx = random.uniform(0.15, 0.85)
            ry = random.uniform(0.15, 0.85)
            self.log_info(f"随机点击相对位置: {rx:.3f}, {ry:.3f}")
            self.click_box(result, relative_x=rx, relative_y=ry, after_sleep=after_sleep)
            return result
        return None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.default_config.update({
            "User": "",
        })
        self.config_description.update({
            "User": "当前控制哪个角色，帮助多开时识别",
        })
# region global
    @property
    def home_ui(self):
        return og.my_app.home_ui

    @home_ui.setter
    def home_ui(self, value):
        og.my_app.home_ui = value

    @property
    def logged_in(self):
        return og.my_app.logged_in

    @logged_in.setter
    def logged_in(self, value):
        og.my_app.logged_in = value

    @property
    def onetime_failed(self):
        return og.my_app.onetime_failed

    @onetime_failed.setter
    def onetime_failed(self, value):
        og.my_app.onetime_failed = value

    @property
    def schedule_failed(self):
        return og.my_app.schedule_failed

    @schedule_failed.setter
    def schedule_failed(self, value):
        og.my_app.schedule_failed = value

    @property
    def failed_task(self):
        return og.my_app.failed_task

    @failed_task.setter
    def failed_task(self, value):
        og.my_app.failed_task = value

    @property
    def pending_tasks(self):
        return og.my_app.pending_tasks

    @pending_tasks.setter
    def pending_tasks(self, value):
        og.my_app.pending_tasks = value
# endregion
    def run_safe(self):
        """包装 run()：管理 fail_count + onetime_failed + failed_task。"""
        if not self.logged_in:
            if not self.executor.device_manager.device_connected():
                self.log_info("游戏未启动，尝试启动...")
                if not self.start_game():
                    self.log_warning("请手动启动游戏")
                return False
            elif self.wait_until(
                    condition=lambda:self.base_scene(),
                                        time_out=120,pre_action=lambda : self.log_page(),raise_if_not_found=False
                ):
                    self.logged_in = True
                    self.log_info("游戏启动成功")    
            else:
                self.log_info("游戏启动失败")
                return False
        elif self.unexpected_error():
            self.log_info("出现意外错误")
        elif btns := self.find_feature('Daily_New_Cancel', box=self.B('Cancel_Box'), threshold=0.7):
                self.click(btns[0], after_sleep=0.2)
                self.log_info('关闭弹窗1')
        
        try:
            result = self.run()
            if result is False:
                if self.logged_in:
                    og.my_app.fail_count[self.name] = og.my_app.fail_count.get(self.name, 0) + 1
                self.onetime_failed = True
                self.failed_task = self.name
                self.log_error(f"[{self.name}] 返回 False，fail_count={og.my_app.fail_count.get(self.name, 0)}")
                return False
            og.my_app.fail_count[self.name] = 0  # 成功归零
            return True
        except TaskDisabledException:
            self.log_info(f"[{self.name}] 已停止")
            raise
        except Exception as e:
            og.my_app.fail_count[self.name] = og.my_app.fail_count.get(self.name, 0) + 1
            self.onetime_failed = True
            self.failed_task = self.name
            self.log_error(f"[{self.name}] 异常: {e}，fail_count={og.my_app.fail_count.get(self.name, 0)}")
            return False

    def _rect_random_point(self, rect, margin=0.1):
        """在矩形内取随机点（默认中间 80% 区域）。支持相对坐标元组 (x1,y1,x2,y2) 或 Box 对象。"""
        if hasattr(rect, 'x'):  # Box 对象，转相对坐标
            h, w = self.frame.shape[:2]
            rect = (rect.x / w, rect.y / h, (rect.x + rect.width) / w, (rect.y + rect.height) / h)
        x1, y1, x2, y2 = rect
        x = random.uniform(x1 + (x2 - x1) * margin, x2 - (x2 - x1) * margin)
        y = random.uniform(y1 + (y2 - y1) * margin, y2 - (y2 - y1) * margin)
        return x, y
    def click_rect_random(self, rect, margin=0.1, after_sleep=1):
        """在矩形内随机点击。"""
        x, y = self._rect_random_point(rect, margin)
        self.click_relative(x, y, after_sleep=after_sleep)
        self.log_info(f"点击{x:.2f},{y:.2f}")
# region Logged
    def wait_home(self):
        if not self.logged_in:
            if self.base_scene():
                self.logged_in = True
                return True
        return False
    def log_page(self):
        if self.base_scene():
            self.logged_in = True
            return True
        if self.ocr_and_click(['进入','游戏'],3,box=self.box_of_screen(0.41, 0.78, 0.58, 0.88)):
            self.log_info("进入游戏")
            if self.base_scene():
                self.logged_in = True
                return True
        if text := self.ocr(match='公告',box=self.box_of_screen(0,0,0.24,0.81)):
            self.log_info("有公告123")
            if btns := self.find_feature('Daily_New_Cancel', box=self.B('Cancel_Box'), threshold=0.7):
                self.click(btns[0], after_sleep=0.2)
                self.log_info('关闭弹窗1')
        if self.ocr(match=re.compile('下载'),
                     box=self.box_of_screen(0.37, 0.87, 0.63, 0.96)):
            self.log_info("检测到正在下载")
            self.sleep(5)
        if self.ocr(match='切换',box=self.box_of_screen(0.38, 0.69, 0.62, 0.77)):
            self.click_relative(0.5,0.83)
            self.sleep(3)
            if self.base_scene():
                self.logged_in = True
        if self.ocr(match=re.compile('公告|扫码|下载|修复|账号'),
                    box=self.box_of_screen(0.92, 0.08, 0.99, 0.91),):
            self.click_relative(0.5, 0.83)
            self.sleep(3)
            if self.base_scene():
                self.logged_in = True
        if btns := self.find_feature('Daily_New_Cancel',
                                     box=self.B('Cancel_Box'), threshold=0.8):
            self.click(btns[0], after_sleep=0.2)
            self.log_info('关闭弹窗2')
        if btns := self.find_feature('Cancel_Old',
                                     box=self.B('Cancel_Box'), threshold=0.8):
            self.click(btns[0], after_sleep=0.2)
            self.log_info('关闭弹窗3')
        if btns := self.find_feature('Back', box=self.B('Back'), threshold=0.8):
            self.click(btns[0], after_sleep=0.5)
            self.log_info('点击 Back')
        if btns := self.find_feature('Home_Button', box=self.B('Home_Button'), threshold=0.8):
            self.click(btns[0], after_sleep=0.3)
            self.log_info('点击 Home_Button')
        if res:=self.ocr(match=re.compile("确认|确定"),
                    box=self.box_of_screen(0.2,0.2,0.8,0.8)):
            self.log_info("点击确定")
            self.click(res[0], after_sleep=0.2)
        if text := self.ocr(
            match=re.compile('正在连接|断开|重新连接|其他设备'),
            box=self.box_of_screen(0.34, 0.36, 0.66, 0.65),
        ):
            msg = ' '.join(t.name for t in text)
            self.log_info(f"检测到意外弹窗: {msg}")

            if re.search('正在连接', msg):
                self.log_info("网络问题，等待10秒后重试...")
                self.sleep(10)
                self.unexpected_error()

            if re.search('断开|重新连接', msg):
                self.log_info("游戏已断开连接，重启游戏")
                self.restart_game()

            if re.search('其他设备', msg):
                self.log_info("检测到其他设备登录，重启游戏")
                self.restart_game()
    def start_game(self):
        pkg = self.executor.config.get('adb', {}).get('packages', [''])[0]
        self.log_info("→ 启动游戏...")
        try:
            self.adb_shell(
                f'monkey -p {pkg} -c android.intent.category.LAUNCHER 1',
                timeout=10,
            )
        except Exception as e:
            self.log_error(f"启动游戏失败: {e}")
            return False
        self.log_info("→ 等待游戏加载...")
        if self.wait_until(
            condition=lambda:self.base_scene(),
                                time_out=120,pre_action=lambda : self.log_page(),raise_if_not_found=False
        ):
            self.logged_in = True
            self.log_info("游戏启动成功")
            return True
        self.log_info("游戏启动失败")
        return False
    def _clear_flags(self):
        self.onetime_failed = False
        self.schedule_failed = False
        self.failed_task = ""
        
    
    def restart_game(self, wait_load=True):
        """通过 ADB 强制停止并重新启动游戏。返回 True 表示重启成功。"""
        pkg = self.executor.config.get('adb', {}).get('packages', [''])[0]
        if not pkg:
            self.log_error("未配置 ADB packages，无法重启游戏")
            return False

        self.log_info(f"正在重启游戏 ({pkg})...")

        # 强制停止
        self.log_info("→ 停止游戏...")
        try:
            self.adb_shell(f'am force-stop {pkg}', timeout=10)
        except Exception as e:
            self.log_warning(f"force-stop 异常（可能已停止）: {e}")

        self.sleep(2)
        self.logged_in = False
        # 重新启动
        self.log_info("→ 启动游戏...")
        try:
            self.adb_shell(
                f'monkey -p {pkg} -c android.intent.category.LAUNCHER 1',
                timeout=10,
            )
            self.sleep(10)
        except Exception as e:
            self.log_error(f"启动游戏失败: {e}")
            return False
        return True

    def unexpected_error(self):
        """检测意外弹窗并处理。返回 True 表示已处理，False 表示无需处理。"""
        if text := self.ocr(
            match=re.compile('正在连接|断开|重新连接|其他设备'),
            box=self.box_of_screen(0.34, 0.36, 0.66, 0.65),
        ):
            msg = ' '.join(t.name for t in text)
            self.log_info(f"检测到意外弹窗: {msg}")

            if re.search('正在连接', msg):
                self.log_info("网络问题，等待10秒后重试...")
                self.sleep(10)
                return self.unexpected_error()

            if re.search('断开|重新连接', msg):
                self.log_info("游戏已断开连接，重启游戏")
                return self.restart_game()

            if re.search('其他设备', msg):
                self.log_info("检测到其他设备登录，重启游戏")
                return self.restart_game()

        return False

# endregion
#region Home
    def base_scene(self):
        if home := self.find_one(["Home_Store","Home_Shikigami_Chronicles"], threshold=0.8, box=self.B('bottom')):
            self.log_info("home")
            return True
        if town := self.find_feature('Home_Town', threshold=0.8, box=self.B('Home_Town')):
            self.log_info("town")
            return True

        if exploration := self.find_one(["Exploration_Delegation","Exploration_Hero","Exploration_Awake"],
                                        box=self.B('bottom')):
            self.log_info("exploration")
            return True
        else:
            return False
    def in_home_and_back(self):

        if self.In_Home():
            self.log_info("在主页")
        else:
            self.log_info("不在主页")
            self.Back_Home()
        return True
    def In_Home(self):
        want = self.find_one(["Daily_New_Cancel"], threshold=0.8, box=self.box_of_screen(0.57, 0.12, 0.66, 0.24))
        if want:
            self.log_info("悬赏封印")
            if self.wait_click_feature('Daily_New_Cancel', threshold=0.7,
                                       box=self.box_of_screen(0.57, 0.12, 0.66, 0.24),
                                       raise_if_not_found=False, time_out=3, after_sleep=1):
                self.log_info("关闭悬赏封印")
                self.sleep(1)
        idle = self.find_one(["Home_Idle_setting","Home_Idle_Chat"], threshold=0.75,
                             box=self.box_of_screen(0.01, 0.02, 0.26, 0.15))
        if idle:
            self.log_info("闲庭模式")
            if self.wait_click_feature('Home_Idle_Back', threshold=0.7,
                                           box=self.box_of_screen(0.01, 0.02, 0.26, 0.15),
                                           raise_if_not_found=False, time_out=3, after_sleep=1):
                self.log_info("退出闲庭模式")
                self.sleep(1)
        self.log_info("寻找町中")
        fox_town = self.wait_feature('Fox_Home_Explore', threshold=0.8,
                                     time_out=3, box=self.box_of_screen(0.55, 0.27, 0.63, 0.44),
                                     raise_if_not_found=False)
        # fox_town = self.wait_feature('Fox_Home_Feature', threshold=0.9,
        #                   time_out=3,box=self.box_of_screen(0.22, 0.24, 0.34, 0.57),
        #                   raise_if_not_found=False)
        fox_town1 = None
        if not fox_town:
            fox_town1 = self.wait_feature('Fox_Home_Explore', threshold=0.8,
                                          time_out=3, box=self.box_of_screen(0.39, 0.18, 0.91, 0.63),
                                          raise_if_not_found=False)
            # fox_town1 = self.wait_feature('Fox_Home_Feature', threshold=0.9,
            #                           time_out=3,box=self.box_of_screen(0.11, 0.16, 0.62, 0.7),
            #                           raise_if_not_found=False)
        town = town1 = None
        if fox_town or fox_town1:
            self.home_ui = 2
            self.log_info("Fox")
            town, town1 = fox_town, fox_town1
        else:
            if not (town := self.wait_feature('Home_Town', threshold=0.8,
                          time_out=3,box=self.B('Home_Town'),
                          raise_if_not_found=False)):
                town = self.find_feature('Home_Explore', threshold=0.8, box=self.B('Home_Explore'))
            if not town:
                town1 = self.find_one(["Home_Town", "Home_Explore"], threshold=0.8, box=self.B('Home_Exp'))
            if town or town1:
                self.home_ui = 1
                self.log_info("Home")
        self.sleep(1)
        home = self.find_one(["Home_Store","Home_Shikigami_Chronicles","YinYang_Lodge"], threshold=0.75, box=self.B('bottom'))




        if town and home:
            self.log_info("主页")
            return True
        elif town and (not home):
            self.log_info("卷轴没有打开")
            self.sleep(0.5)
            self.click_relative(0.94, 0.89,after_sleep=1)
            if  self.find_one(["Home_Store","Home_Shikigami_Chronicles","YinYang_Lodge"], threshold=0.75, box=self.B('bottom')):
                return True
        elif town1 and home:
            if self.reset():
                return True
        elif town1 and (not home):
            self.log_info("卷轴没有打开,而且角色位置不是很对")
            self.sleep(0.5)
            self.click_relative(0.94, 0.89,after_sleep=1)
            if home := self.find_one(["Home_Store","Home_Shikigami_Chronicles","YinYang_Lodge"], threshold=0.75, box=self.B('bottom')):
                if self.reset():
                    return True
        elif home:
            if self.reset():
                return True
        return False
       
    def Back_Home(self):
        """快速路径：Home_Button → Back → Home_Button。"""
        self.log_info('进入backhome')
        if btns := self.find_feature('Home_Button', box=self.B('Home_Button'), threshold=0.8):
            self.click_rect_random(btns[0])
            # self.click(btns[0], after_sleep=2)
            self.log_info('点击 Home_Button')
            if self.In_Home():
                return True
            else:
                if self.wait_click_feature('Confirm_Ocr', threshold=0.8,
                                               time_out=3, box=self.box_of_screen(0.45, 0.41, 0.74, 0.75),
                                               raise_if_not_found=False):
                    self.log_warning("点击确认")
        self.sleep(0.3)
        if btns := self.find_feature('Back', box=self.B('Back'), threshold=0.8):
            self.click_rect_random(btns[0])
            # self.click(btns[0], after_sleep=0.5)
            self.log_info('点击 Back')
            if self.In_Home():
                return True
            else:
                if self.wait_click_feature('Confirm_Ocr', threshold=0.8,
                                           time_out=3, box=self.box_of_screen(0.45, 0.41, 0.74, 0.75),
                                           raise_if_not_found=False):
                    self.log_warning("点击确认")
        self.sleep(0.3)
        if btns := self.find_feature('Home_Button', box=self.B('Home_Button'), threshold=0.8):
            self.click_rect_random(btns[0])
            self.log_info('点击 Home_Button')
            if self.In_Home():
                return True
        if self.Back_Home_loop():
            return True
        else:
            self.log_warning("无法回到主页，可能出现未知错误，尝试重启")
        if self.wait_until(
                    condition=lambda:self.base_scene(),
                                        time_out=60,pre_action=lambda : self.log_page(),raise_if_not_found=False
                ):
            self.logged_in = True
            self.log_info("游戏启动成功")
        else:
            self.log_warning("出现未知错误！重启")
            self.restart_game()
            if self.wait_until(
                    condition=lambda: self.base_scene(),
                    time_out=120, pre_action=lambda: self.log_page(), raise_if_not_found=False
            ):
                self.logged_in = True
                return True
            else:
                self.log_warning("无法恢复，请手动查看情况")
                return False

    def Back_Home_loop(self):
        """顽固路径：循环消弹窗直到回到主页。"""
        self.log_info('进入backhome循环')

        cancel_box = self.box_of_screen(0.5, 0, 1, 0.5)

        def try_back():
            if btns := self.find_feature('Daily_New_Cancel',
                                          box=cancel_box, threshold=0.8):
                self.click_rect_random(btns[0])
                self.log_info('关闭弹窗')
                return
            elif btns := self.find_feature( 'Cancel_Old',
                                          box=cancel_box, threshold=0.8):
                self.click_rect_random(btns[0])
                self.log_info('关闭弹窗')
                return
            elif btns := self.find_feature('Back', box=self.B('Back'), threshold=0.8):
                self.click_rect_random(btns[0])
                self.log_info('点击 Back')
                return
            elif btns := self.find_feature('Home_Button', box=self.B('Home_Button'), threshold=0.8):
                self.click_rect_random(btns[0])
                self.log_info('点击 Home_Button')
            else:
                #如果卡在战斗失败 点击应该有用
                self.click_relative(0.2,0.2,after_sleep=0.1)
                self.click_relative(0.2, 0.2, after_sleep=0.1)
        return self.wait_until(
            self.In_Home,
            time_out=40,
            post_action=try_back,
            raise_if_not_found=False,
        )

    def reset(self):
        """从阴阳寮返回主页。"""
        self.log_info("寻从阴阳寮返回主页")
        if not self.wait_click_feature('YinYang_Lodge', threshold=0.7,
                                        box=self.B('YinYang_Lodge'),
                                        raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_warning("找不到YinYang_Lodge")
            return False
        self.info_set("步骤", "进入YinYang_Lodge")
        self.wait_click_feature('Home_Button', threshold=0.8, box=self.B('Home_Button'),
                                after_sleep=2,time_out=5,raise_if_not_found=False)
        return True

    def in_store(self):
        self.log_info('进入判断')
        if self.find_one(
            ['Gift_Store','Grocery_Store'],
            threshold=0.8,box=self.box_of_screen(0, 0.8, 1, 1)
        ):
            self.log_info('in store')
            self.sleep(1)
            return True
        return False
#endregion     
    
    
    def ocr_and_click(self, match, sleep: float = 0.5,time_out :float =6, box=None, random_click: bool = True,raise_if_not_found=False) -> bool:
        """OCR 指定区域按优先级模糊匹配文字并点击。返回 True/False。
        match: str 或 list[str]，内部自动转正则（包含即匹配）。
        random_click=True 时在识别框内随机选点点击，False 时点中心。
        """
        import re
        if isinstance(match, str):
            match = [match]
        for m in match:
            results = self.wait_ocr(match=re.compile(m), box=box, threshold=0.7,time_out=time_out,raise_if_not_found=raise_if_not_found)
            if results:
                r = results[0]
                if random_click:
                    rx = random.uniform(0.15, 0.85)
                    ry = random.uniform(0.15, 0.85)
                    self.click_box(r, relative_x=rx, relative_y=ry, after_sleep=sleep)
                else:
                    self.click_box(r, after_sleep=sleep)
                self.log_info(f"OCR '{m}' -> '{r.name}' 并点击")
                return True
        return False


    def B(self, name: str):
        """快捷获取特征搜索 Box：self.B('Home_Sign') → Box 对象。"""
        from src.feature_boxes import BOX
        coords = BOX.get(name, BOX["full"])
        return self.box_of_screen(*coords)

    def click_nth(self, axis: str, fixed: float, pos_map: dict, n: int, label: str = ""):
        """点击列表中第 n 项。
        axis='x': X 固定，Y 从 pos_map 查（纵向列表）
        axis='y': Y 固定，X 从 pos_map 查（横向列表）
        """
        coord = pos_map.get(n)
        if coord is None:
            self.log_warning(f"第 {n} 个{label} 不在坐标表中")
            return
        x, y = (fixed, coord) if axis == 'x' else (coord, fixed)
        self.click_relative(x, y, after_sleep=1)
        self.log_info(f"选择第 {n} 个{label} ({x}, {y})")
    def click_relative(self, x, y, *args, **kwargs):
        # 固定坐标点击加入小幅随机偏移，模拟人手（框架为精确像素点击，无随机）
        x = min(max(x + random.uniform(-0.0035, 0.0035), 0.0), 1.0)
        y = min(max(y + random.uniform(-0.005, 0.005), 0.0), 1.0)
        return super().click_relative(x, y, *args, **kwargs)

    def click_box(self, box=None, relative_x=0.5, relative_y=0.5, raise_if_not_found=False,
                  move_back=False, move=True, down_time=0.01, after_sleep=1):
        # 框架 relative_with_variance 的方差恒为 ±0.1 像素（int 后等于无随机），
        # 这里改为在框内 15%~85% 范围真实随机取点
        if isinstance(box, list):
            if len(box) > 0:
                box = box[0]
        if isinstance(box, str):
            box = self.get_box_by_name(box)
        if not box:
            self.logger.error("click_box box is None")
            if raise_if_not_found:
                raise Exception("click_box box is None")
            return
        rx = min(max(relative_x + random.uniform(-0.15, 0.15), 0.15), 0.85)
        ry = min(max(relative_y + random.uniform(-0.15, 0.15), 0.15), 0.85)
        x, y = int(box.x + box.width * rx), int(box.y + box.height * ry)
        return self.click(x, y, name=box.name, move_back=move_back, move=move,
                          down_time=down_time, after_sleep=after_sleep)

    def _swipe(self,x:float,y:float,to_x:float,to_y:float,duration:float):
        h, w = self.frame.shape[:2]
        # 起终点加入随机偏差，滑动时长也微调
        jx, jy = 0.015, 0.02
        x += random.uniform(-jx, jx)
        y += random.uniform(-jy, jy)
        to_x += random.uniform(-jx, jx)
        to_y += random.uniform(-jy, jy)
        self.swipe(
            int(x * w), int(y * h),  # 起点像素
            int(to_x * w), int(to_y * h),  # 终点像素
            duration=duration + random.uniform(-0.04, 0.08),
        )

        self.log_info('滑动完成')

    def swipe(self, from_x, from_y, to_x, to_y, duration=0.5, after_sleep=0.1, settle_time=0):
        """覆盖框架 swipe：框架按 duration/100 计算插值步数（毫秒值再除100），
        0.35~0.5 秒只有 3~5 步且总拖动时长不到 50ms，属于「瞬移甩动」，
        游戏会按快速轻扫处理（限速/惯性衰减），实际画面位移很小。
        这里按 ~60fps 真实插值移动，模拟人手拖动节奏。失败时回退框架实现。"""
        self.executor.reset_scene()
        try:
            from pynput import mouse
            interaction = self.executor.interaction
            capture = interaction.capture
            ax1, ay1 = capture.get_abs_cords(from_x, from_y)
            ax2, ay2 = capture.get_abs_cords(to_x, to_y)
            controller = mouse.Controller()
            controller.position = (ax1, ay1)
            time.sleep(0.08)
            controller.press(mouse.Button.left)
            time.sleep(random.uniform(0.03, 0.06))
            steps = max(8, int(duration / 0.016))
            for i in range(1, steps + 1):
                t = i / steps
                controller.position = (int(ax1 + (ax2 - ax1) * t), int(ay1 + (ay2 - ay1) * t))
                time.sleep(0.016)
            time.sleep(random.uniform(0.03, 0.06))
            controller.release(mouse.Button.left)
            if settle_time > 0:
                time.sleep(settle_time)
        except Exception as e:
            self.log_warning(f"自定义滑动失败，回退框架实现: {e}")
            super().swipe(from_x, from_y, to_x, to_y, duration=duration, after_sleep=0, settle_time=settle_time)
        if after_sleep > 0:
            self.sleep(after_sleep)

    # ---------- 游戏重启 ----------

