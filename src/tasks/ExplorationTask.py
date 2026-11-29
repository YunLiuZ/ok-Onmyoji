import re
import random
import time

from src.tasks.BuffBattleTask import BuffBattleTask


class ExplorationTask(BuffBattleTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.name = "战斗-困难二十八"
        self.default_config.update({
            "UserStatus": "队长",
            "Friend 1": "",
            "Friend 2": "",
            "FindMode": "好友",
        })
        self.config_description.update({
            "UserStatus": "队伍角色：队长创建的队伍，队员加入队伍，单人独自挑战。",
            "Friend 1": "邀请几位就填几位，不邀请请不要填写",
            "Lock Team Enable":"困28的锁阵容为自动轮换，在使用之前请务必设置好自动轮换，任务会自动打开",

        })
        self.config_type.update({
            "UserStatus": {
                "type": "drop_down",
                "options": ["队长", "队员", "单人"],
            },
            "FindMode": {
                "type": "drop_down",
                "options": ["好友", "跨区", "寮友"],
            },
        })
    def run(self):
        self.in_home_and_back()
        if self.config["Preset Enable"]:
            self.group, self.team = self._parse_preset(self.config["Preset Team"])
            self.SwitchSoul_by_num(self.group, self.team)

        if self.config["UserStatus"] == "队长":
            if not self.Exploration_page():
                self.log_warning("Exploration_page 失败")
                return False
            if not self.Leader_page():
                self.log_warning("Leader_page 失败")
                return False
            if not self.Invitation():
                self.log_warning("Invitation 失败")
                return False
            if not self.Leader_battle():
                return False
            return True

        elif self.config["UserStatus"] == "单人":
            if not self.Exploration_page():
                self.log_warning("Exploration_page 失败")
                return False
            self.Alone_battle()
            return True

        else:  # 队员
            if not self.wait_click_feature('Home_Explore', threshold=0.7,
                                           box=self.B('Home_Explore'),
                                           raise_if_not_found=False, time_out=6, after_sleep=1):
                self.log_warning("找不到探索 Home_Sign")

            if self.open_buff(self.config.get("Buff Enable", [])):
                self.log_info("open buff")
            else:
                self.log_info("not open buff")

            self.log_info("进入战斗")
            if self.Member_battle():
                return True
            else:
                return False

    def Exploration_page(self):
        self.into_explore()
        if self.open_buff(self.config.get("Buff Enable", [])):
            self.log_info("open buff")
        else:
            self.log_info("not open buff")
        if not (text:=self.ocr_and_click(['二十八'],1,box=self.box_of_screen(0.82, 0.62, 0.92, 0.68))):
            self.log_info(f"OCR: {text}")
            self.log_info('找不到二十八')
        if  (text:=self.ocr_and_click(['困难'],1,box=self.box_of_screen(0.01, 0.25, 0.13, 0.51))):
            return True
        else:
            self.log_info('找不到困难')
            return False

    def Leader_page(self):
        if not (text:=self.ocr_and_click(['组队'],1,box=self.box_of_screen(0.68, 0.79, 0.93, 0.94))):
            self.log_info(f"OCR: {text}")
            self.log_info('找不到组队')


        if text:=self.ocr_and_click(['不公开','仅邀请',],box=self.box_of_screen(0.3457, 0.5653, 0.5074, 0.6243)):
            self.log_info(f"OCR: {text}")
            self.click_relative(0.68,0.80,after_sleep=1)
        if text:=self.ocr_and_click('创建',box=self.box_of_screen(0.45, 0.68, 0.55, 0.74)):#困28创建
            self.log_info(f"OCR: {text}")
            self.click_relative(0.68,0.80,after_sleep=1)
            return True
        else:
            return False
        

    
    def Invitation(self):#完成了 应该从点击挑战开始重新思考
        if text := self.wait_ocr(['协战', '队伍'],
                                  box=self.box_of_screen(0, 0, 0.17, 0.1), time_out=6,):
            self.log_info(f"OCR: {text}")
        if self._invite_one(self.config["Friend 1"], (0.83, 0.34), (0.73, 0.09, 0.94, 0.24),
                            findmode=self.config.get("FindMode"),base_tabs=["好友", "跨区", "寮友"]):
            return True
            
           
    def Leader_battle(self):
        self.log_info("进入leader_battle")
        self.count = 1

        def battle():
            # if self.wait_until(
            #         condition=lambda: self.wait_ocr(match='妖术|普攻', box=self.box_of_screen(0.5, 0.9, 1, 1),
            #                                         time_out=3),
            #         pre_action=lambda: self.wait_click_feature('Exploration_Battle', threshold=0.7,
            #                                                    box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
            #                                                    raise_if_not_found=False, time_out=3, after_sleep=0.5),
            #         raise_if_not_found=False):
            if (self.wait_click_feature('Exploration_Battle', threshold=0.7,
                                        box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
                                        raise_if_not_found=False, time_out=2, after_sleep=0.5)):
                if (self.wait_click_feature('Exploration_Battle', threshold=0.7,
                                            box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
                                            raise_if_not_found=False, time_out=2, after_sleep=0.5)):
                    self.log_info("第一次没点到")
                    self.log_info("进入战斗")
                    if self.count == 1:
                        self.log_info("检测是否为自动")
                        self.change_auto(self.green, self.GreenNum)
                    self.Find_finish(self.BattleTime)
                    self.log_info(
                        f"第 {self.count} 次战斗结束 总共{self.AttackNumber} 第 {self.trigger_count} 次战斗")
                    self.count += 1
                    self.trigger_count += 1
                    self.sleep(3)  # 等等队友
                else:
                    self.log_info("第一次点到")
                    self.log_info("进入战斗")
                    if self.count == 1:
                        self.log_info("检测是否为自动")
                        self.change_auto(self.green, self.GreenNum)
                    self.Find_finish(self.BattleTime)
                    self.log_info(
                        f"第 {self.count} 次战斗结束 总共{self.AttackNumber} 第 {self.trigger_count} 次战斗")
                    self.count += 1
                    self.trigger_count += 1
                    self.sleep(3)  # 等等队友
            else:
                self._swipe(0.82, 0.45, 0.28, 0.45, 0.5)  # 大距离滑动找怪
                self.sleep(random.uniform(0.4, 0.8))
                self.log_info("移动")
        def final_battle():
            if self.wait_click_feature('Exploration_Final_Battle', threshold=0.9,
                                    box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
                                    raise_if_not_found=False, time_out=3, after_sleep=2):
                res = self.Find_finish(self.BattleTime)
                if res == 2:
                    self.log_warning("战斗失败！！")
                    return False
                elif res == 3:
                    self.log_warning("战斗超时！！")
                    return False
                self.log_info(f"第 {self.count} 次战斗结束 总共{self.AttackNumber} 第 {self.trigger_count} 次战斗")
                self.log_info("最后一次战斗结束")
                self.count+=1
                self.trigger_count+=1
                self.sleep(random.uniform(1.2, 2.2))  # 等战斗结算窗口关闭
                # Boss 战后统一等待：交替扫描小纸人宝箱（模板识别）与落地页特征（探索/二十八），
                # 谁先出现处理谁，互不阻塞；宝箱全部领取后场景自动退出，交给外层导航
                chest_count = 0
                deadline = time.time() + 8
                while time.time() < deadline and chest_count < 4:
                    chest = self.find_one('Exploration_Finish_Treasure', threshold=0.7,
                                          box=self.box_of_screen(0.16, 0.22, 1.0, 0.88))
                    if chest:
                        chest_count += 1
                        self.log_info(f"点击小纸人清扫奖励（第 {chest_count} 个）")
                        self.click(chest, after_sleep=random.uniform(0.8, 1.4))
                        continue
                    if self.ocr(match=re.compile('探索|二十八'),
                                box=self.box_of_screen(0.68, 0.62, 0.93, 0.94)):
                        break
                    self.sleep(0.4)
                return True
            else:
                return False

        while self.count <= self.AttackNumber:
            if self.wait_ocr(match=re.compile(self.config["Friend 1"]),
                             time_out=30,
                             raise_if_not_found=False,
                             box=self.box_of_screen(0.73, 0.09, 0.94, 0.24)):
                self.sleep(1)
                self.log_info("队友进入战斗")
                self.click_relative(0.95,0.90,after_sleep=0.5)
                self.log_info("点击挑战进入battle")
            if self.wait_ocr(match=re.compile('轮换'),
                            box=self.box_of_screen(0.09, 0.9, 0.2, 0.97), time_out=10):
                self.sleep(1)
                self.log_info("进入战斗页面")
            if self.count == 1:
                if self.calculate_color_percentage({"b": (200, 255), "g": (200, 255), "r": (200, 255)}, 
                                                box=self.box_of_screen(0.09, 0.92, 0.11, 0.95)) > 0.2:
                    self.log_info("自动轮换已经开启")
                else:
                    self.click_relative(0.1,0.93,after_sleep=0.5)
                    self.log_info("打开自动轮换")
            for _ in range(2):
                battle()
            if not self.wait_until(
            final_battle,
            time_out=600, settle_time=0,
            pre_action=battle,
            raise_if_not_found=False,
            ):
                return False

            if self.wait_click_feature('Back', threshold=0.7,
                                                box=self.B('Back'),
                                                raise_if_not_found=False, time_out=4, after_sleep=1):
                self.log_info("找到Back")
                self.ocr_and_click("确认", 1, box=self.box_of_screen(0.53, 0.5, 0.68, 0.62))
            else:
                self.log_warning("找不到Back")

            if self.count <= self.AttackNumber:
                if self.ocr_and_click(["邀请","继续"],box=self.box_of_screen(0.34, 0.39, 0.67, 0.66)):
                    self.ocr_and_click("确定",box=self.box_of_screen(0.34, 0.39, 0.67, 0.66))
                else:
                    break
        if self.ocr_and_click("取消",box=self.box_of_screen(0.33, 0.55, 0.48, 0.66)):
            self.Back_Home()
            return True
        else:
            return False

    def Member_battle(self):

        def battle():
            self.log_info("进入battle")
            res = self.Find_finish(self.BattleTime)
            if res == 1:
                self.log_info(
                    f"第 {self.count} 次战斗结束 总共{self.AttackNumber} 第 {self.trigger_count} 次战斗")
                self.count += 1
                self.trigger_count += 1
                return True
            elif res == 2:
                self.log_warning("战斗失败！！")
                return False
            elif res == 3:
                self.log_warning("战斗超时！！")
                return False
        def final_battle():
            if self.wait_click_feature('Exploration_Final_Battle', threshold=0.9,
                                       box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
                                       raise_if_not_found=False, time_out=3, after_sleep=2):
                self.log_info("找到了")
                res = self.Find_finish(self.BattleTime)
                if res == 2:
                    self.log_warning("战斗失败！！")
                    return False
                elif res == 3:
                    self.log_warning("战斗超时！！")
                    return False
                self.log_info(f"第 {self.count} 次战斗结束 总共{self.AttackNumber} 第 {self.trigger_count} 次战斗")
                self.log_info("最后一次战斗结束")
                self.count+=1
                self.trigger_count+=1
                self.sleep(random.uniform(1.2, 2.2))  # 等战斗结算窗口关闭
                # Boss 战后统一等待：交替扫描小纸人宝箱（模板识别）与落地页特征（探索/二十八），
                # 谁先出现处理谁，互不阻塞；宝箱全部领取后场景自动退出，交给外层导航
                chest_count = 0
                deadline = time.time() + 8
                while time.time() < deadline and chest_count < 4:
                    chest = self.find_one('Exploration_Finish_Treasure', threshold=0.7,
                                          box=self.box_of_screen(0.16, 0.22, 1.0, 0.88))
                    if chest:
                        chest_count += 1
                        self.log_info(f"点击小纸人清扫奖励（第 {chest_count} 个）")
                        self.click(chest, after_sleep=random.uniform(0.8, 1.4))
                        continue
                    if self.ocr(match=re.compile('探索|二十八'),
                                box=self.box_of_screen(0.68, 0.62, 0.93, 0.94)):
                        break
                    self.sleep(0.4)
                return True
            else:
                self.log_info("mei找到了")
                return False
            # if self.wait_feature('Exploration_Finish_Treasure', threshold=0.7,
            #                      box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
            #                      raise_if_not_found=False, time_out=3, ):

            # elif self.wait_feature('Exploration_Finish_Treasure', threshold=0.7,
            #                         box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),time_out=6,):
            #     if not self.wait_click_feature('Back', threshold=0.7,
            #                                    box=self.B('Back'),
            #                                    raise_if_not_found=False, time_out=5, after_sleep=1):
            #         self.log_warning("找不到Back")
            #         return False
            #     self.ocr_and_click("确认", 1, box=self.box_of_screen(0.53, 0.5, 0.68, 0.62))
            #     return True
            # elif self.In_Home():
            #     return True
            # else:
            #     return False
        self.count = 1
        while self.count <= self.AttackNumber:
            self.log_info("等待邀请")
            if self.wait_click_feature('Invitation_Confirm', threshold=0.7,
                                       box=self.B('Invitation_Confirm'),
                                       raise_if_not_found=False, time_out=300, after_sleep=1):
                self.log_info("进入组队页面")
                if self.wait_ocr(match=re.compile('轮换'),
                                 box=self.box_of_screen(0.09, 0.9, 0.2, 0.97), time_out=30):
                    self.log_info("进入战斗页面")
                if self.count == 1:
                    if self.calculate_color_percentage({"b": (200, 255), "g": (200, 255), "r": (200, 255)},
                                                       box=self.box_of_screen(0.09, 0.92, 0.11, 0.95)) > 0.2:
                        self.log_info("自动轮换已经开启")
                    else:
                        self.click_relative(0.1, 0.93, after_sleep=0.5)
                        self.log_info("打开自动轮换")

                for _ in range(2):
                    if not battle():
                        return False
                if not self.wait_until(final_battle,
                                    time_out=600, settle_time=0,
                                    pre_action=battle,
                                    raise_if_not_found=False,
                                    ):
                    return False
                if self.wait_click_feature('Back', threshold=0.7,
                                           box=self.B('Back'),
                                           raise_if_not_found=False, time_out=4, after_sleep=1):
                    self.log_info("找到Back")
                    self.wait_click_ocr(match=re.compile("确认"),
                                        time_out=3,
                                        box=self.box_of_screen(0.53, 0.5, 0.68, 0.62),
                                        raise_if_not_found=False,)
                else:
                    self.log_warning("找不到Back")
            else:
                self.log_warning("等待邀请超时")
                return False
        if self.Back_Home():
            return True
        else:
            return False

    def Alone_battle(self):
        #当没有发现任何宝物的时候 直接就返回到探索页面 发现宝物也是回到探索页面

        self.log_info("进入leader_battle")
        self.count = 1

        def battle():
            # if self.wait_until(
            #         condition=lambda: self.wait_ocr(match='妖术|普攻', box=self.box_of_screen(0.5, 0.9, 1, 1),
            #                                         time_out=3),
            #         pre_action=lambda: self.wait_click_feature('Exploration_Battle', threshold=0.7,
            #                                                    box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
            #                                                    raise_if_not_found=False, time_out=3, after_sleep=0.5),
            #         raise_if_not_found=False):
            if (self.wait_click_feature('Exploration_Battle', threshold=0.7,
                                        box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
                                        raise_if_not_found=False, time_out=2, after_sleep=0.5)):
                if (self.wait_click_feature('Exploration_Battle', threshold=0.7,
                                            box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
                                            raise_if_not_found=False, time_out=2, after_sleep=0.5)):
                    self.log_info("第一次没点到")
                    self.log_info("进入战斗")
                    if self.count == 1:
                        self.log_info("检测是否为自动")
                        self.change_auto(self.green,self.GreenNum)
                    self.Find_finish(self.BattleTime)
                    self.log_info(
                        f"第 {self.count} 次战斗结束 总共{self.AttackNumber} 第 {self.trigger_count} 次战斗")
                    self.count += 1
                    self.trigger_count += 1
                    self.sleep(random.uniform(0.8, 1.6))  # 战后随机停顿
                else:
                    self.log_info("第一次点到")
                    self.log_info("进入战斗")
                    if self.count == 1:
                        self.log_info("检测是否为自动")
                        self.change_auto(self.green,self.GreenNum)
                    self.Find_finish(self.BattleTime)
                    self.log_info(
                        f"第 {self.count} 次战斗结束 总共{self.AttackNumber} 第 {self.trigger_count} 次战斗")
                    self.count += 1
                    self.trigger_count += 1
                    self.sleep(random.uniform(0.8, 1.6))  # 战后随机停顿
            else:
                self._swipe(0.82, 0.45, 0.28, 0.45, 0.5)  # 大距离滑动找怪
                self.sleep(random.uniform(0.4, 0.8))
                self.log_info("移动")

        def final_battle():
            if self.wait_click_feature('Exploration_Final_Battle', threshold=0.7,
                                       box=self.box_of_screen(0.16, 0.22, 1.0, 0.88),
                                       raise_if_not_found=False, time_out=3, after_sleep=2):
                self.Find_finish(self.BattleTime)
                self.log_info(
                    f"第 {self.count} 次战斗结束 总共{self.AttackNumber} 第 {self.trigger_count} 次战斗")
                self.log_info("最后一次战斗结束")
                self.count += 1
                self.trigger_count += 1
                self.sleep(random.uniform(1.2, 2.2))  # 等战斗结算窗口关闭
                # Boss 战后统一等待：交替扫描小纸人宝箱（模板识别）与落地页特征（探索/二十八），
                # 谁先出现处理谁，互不阻塞；宝箱全部领取后场景自动退出，交给外层导航
                chest_count = 0
                deadline = time.time() + 8
                while time.time() < deadline and chest_count < 4:
                    chest = self.find_one('Exploration_Finish_Treasure', threshold=0.7,
                                          box=self.box_of_screen(0.16, 0.22, 1.0, 0.88))
                    if chest:
                        chest_count += 1
                        self.log_info(f"点击小纸人清扫奖励（第 {chest_count} 个）")
                        self.click(chest, after_sleep=random.uniform(0.8, 1.4))
                        continue
                    if self.ocr(match=re.compile('探索|二十八'),
                                box=self.box_of_screen(0.68, 0.62, 0.93, 0.94)):
                        break
                    self.sleep(0.4)
                return True
            else:
                return False

        while self.count <= self.AttackNumber:
            self.sleep(random.uniform(0.8, 1.4))
            # 场景自动退出后可能停在章节详情页（右下角「探索」）或探索大地图（右侧「第二十八章」），
            # 一次合并匹配避免在落错页面上空等超时（大地图没有「探索」按钮，旧逻辑会白等6秒）
            hit = self.wait_ocr(match=re.compile('探索|二十八'), time_out=6,
                                box=self.box_of_screen(0.68, 0.62, 0.93, 0.94),
                                raise_if_not_found=False)
            # 详情页左上角也有「第二十八章」标题（不在搜索框内），保险起见仍显式优先右下角「探索」
            target = next((b for b in hit if '探索' in b.name), hit[0] if hit else None)
            if target is not None and '二十八' in target.name:
                self.log_info('回到探索页面 困二十八')
                self.click_box(target, after_sleep=1)
                if self.wait_click_ocr(match=re.compile("探索"), time_out=6,
                                       box=self.box_of_screen(0.68, 0.79, 0.93, 0.94)):
                    self.log_info('点击探索')
            elif target is not None:
                self.log_info('点击探索')
                self.click_box(target, after_sleep=0.5)
            elif self.Back_Home():
                self.Exploration_page()
            else:
                return False

            if self.wait_ocr(match=re.compile('轮换'),
                             box=self.box_of_screen(0.09, 0.9, 0.2, 0.97), time_out=10):
                self.sleep(1)
                self.log_info("进入战斗页面")
                self._claim_explore_chest()
            if self.count == 1:
                if self.calculate_color_percentage({"b": (200, 255), "g": (200, 255), "r": (200, 255)},
                                                   box=self.box_of_screen(0.09, 0.92, 0.11, 0.95)) > 0.2:
                    self.log_info("自动轮换已经开启")
                else:
                    self.click_relative(0.1, 0.93, after_sleep=0.5)
                    self.log_info("打开自动轮换")
            for _ in range(3):
                battle()
            if not self.wait_until(
                    final_battle,
                    time_out=600, settle_time=0,
                    pre_action=battle,
                    raise_if_not_found=False,
            ):
                return False
            # Boss 战后领取完小纸人奖励，场景会自动退出，无需手动点击左上角关闭

        if self.ocr_and_click("取消", box=self.box_of_screen(0.33, 0.55, 0.48, 0.66)):
            self.Back_Home()
            return True
        else:
            return False

    def _claim_explore_chest(self):
        """领取左下角「宝箱」入口的探索宝箱（章节场景/章节详情/世界地图入口均可领）。
        图标上的倒计时是剩余可领时间，到 0 过期消失，所以图标在即可点击领取，
        点击后自动领取并弹出奖励页面，需要关闭。"""
        results = self.wait_ocr(match=re.compile('宝箱'), box=self.box_of_screen(0.0, 0.60, 0.30, 1.0),
                                time_out=1, raise_if_not_found=False)
        if not results:
            return False
        r = results[0]
        h, w = self.frame.shape[:2]
        self.log_info("探索宝箱可领取，点击")
        self.click_relative((r.x + r.width / 2) / w, max((r.y - int(r.height * 3.0)) / h, 0.02), after_sleep=1.2)
        # 关闭奖励页面：一次合并匹配领奖按钮（最多等1.5s，避免逐词轮询拖长）；
        # 没有按钮则点一次屏幕中央收尾（领取后的页面点击任意处关闭）
        btn = self.wait_ocr(match=re.compile("开心收下|确定|领取"), box=self.box_of_screen(0.30, 0.35, 0.70, 0.88),
                            time_out=1.5, raise_if_not_found=False)
        if btn:
            self.click_box(btn[0], after_sleep=0.5)
            self.log_info("点击领奖按钮关闭宝箱奖励页面")
        else:
            self.click_relative(0.5, 0.5, after_sleep=0.4)
            self.log_info("点击屏幕中央关闭宝箱奖励页面")
        return True



        