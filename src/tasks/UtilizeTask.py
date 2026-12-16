import re
from src.tasks.BaseOmjTask import BaseOmjTask


class UtilizeTask(BaseOmjTask):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "日常-寄养"

        self.default_config.update({
            "KekkaiActivation": False,
            "KekkaiUtilize": False,
            "Card Rule": "太鼓",
            "UtilizeConfig": "好友优先",
            "UtilizeRule": "太鼓优先",
            "UtilizeTarget":"只检测太鼓",
        })
        self.config_description.update({
            "UtilizeConfig": "优先搜索好友寄养还是跨区寄养。",
            "UtilizeRule": "优先选择哪一种结界卡。",
            "UtilizeTarget": "搜索时检测哪些结界卡。",
        })
        self.config_type.update({
            "UtilizeConfig": {
                "type": "drop_down",
                "options": ["好友优先", "跨区优先"],
            },
            "UtilizeRule": {
                "type": "drop_down",
                "options": ["斗鱼优先", "太鼓优先"],
            },
            "UtilizeTarget": {
                "type": "drop_down",
                "options": ["都检测", "只检测斗鱼", "只检测太鼓"],
            },
            "Card Rule": {
                "type": "drop_down",
                "options": ["太鼓", "斗鱼"],
            },
        })

        # 保存结界卡到期时间，供定时任务使用
        self.kekkai_expire_time = None  # 格式: "HH:MM:SS"

    def run(self):
        if self.in_home_and_back():
            self.Utilize_page()
            if self.config.get("KekkaiActivation"):
                self.KekkaiActivation()

            if self.config.get("KekkaiUtilize"):
                self.KekkaiUtilize()
        self.Back_Home()
            

    def _extract_kekkai_time(self, ocr_results):
        """从 OCR 结果中提取结界卡剩余时间并保存。"""
        for r in ocr_results:
            m = re.search(r'\d{2}:\d{2}:\d{2}', r.name)
            if m:
                self.kekkai_expire_time = m.group()
                self.log_info(f"寄养剩余时间: {self.kekkai_expire_time}")
                return
        self.log_warning("未能从 OCR 结果中提取到时间")


    def Utilize_page(self):
        if not self.wait_click_feature('YinYang_Lodge', threshold=0.7,
                                        box=self.B('YinYang_Lodge'),
                                        raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_warning("找不到YinYang_Lodge")
        self.info_set("步骤", "进入YinYang_Lodge")

        if not self.wait_click_feature('Utilize_Kekkai', threshold=0.7,
                                        box=self.box_of_screen(0.82, 0.84, 0.9, 0.99),
                                        raise_if_not_found=False, time_out=6, after_sleep=1):
            if not (text := self.ocr_and_click(['结界'],
                                  box=self.box_of_screen(0.66, 0.84, 1, 1), time_out=6)):
                
                self.log_warning("找不到Utilize_Kekkai")
            else:
                self.log_info(f"OCR: {text}")
        self.info_set("步骤", "进入Utilize_Kekkai")

        
        self.sleep(1)

        # 这一段 需要识别一个结界卡是否 已经用完了
        

    def KekkaiActivation(self):
        if not self.wait_feature('Kekkai_Activation', threshold=0.7,
                                        box=self.box_of_screen(0.67, 0.36, 0.75, 0.59),
                                        raise_if_not_found=False, time_out=6):
            self.log_warning("找不到Kekkai_Activation")
            return False
        self.log_info("进入结界")
        self.sleep(0.5)
        self.click_relative(0.72, 0.27)
        self.log_info("收取奖励")
        if not self.wait_click_feature('Kekkai_Activation', threshold=0.7,
                                       box=self.box_of_screen(0.67, 0.36, 0.75, 0.59),
                                       raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_warning("没有进入挂卡")
        if not self.wait_ocr(match=re.compile("结界"),
                         time_out=6,
                         box=self.box_of_screen(0.45, 0.05, 0.56, 0.13),
                         raise_if_not_found=False,
                         ):
            self.log_warning("没有进入挂卡页面")
        self.sleep(0.5)
        if self.ocr(match=re.compile("位置"), box=self.box_of_screen(0.45, 0.84, 0.64, 0.94)):
            self.log_info("结界卡还在")
            if text := self.ocr(box=self.box_of_screen(0.63, 0.36, 0.8, 0.41)):
                # 从 OCR 结果中提取时间 (HH:MM:SS)
                self._extract_kekkai_time(text)
            return self._close_activation_page()

        if not self.wait_click_ocr(match=re.compile("升序"),
                         time_out=2,
                         box=self.box_of_screen(0.13, 0.12, 0.42, 0.22),
                         raise_if_not_found=False,):
            self.log_info("降序")
        if self.wait_click_ocr(match=re.compile("全部"),
                                   time_out=2,
                                   box=self.box_of_screen(0.13, 0.12, 0.42, 0.22),
                                   raise_if_not_found=False, ):
            self.wait_click_ocr(match=re.compile(self.config["Card Rule"]),
                                time_out=3,
                                box=self.box_of_screen(0.28, 0.21, 0.41, 0.61),
                                raise_if_not_found=False, )
            self.sleep(1)
            self.click_relative(0.26, 0.32)
            self.sleep(1)
            # rgb(221,199,136) → BGR(136,199,221) ±20
            if res := self.ocr(match="结界寄养", box=self.box_of_screen(0.44, 0.7, 0.54, 0.78)):
                self.log_info(f"OCR result: {res}")
                self.log_info(f"找到{res}")
                self.sleep(1)
                self.click_relative(0.84,0.84,after_sleep=1)
                if self.ocr_and_click("确定",box=self.box_of_screen(0.51, 0.53, 0.67, 0.67),time_out=6):
                    self.log_info(f"确定")
                    self.sleep(0.5)
            else:
                self.log_info("该卡没有上四星")
        else:
            self.log_warning("找不到结界寄养")
            self._close_activation_page()
            return False
        return self._close_activation_page()

    def _close_activation_page(self):
        if not self.wait_click_feature('Cancel_Old', threshold=0.7,
                                       box=self.box_of_screen(0.89, 0.11, 0.95, 0.21),
                                       raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_warning("找不到Cancel_Old")
            return False
        self.info_set("步骤", "回到结界")
        return True

    def KekkaiUtilize(self):
        if not self.wait_click_feature('Kekkai_Utilize', threshold=0.7,
                                       box=self.box_of_screen(0.43, 0.36, 0.53, 0.6),
                                       raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_warning("没有进入寄养")
            return False

        if self.ocr_and_click(['智能', '放入'], 2,
                              box=self.box_of_screen(0.89, 0.69, 0.94, 0.78), time_out=3):
            self.sleep(1)
            self.log_info("式神经验已满 切换式神")
        if not self.wait_click_feature('Utilize_Select', threshold=0.8,
                                       box=self.box_of_screen(0.87, 0.04, 0.98, 0.24),
                                       raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_info("未找到寄养入口，返回")
            self.click_rect_random((0.02, 0.04, 0.05, 0.09))
            return False

        tabs = ['好友', '跨区']
        if self.config.get("UtilizeConfig") == "跨区优先":
            tabs.reverse()
        tab_box = self.box_of_screen(0.17, 0.15, 0.35, 0.22)
        features = self._utilize_features()
        priority = {name: i for i, name in enumerate(features)}
        max_swipes = 4

        for tab in tabs:
            if not self.ocr_and_click(tab, box=tab_box):
                self.log_warning(f"未找到{tab}标签")
                continue

            # 首屏先查一次，每次翻页后再查一次。
            for page in range(max_swipes + 1):
                if page:
                    self._swipe(0.45, 0.82, 0.45, 0.24, 1)
                self.sleep(1)
                self.info_set("步骤", f"{tab}寄养搜索 第{page + 1}屏")
                cards = self.find_feature(features, threshold=0.8, box=self.B('DKekkaiUtilize_Box'))
                for card in sorted(cards, key=lambda b: priority.get(b.name, 99)):
                    self.click(card, after_sleep=1)
                    self.info_set("步骤", f"找到 {card.name}")
                    if self._try_utilize_card():
                        return True
                    # 只有确认仍在列表时，才能继续使用当前屏的卡片坐标。
                    if not self.wait_ocr(match=re.compile('好友|跨区'), box=tab_box, time_out=2):
                        self.log_warning("无法确认寄养列表，停止搜索")
                        return False
            self.log_warning(f"{tab}标签下未找到可寄养的好友")
        return False

    def _utilize_features(self):
        """按配置筛选卡种，同一卡种优先六星。"""
        douyu = ['Douyu_6', 'Douyu']
        kaiko = ['Shop_Kaiko_6', 'Shop_Kaiko']
        target = self.config.get("UtilizeTarget", "只检测太鼓")
        if target == "只检测斗鱼":
            return douyu
        if target == "只检测太鼓":
            return kaiko
        if self.config.get("UtilizeRule") == "斗鱼优先":
            return douyu + kaiko
        return kaiko + douyu

    def _try_utilize_card(self):
        if not self.ocr_and_click(['进入', '结界'], box=self.box_of_screen(0.61, 0.74, 0.76, 0.82)):
            self.log_info("未找到进入结界按钮")
            return False
        if not self.wait_ocr(match=re.compile('式神'), box=self.box_of_screen(0, 0, 0.2, 0.2),
                             time_out=6):
            self.log_warning("没有进入寄养页面")
            return False

        self.sleep(2)
        self.click_relative(0.16, 0.8)
        if not self.ocr_and_click('确定', 1, box=self.box_of_screen(0.51, 0.7, 0.64, 0.81)):
            self.log_warning("未找到寄养确定按钮")
            return False

        self.log_info("已确认寄养")
        self.click_relative(0.04, 0.07, after_sleep=0.5)
        if self.wait_click_feature('Back', threshold=0.7, box=self.B('Back'),
                                   raise_if_not_found=False, time_out=6, after_sleep=1):
            self.info_set("步骤", "返回自己的结界")
        else:
            self.log_warning("找不到返回按钮")
        return True
