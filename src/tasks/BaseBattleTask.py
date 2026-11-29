import re
import random

from src.tasks.BaseOmjTask import BaseOmjTask


class BaseBattleTask(BaseOmjTask):
    """战斗任务基类：统一管理阵容锁定、预设队伍切换等战斗配置。"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.green = {
            1: (0.1, 0.75),
            2: (0.3, 0.67),
            3: (0.45, 0.62),
            4: (0.61, 0.71),
            5: (0.79, 0.75),
            6: (0.44, 0.85),
        }
        self.group = 0
        self.team = 0


        self.trigger_count = 1 #想法是 多次启动多次记录
        self.count = 1 #每次启动战斗的次数 每次启动刷新的


        self.next_sleep_count = 0
        self.is_sleep = 0
        self.count_range = [0,0]
        self.time_range = [0,0]

        self.default_config.update({
            "RandomSleep":"1,3,10,30,60",
            "Lock Team Enable": False,
            "Preset Enable": False,
            "Preset Team": "1,1",
            "Team Name":"",
            "AttackNumber":"1",
            "BattleTime": "180",
            "Green Enable": "0",
        })

        self.config_description.update({
            "RandomSleep": "以1,3,10,30,60为例，1表示开启0关闭，3，10为在这个范围随机次数打多少次会休息，30，60为随机休息多少秒，建议大量的战斗都开启这个功能，模拟人操作",
            "Lock Team Enable": "不开启时默认锁定阵容，开启后第一次将切换阵容第二次锁定",
            "Preset Enable": "开启后战斗前自动切换到指定的预设队伍。",
            "Preset Team": "预设队伍编号，格式：组,队  例如 1,5 表示第1组第4个队伍，最大支持8和4。和Team Name二选一填写",
            "Team Name": "此功能暂时没设置好不要使用，预设组，队伍名，理论上可以让队伍选择更多，但是推荐尽量用上面那个，因为更稳定",
            "BattleTime": "通过时间，一般情况下不用修改，但当战斗时长接近或者有可能超过180秒时，应该设置为大致的战斗时间加三十秒即可",
            "Green Enable": "是否绿标，从左到右填写1-6，6为阴阳师，0为不绿标"
        })
        self.config_type.update({
        })

    @property
    def AttackNumber(self):
        return int(self.config["AttackNumber"])

    @property
    def BattleTime(self):
        return int(self.config["BattleTime"])

    @property
    def GreenNum(self):
        return int(self.config["Green Enable"])

    def _parse_preset(self, preset="1,1"):
        """解析 组,队 字符串（如 "1,5"），返回 (group, team)。"""
        parts = preset.split(",")
        if len(parts) == 2:
            return int(parts[0].strip()), int(parts[1].strip())
        if len(parts) == 6:
            return int(parts[0].strip()), int(parts[1].strip()), int(parts[2].strip()),int(parts[3].strip()), int(parts[4].strip()),int(parts[5].strip())
        return 1, 1
    def _random_sleep(self,randomsleep):
        parts = randomsleep.split(",")
        if len(parts) == 5:
            return (int(parts[0].strip()),[int(parts[1].strip()), int(parts[2].strip())],
                    [int(parts[3].strip()), int(parts[4].strip())])
        return 0,[0,0],[0,0]





    def SwitchSoul_by_name(self,group:int,team:int,team_name:str):
        if self.wait_click_feature('Home_Shikigami_Chronicles', threshold=0.7,
                                   box=self.B('bottom'),
                                   raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_info("Home_Shikigami_Chronicles")
            self.info_set("步骤", "进入Home_Shikigami_Chronicles")
        elif text := self.ocr_and_click(['式神'], 1, box=self.B('Home_Shikigami_Chronicles')):
            self.log_info(f"OCR: {text}")
        else:
            self.log_info('找不到Home_Shikigami_Chronicles')
            return False

        if self.wait_click_ocr(match='预设',
                               box=self.B('Home_Shikigami_Presets'), time_out=6, after_sleep=1):
            self._swipe(0.91, 0.22, 0.91, 0.77, 0.5)
            self.sleep(0.5)


        group_rows = {1: 0.17, 2: 0.27, 3: 0.35, 4: 0.47, 5: 0.56, 6: 0.67, 7: 0.75}
        self.click_nth('x', 0.91, group_rows, group, "预设组")

        self._swipe(0.59, 0.19, 0.59, 0.81, 0.2)  # 从第一个开始
        self._swipe(0.59, 0.19, 0.59, 0.81, 0.2)  # 从第一个开始
        for i in range(2):
            self._swipe(0.59, 0.81, 0.59, 0.19, 1)  # 从第一个开始
            if res := self.ocr(match=re.compile(self.config["Team_Name"]),
                               box=self.box_of_screen(0.4, 0.18, 0.65, 0.9)):
                # 只有一个关键词，取第一个匹配结果，算 y 中心，从右列点击
                h = self.frame.shape[0]
                match = res[0]
                center_y = (match.y + match.height / 2) / h
                self.click_relative(0.77, center_y)
                self.sleep(0.5)
                if text := self.ocr('确认', box=self.box_of_screen(0.50, 0.53, 0.66, 0.63)):
                    self.click(text[0], after_sleep=0.5)
                if text := self.ocr('确认', box=self.box_of_screen(0.50, 0.53, 0.66, 0.63)):
                    self.click(text[0], after_sleep=0.5)
                break
            elif i == 1:
                self.log_warning("换御魂失败")
                return  False
        if not self.wait_click_feature('Back', threshold=0.7,
                                       box=self.B('Back'),
                                       raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_info('回家')
            return True
        else:
            self.log_info('找不到Home_Shikigami_Chronicles')
            self.in_home_and_back()

    def SwitchSoul_by_num(self,group:int,team:int):
        """按编号切换预设队伍（从 config 读取 Preset Group / Preset Team)。"""

        if self.wait_click_feature('Home_Shikigami_Chronicles', threshold=0.7,
                                        box=self.B('bottom'),
                                        raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_info("Home_Shikigami_Chronicles")
            self.info_set("步骤", "进入Home_Shikigami_Chronicles")
        elif text:=self.ocr_and_click(['式神'],1,box=self.B('Home_Shikigami_Chronicles')):
            self.log_info(f"OCR: {text}")
        else:
            self.log_info('找不到Home_Shikigami_Chronicles')
            return False
    

        if self.wait_click_ocr(match='预设',
                            box=self.B('Home_Shikigami_Presets'),time_out=6,after_sleep=1):
            self.sleep(1)
            self._swipe(0.91, 0.22, 0.91, 0.77, 0.5)
            self.sleep(0.5)

            group_rows = {
                1: (0.87, 0.12, 0.96, 0.19),
                2: (0.86, 0.22, 0.96, 0.28),
                3: (0.87, 0.32, 0.96, 0.37),
                4: (0.87, 0.41, 0.95, 0.47),
                5: (0.87, 0.51, 0.96, 0.57),
                6: (0.87, 0.6, 0.96, 0.66),
                7: (0.87, 0.69, 0.96, 0.77),
                8: (0.89, 0.82, 0.95, 0.84),
            }
            self.click_rect_random(group_rows[group])
            self.sleep(1)
            team_rows = {
                1: (0.77, 0.2, 0.78, 0.23),
                2: (0.77, 0.42, 0.78, 0.44),
                3: (0.77, 0.63, 0.79, 0.66),
                4: (0.77, 0.84, 0.78, 0.87),
            }
            self.click_rect_random(team_rows[team])
            self.sleep(1)

            self.sleep(1)
            if text := self.ocr('确认',box=self.box_of_screen(0.50,0.53,0.66,0.63)):
                self.click(text[0],after_sleep=0.5)
            if text := self.ocr('确认',box=self.box_of_screen(0.50,0.53,0.66,0.63)):
                self.click(text[0],after_sleep=0.5)
            if self.wait_click_feature('Back', threshold=0.7,
                                            box=self.B('Back'),
                                            raise_if_not_found=False, time_out=6, after_sleep=1):
            
                self.log_info('回家')
            else:
                self.log_info('找不到Home_Shikigami_Chronicles')
        self.in_home_and_back()




# region 预设
    def Lock_team(self, confirm_box: tuple,lock = True):
        LOCK_NAMES = ["Soul_Lock", "Lock", "Areaboss_Lock", "RealmRaid_Lock","Secret_Lock","Challenge_Lock"]
        NOT_LOCK_NAMES = ["Soul_Not_Lock", "Not_Lock", "Areaboss_Not_Lock", "RealmRaid_Not_Lock","Secret_Not_Lock","Challenge_Not_Lock"]
        if res := self.find_one(LOCK_NAMES, threshold=0.8, box=self.box_of_screen(*confirm_box)):
            self.log_info("检查到上锁")
            if lock:
                self.log_info("上锁")
                return True
            else:
                self.click(res)
                self.log_info("解锁")
                return False
        elif res := self.find_one(NOT_LOCK_NAMES, threshold=0.8, box=self.box_of_screen(*confirm_box)):
            if lock:
                self.click(res)
                self.log_info("上锁")
                return True
            else:
                self.log_info("解锁")
                return False
        self.log_warning("无法识别开锁解锁")
    def Change_team(self,group:int,team:int):
        self.log_info("进入检测2")
        if self.wait_click_ocr(match=re.compile("预设"),
                            box=self.box_of_screen(0.02, 0.87, 0.14, 1.0),
                            raise_if_not_found=False, time_out=120):
            self.sleep(2)
            group_rows = {
                1: (0.04, 0.35, 0.11, 0.4),
                2: (0.04, 0.43, 0.11, 0.49),
                3: (0.04, 0.52, 0.11, 0.57),
                4: (0.04, 0.61, 0.11, 0.66),
                5: (0.04, 0.69, 0.11, 0.75),
                6: (0.04, 0.78, 0.11, 0.83),
                7: (0.04, 0.87, 0.11, 0.93),
                8: (0.04, 0.95, 0.11, 0.96),
            }
            self.click_rect_random(group_rows[group])
            self.sleep(1)
            team_rows = {
                1: (0.36, 0.33, 0.45, 0.43),
                2: (0.36, 0.5, 0.45, 0.63),
                3: (0.35, 0.67, 0.45, 0.78),
                4: (0.35, 0.84, 0.45, 0.87),
            }
            self.click_rect_random(team_rows[team])
            self.sleep(0.5)

            team_rows = {1: 0.36, 2: 0.53, 3: 0.69, 4: 0.85}
            self.click_nth('x', 0.35, team_rows, team, "预设队伍")
            self.sleep(0.5)
            if self.wait_click_ocr(match=re.compile("确定"),
                                   box=self.box_of_screen(0.26, 0.88, 0.40, 0.96),
                                   raise_if_not_found=False, time_out=2):
                self.click_relative(0.33, 0.93, after_sleep=0.5)
                self.log_warning("御魂不一致！！")
                #开战
                self.click_relative(0.91, 0.79)
                return True
            else:
                # 开战
                self.click_relative(0.33,0.93,after_sleep=0.5)
                self.click_relative(0.91, 0.79)
                return True
        else:
            self.click_relative(0.91, 0.79)
            self.log_warning("没有识别到预设")
            return False
# endregion
    def Find_finish(self, battle_time, success_box='Battle_Success'):
        """
        等待战斗结束并处理结算画面。

        Returns:
            1  战斗成功
            2  战斗失败
            3  超时
        """
        result = 1

        def finish():
            if self.wait_ocr(match=re.compile("点击|屏幕|继续"),
                             box=self.box_of_screen(0.34, 0.87, 0.67, 1),
                             raise_if_not_found=False, time_out=3):
                self.sleep(0.5)
                if random.randint(1, 2) == 1:
                    self.click_rect_random((0.68, 0.1, 0.97, 0.19))
                else:
                    self.click_rect_random((0.49, 0.89, 0.97, 0.96))
                if self.wait_ocr(match=re.compile("点击|屏幕|继续"),
                             box=self.box_of_screen(0.34, 0.87, 0.67, 1),
                             raise_if_not_found=False, time_out=1):
                    self.log_info("第一次没点到")
                    self.sleep(0.5)
                    if random.randint(1, 2) == 1:
                        self.click_rect_random((0.68, 0.1, 0.97, 0.19))
                        return True
                    else:
                        self.click_rect_random((0.49, 0.89, 0.97, 0.96))
                        return True
                else:
                    self.log_info("第一次点到Battle_Finish")
                    return True
            if res := self.wait_feature('Battle_Finish', threshold=0.9,
                                        box=self.B('Battle_Finish'),
                                        raise_if_not_found=False, time_out=6):
                self.sleep(0.5)
                if random.randint(1, 2) == 1:
                    self.click_rect_random((0.06, 0.3, 0.17, 0.66))
                else:
                    self.click_rect_random((0.87, 0.31, 0.96, 0.62))

                if res1 := self.find_one('Battle_Finish', threshold=0.7,
                                          box=self.B('Battle_Finish')):
                    self.click(res1, after_sleep=0.1)
                    self.click(res1, after_sleep=0.1)
                    self.click(res1, after_sleep=0.1)
                    self.log_info("第一次没点到Battle_Finish")
                    return True
                else:
                    self.log_info("第一次点到Battle_Finish")
                    return True
            return False

        def check():
            nonlocal result
            if self.wait_feature('Battle_Success', threshold=0.9,
                                               box=self.B('success_box'),
                                                raise_if_not_found=False, time_out=1,):
                self.sleep(0.2)
                self.click_rect_random((0.1, 0.1, 0.9, 0.47))
                if res1 := self.find_one('Battle_Success', threshold=0.9,
                                                          box=self.B('success_box')):
                    self.click_rect_random((0.1, 0.1, 0.9, 0.47))
                    self.sleep(0.5)
                    self.log_info("第一次没点到Battle_Success")
                else:
                    self.log_info("第一次点到Battle_Success")
                if finish():
                    return True
                else:
                    return False
            if res := self.find_one('Battle_Finish', threshold=0.7,
                                        box=self.B('Battle_Finish')):
                self.click_rect_random(res)
                self.sleep(1)
                if res1 := self.find_one('Battle_Finish', threshold=0.7,
                                          box=self.B('Battle_Finish')):
                    self.click_rect_random(res1)
                    self.log_info("第一次没点到1")
                    self.sleep(1)
                    return True
                else:
                    self.log_info("第一次点到1")
                    return True
            if self.wait_ocr(match=re.compile("通关|时间"),box=self.box_of_screen(0.1, 0.77, 0.24, 0.86),
                             time_out=1,raise_if_not_found=False):
                self.sleep(1)
                self.click_rect_random((0.36, 0.07, 0.61, 0.18))
                self.log_info("通关")
                return True
            # if res := self.find_one('Battle_Finish_Soul', threshold=0.7,
            #                             box=self.B('Battle_Finish_Soul')):
            #     self.click(res)
            #     self.sleep(1)
            #     if res1 := self.find_one('Battle_Finish_Soul', threshold=0.7,
            #                               box=self.B('Battle_Finish_Soul')):
            #         self.click(res1)
            #         self.log_info("第一次没点到2")
            #         self.sleep(1)
            #         return True
            #     else:
            #         self.log_info("第一次点到2")
            #         return True
            if res := self.find_one('Battle_Failure', threshold=0.9,
                                        box=self.B('Battle_Failure')):
                self.click_rect_random(res)
                self.sleep(0.5)
                if res1 := self.find_one('Battle_Failure', threshold=0.9,
                                        box=self.B('Battle_Failure')):
                    self.click_rect_random(res1)
                    self.log_info("第一次没点到")
                    self.sleep(1)
                    result = 2
                    return True
                else:
                    self.log_info("第一次点到")
                    result = 2
                    return True
            return False

        if self.wait_until(check, time_out=battle_time, settle_time=0, raise_if_not_found=False):
            return result

        self.log_warning("战斗结束超时")
        return 3
    def open_buff(self, selected,close = False):
        """根据 selected（buff 名列表），先 OCR 定位加成文字位置，再检查/点击对应开关。
        不同用户加成数量不同，OCR 自适应。"""
        if not selected:
            return True
        if not self.find_one(["Exploration_AreaBoss", "Exploration_Hero", "Exploration_Soul"], threshold=0.75,
                             box=self.B('bottom')):
            self.log_info("不在探索页面，跳过加成")
            return False

        self.sleep(1)
        if not self.wait_click_feature('Open_Buff', threshold=0.8,
                                       box=self.box_of_screen(0.15, 0.01, 0.47, 0.14),
                                       raise_if_not_found=False, time_out=6):
            self.log_warning("找不到探索 Home_Sign")
            return False


        # 1. 等待加成面板弹出完成再识别（面板有打开动画，点击后立即 OCR 会得到空结果；
        #    下边界取 0.85，覆盖面板底部行（如经验增加50），且不会扫到页面底部导航栏）
        buff_pattern = '|'.join(selected)
        results = self.wait_ocr(
            match=re.compile(buff_pattern),
            box=self.box_of_screen(0.29, 0.18, 0.72, 0.85),
            time_out=5,
        )
        if not results:
            self.log_info("OCR 未检测到任何加成文字")
            self.sleep(1)
            self.click_relative(0.32, 0.07)  # 未找到加成也要关闭面板，避免遮挡后续识别
            return True

        h = self.frame.shape[0]

        for name in selected:
            # 找到这个 buff 的 OCR 结果
            match = next((r for r in results if name in r.name), None)
            if match is None:
                self.log_info(f"屏幕上未找到加成文字: {name}")
                continue

            # 2. 开关状态看行内「剩余时间牌」颜色：黄牌=生效中，红牌=未激活。
            #    牌远大于右侧圆按钮且颜色唯一（红牌rgb≈(190,10,20)、黄牌rgb≈(224,160,0)），
            #    比按钮颜色可靠（按钮颜色与状态无稳定关联，旧方案会误判并把已开启的加成点关）
            rel_y_top = match.y / h
            rel_y_bot = (match.y + match.height) / h
            pill_box = self.box_of_screen(0.575, max(rel_y_top - 0.008, 0.0),
                                          0.70, min(rel_y_bot + 0.008, 1.0))
            red_ratio = self.calculate_color_percentage(
                {"b": (0, 70), "g": (0, 75), "r": (140, 245)}, box=pill_box)
            yellow_ratio = self.calculate_color_percentage(
                {"b": (0, 120), "g": (136, 215), "r": (195, 255)}, box=pill_box)
            self.log_info(f"{name} 时间牌颜色: 黄牌比例={yellow_ratio:.2f} 红牌比例={red_ratio:.2f}")
            is_on = yellow_ratio >= 0.10 and yellow_ratio >= red_ratio

            if is_on:
                self.log_info(f"{name} 加成已开启")
                if close:
                    self.click_relative(0.68, (rel_y_top + rel_y_bot) / 2, after_sleep=0.5)
                    self.log_info(f"{name} 加成已关闭")
                continue
            if red_ratio < 0.10 and yellow_ratio < 0.10:
                # 两种颜色都识别不到（面板动画未完成/遮挡严重），宁可不动也不能误关
                self.log_warning(f"{name} 时间牌颜色无法识别，跳过以免误操作")
                continue

            # 3. 未开启 -> 点击右侧圆按钮开启，点击后复核牌色，失败再点一次
            for attempt in range(2):
                self.click_relative(0.68, (rel_y_top + rel_y_bot) / 2, after_sleep=random.uniform(1.0, 1.6))
                red_after = self.calculate_color_percentage(
                    {"b": (0, 70), "g": (0, 75), "r": (140, 245)}, box=pill_box)
                yellow_after = self.calculate_color_percentage(
                    {"b": (0, 120), "g": (136, 215), "r": (195, 255)}, box=pill_box)
                if yellow_after >= 0.10 and yellow_after >= red_after:
                    self.log_info(f"{name} 加成已开启")
                    break
                if attempt == 0:
                    self.log_info(f"{name} 点击后未检测到开启，重试一次")
        self.sleep(1)
        self.click_relative(0.32, 0.07)
        return True

    def change_auto(self,green,GreenNum=0,):
        def check():
            if self.wait_ocr(
                    match=re.compile('妖术|普攻|自动'),
                    box=self.box_of_screen(0.02, 0.85, 0.99, 1.0),
                    time_out=1
            ):
                self.log_info("自动")
                self.sleep(0.3)
                if GreenNum != 0:
                    x, y = green[GreenNum]
                    self.click_relative(x, y, after_sleep=1)
                    return True
                return True
            elif res := self.ocr( match=re.compile('手动'),
                                  box=self.box_of_screen(0.02, 0.88, 0.08, 0.96)):
                self.click(res[0])
                self.sleep(0.3)
                self.log_info("点击 切换自动")
                if GreenNum != 0:
                    x, y = green[GreenNum]
                    self.click_relative(x, y, after_sleep=1)
                return False
            return False
        if self.wait_until(check, time_out=5, settle_time=0, raise_if_not_found=False):
            return True
    def click_green(self,green,GreenNum=0):
        self.log_info("进入绿标")
        if GreenNum != 0:
            if self.wait_ocr(
                    match=re.compile('妖术|普攻|自动'),
                    box=self.box_of_screen(0.02, 0.85, 0.99, 1.0),
                    time_out=8
            ):
                self.sleep(0.3)
                x, y = green[GreenNum]
                self.log_info(x,y)
                self.click_relative(x, y, after_sleep=1)
                return True
        return False
    def _invite_tabs(self, base_tabs=None, first=None):
        """返回按优先搜索重排后的标签页列表。"""
        if base_tabs is None:
            base_tabs = ["最近", "好友", "跨区", "寮友"]
        tabs = list(base_tabs)
        if first is None:
            first = tabs[0]
        if first in tabs:
            tabs.remove(first)
            tabs.insert(0, first)
        return tabs
    def _invite_one(self, f: str, invite_xy: tuple, confirm_box: tuple,findmode,base_tabs = None) -> bool:
        """邀请单个好友：invite_xy=(x,y) 邀请按钮位置，confirm_box 确认区域。"""
        for attempt in range(3):
            self.click_relative(*invite_xy, after_sleep=1)
            for tab in self._invite_tabs(base_tabs,findmode):
                if self.wait_click_ocr(match=re.compile(tab), box=self.box_of_screen(0.25, 0.09, 0.62, 0.22),
                                       time_out=6, raise_if_not_found=False):
                    if self.ocr_and_click(f, time_out=3, box=self.box_of_screen(0.26, 0.24, 0.74, 0.75)):
                        self.click_relative(0.60, 0.79, after_sleep=1)
                        self.log_info('寻找到一位')
                        if self.wait_click_ocr(match=re.compile(f),
                                               time_out=20,
                                               box=self.box_of_screen(*confirm_box)):
                            return True
            self.log_warning(f"第 {attempt + 1} 次邀请 {f} 失败")
        return False
