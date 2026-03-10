"""
Pokernow 游戏状态读取模块
通过 Playwright 解析网页 DOM 获取游戏信息
"""

import re
import asyncio
from playwright.async_api import async_playwright, Page


class PokernowReader:
    def __init__(self, page: Page):
        self.page = page

    async def get_hole_cards(self) -> list[str]:
        """读取自己的手牌"""
        try:
            cards = await self.page.query_selector_all(".table-player-cards-wrapper.me .card-container")
            result = []
            for card in cards:
                rank = await card.query_selector(".card-rank")
                suit = await card.query_selector(".card-suit")
                if rank and suit:
                    r = (await rank.inner_text()).strip()
                    s = (await suit.inner_text()).strip()
                    result.append(_normalize_card(r, s))
            return result
        except Exception:
            return []

    async def get_board_cards(self) -> list[str]:
        """读取公共牌"""
        try:
            cards = await self.page.query_selector_all(".board-cards .card-container")
            result = []
            for card in cards:
                rank = await card.query_selector(".card-rank")
                suit = await card.query_selector(".card-suit")
                if rank and suit:
                    r = (await rank.inner_text()).strip()
                    s = (await suit.inner_text()).strip()
                    result.append(_normalize_card(r, s))
            return result
        except Exception:
            return []

    async def get_pot(self) -> float:
        """读取底池大小"""
        try:
            el = await self.page.query_selector(".total-pot-size")
            if el:
                text = await el.inner_text()
                return _parse_chips(text)
        except Exception:
            pass
        return 0.0

    async def get_to_call(self) -> float:
        """读取需要跟注的金额"""
        try:
            el = await self.page.query_selector(".call-button")
            if el:
                text = await el.inner_text()
                m = re.search(r"[\d,.]+", text)
                if m:
                    return float(m.group().replace(",", ""))
        except Exception:
            pass
        return 0.0

    async def get_my_stack(self) -> float:
        """读取自己的筹码"""
        try:
            el = await self.page.query_selector(".table-player.me .table-player-stack")
            if el:
                text = await el.inner_text()
                return _parse_chips(text)
        except Exception:
            pass
        return 100.0

    async def get_my_position(self, num_players: int = 6) -> str:
        """估算自己的位置"""
        try:
            # 查找 dealer button 相对位置
            dealer = await self.page.query_selector(".dealer-button-ctn")
            my_player = await self.page.query_selector(".table-player.me")
            if dealer and my_player:
                dealer_box = await dealer.bounding_box()
                my_box = await my_player.bounding_box()
                # 粗略位置估算：基于屏幕坐标与 dealer 的相对位置
                # 实际部署时需要根据具体 DOM 结构调整
                pass
        except Exception:
            pass
        # 默认返回 BTN（需根据实际 DOM 完善）
        return "BTN"

    async def is_my_turn(self) -> bool:
        """判断是否轮到自己行动"""
        try:
            el = await self.page.query_selector(".action-buttons-wrapper")
            if el:
                visible = await el.is_visible()
                return visible
        except Exception:
            pass
        return False

    async def get_street(self, board: list[str]) -> str:
        """根据公共牌数量判断当前街"""
        n = len(board)
        if n == 0:
            return "preflop"
        elif n == 3:
            return "flop"
        elif n == 4:
            return "turn"
        else:
            return "river"

    async def get_big_blind(self) -> float:
        """读取大盲注大小"""
        try:
            el = await self.page.query_selector(".blind-value")
            if el:
                text = await el.inner_text()
                parts = text.split("/")
                if len(parts) >= 2:
                    return _parse_chips(parts[1])
        except Exception:
            pass
        return 1.0

    async def has_facing_bet(self) -> bool:
        """判断是否面对下注（有 call 按钮且金额 > 0）"""
        to_call = await self.get_to_call()
        return to_call > 0

    async def read_all(self) -> dict:
        """一次性读取所有游戏状态"""
        hole_cards = await self.get_hole_cards()
        board = await self.get_board_cards()
        pot = await self.get_pot()
        to_call = await self.get_to_call()
        my_stack = await self.get_my_stack()
        position = await self.get_my_position()
        is_my_turn = await self.is_my_turn()
        street = await self.get_street(board)
        big_blind = await self.get_big_blind()
        is_facing_bet = await self.has_facing_bet()

        return {
            "hole_cards": hole_cards,
            "board": board,
            "pot": pot,
            "to_call": to_call,
            "my_stack": my_stack,
            "position": position,
            "is_my_turn": is_my_turn,
            "street": street,
            "big_blind": big_blind,
            "is_facing_bet": is_facing_bet,
        }


def _normalize_card(rank: str, suit: str) -> str:
    """将显示文字转换为标准牌表示，例如 ('A', '♠') -> 'As'"""
    rank_map = {
        "10": "T", "J": "J", "Q": "Q", "K": "K", "A": "A",
        **{str(i): str(i) for i in range(2, 10)}
    }
    suit_map = {"♠": "s", "♥": "h", "♦": "d", "♣": "c",
                "s": "s", "h": "h", "d": "d", "c": "c"}
    r = rank_map.get(rank.upper(), rank.upper())
    s = suit_map.get(suit, "s")
    return r + s


def _parse_chips(text: str) -> float:
    """解析筹码数字，例如 'Pot: 12.5' -> 12.5"""
    m = re.search(r"[\d,]+\.?\d*", text)
    if m:
        return float(m.group().replace(",", ""))
    return 0.0
