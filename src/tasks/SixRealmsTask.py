from src.tasks.BaseBattleTask import BaseBattleTask


class SixRealmsTask(BaseBattleTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "周常-六道之门"
        self.description = "支持使用四柔风队伍通关的六道椒图本，"
        self.default_config.update({
            "Team_1":"1,1",
            "Team_2":"2,1",
        })
        self.config_description.update({
            "Team_1":"1,1",
            "Team_2":"2,1",
        })

    def run(self):
        self.in_home_and_back()
        if self.config["Preset Enable"]:
            self.group, self.team = self._parse_preset(self.config["Team_1"])
            if self.SwitchSoul_by_num(self.group, self.team) is False:
                return False
        return self.sixrealms_page()

    def sixrealms_page(self):
        if self.into_explore() is False:
            return False
        self.sleep(1)
        if not self.wait_click_feature(['Exploration_Six', 'Exploration_Six_2'],
                                       threshold=0.7, box=self.B('bottom'),
                                       raise_if_not_found=False, time_out=6, after_sleep=1):
            self.log_warning("找不到六道之门入口")
            return False
        self.log_info("探索六道之门")

        realm_box = self.box_of_screen(0.24, 0.16, 0.38, 0.52)
        labels = self.wait_ocr(match=["月之海", "更替", "替换"], box=realm_box, time_out=6)
        if not labels:
            self.log_warning("找不到月之海或更替按钮")
            return False

        moon = next((label for label in labels if label.name == "月之海"), None)
        if moon:

            self.click_rect_random((0.27, 0.22, 0.3, 0.39))
        else:
            self.click(labels[0], after_sleep=1)
            if self.wait_ocr(match="月之海", box=self.box_of_screen(0.3, 0.13, 0.68, 0.88),
                                       time_out=6,):
                self.click_rect_random((0.47, 0.22, 0.52, 0.29))
            else:
                self.log_warning("副本列表中找不到月之海")
                return False
            if not self.wait_click_ocr(match="月之海", box=realm_box, time_out=6, after_sleep=1):
                self.log_warning("切换后找不到月之海入口")
                return False
        return True
    def sixrealms_battle(self):
        if self.wait_ocr(match="月之海", box=self.box_of_screen(0.05, 0.02, 0.18, 0.11),
                         time_out=6, ):
            self.sleep(1)
            self.click_rect_random((0.89, 0.81, 0.94, 0.93))
        else:
            self.log_warning("找不到月之海开启按钮")

