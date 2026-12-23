"""
BaseLevelLogic — 所有關卡專屬邏輯的基底類別 (code/base_level.py)
日後新增關卡（例如 code/LV11/logic.py）時，只需繼承此類別並覆寫需要的生命週期方法即可：
- setup(app): 進入該關卡時初始化專屬機關 / 生物
- on_tick(app): 每個遊戲主迴圈 tick 執行該關卡的動態更新
- on_boss_damaged(app, hit): 魔王關卡每次受擊時的階段變化
"""


class BaseLevelLogic:
    level_id = 0
    name = "BASE"

    def setup(self, app):
        """進入關卡時呼叫，初始化該關卡專屬機關與生物。"""

    def on_tick(self, app):
        """每個遊戲 tick 呼叫，更新該關卡的動態機關與生物。"""

    def on_boss_damaged(self, app, hit):
        """魔王受擊時呼叫（僅魔王關卡使用）。"""
