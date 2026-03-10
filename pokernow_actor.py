"""
Pokernow 操作执行模块
根据决策结果点击对应按钮
"""

import asyncio
from playwright.async_api import Page


class PokernowActor:
    def __init__(self, page: Page):
        self.page = page

    async def fold(self):
        """弃牌"""
        try:
            btn = await self.page.query_selector(".fold-button")
            if btn and await btn.is_visible():
                await btn.click()
                print("[行动] 弃牌 (Fold)")
                return True
        except Exception as e:
            print(f"[错误] 弃牌失败: {e}")
        return False

    async def call(self):
        """跟注 / 过牌（check）"""
        try:
            # 先找 check 按钮
            check_btn = await self.page.query_selector(".check-button")
            if check_btn and await check_btn.is_visible():
                await check_btn.click()
                print("[行动] 过牌 (Check)")
                return True

            # 再找 call 按钮
            call_btn = await self.page.query_selector(".call-button")
            if call_btn and await call_btn.is_visible():
                await call_btn.click()
                print("[行动] 跟注 (Call)")
                return True
        except Exception as e:
            print(f"[错误] 跟注失败: {e}")
        return False

    async def raise_bet(self, amount: float):
        """加注 / 下注"""
        try:
            # 点击 raise/bet 按钮打开输入框
            raise_btn = await self.page.query_selector(".raise-button, .bet-button")
            if raise_btn and await raise_btn.is_visible():
                await raise_btn.click()
                await asyncio.sleep(0.3)

                # 找到输入框并填写金额
                input_el = await self.page.query_selector(".raise-amount-input, .bet-amount-input, input[type='number']")
                if input_el:
                    await input_el.triple_click()
                    await input_el.type(str(round(amount, 2)))
                    await asyncio.sleep(0.2)

                    # 确认按钮
                    confirm_btn = await self.page.query_selector(".raise-confirm-button, .bet-confirm-button")
                    if confirm_btn and await confirm_btn.is_visible():
                        await confirm_btn.click()
                        print(f"[行动] 加注/下注 {amount}")
                        return True
        except Exception as e:
            print(f"[错误] 加注失败: {e}")
        return False

    async def execute(self, decision: dict):
        """执行决策"""
        action = decision["action"]
        amount = decision.get("amount", 0)
        reason = decision.get("reason", "")

        print(f"[决策] {action.upper()} | 金额: {amount} | 原因: {reason}")

        if action == "fold":
            return await self.fold()
        elif action == "call":
            return await self.call()
        elif action == "raise":
            if amount > 0:
                return await self.raise_bet(amount)
            else:
                return await self.call()
        return False
