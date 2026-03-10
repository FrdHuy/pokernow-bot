"""
GTO 决策引擎
根据位置、手牌、游戏状态输出最优行动
"""

import json
import os
from hand_evaluator import hand_strength, normalize_hand_str

# 加载 GTO 范围表
_dir = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_dir, "gto_ranges.json")) as f:
    GTO = json.load(f)

POSITIONS = ["UTG", "MP", "HJ", "CO", "BTN", "SB", "BB"]


def normalize_hand(hole_cards: list[str]) -> str:
    return normalize_hand_str(hole_cards)


def is_in_range(hand_str: str, position: str, action: str = "RFI") -> bool:
    """检查手牌是否在指定位置的 GTO 范围内"""
    ranges = GTO["preflop"].get(position, {}).get(action, [])
    return hand_str in ranges


class GameState:
    def __init__(self):
        self.hole_cards: list[str] = []
        self.board: list[str] = []
        self.position: str = "BTN"
        self.pot: float = 0
        self.to_call: float = 0
        self.my_stack: float = 100
        self.street: str = "preflop"   # preflop / flop / turn / river
        self.is_facing_bet: bool = False
        self.num_players: int = 6
        self.already_raised: bool = False
        self.big_blind: float = 1.0

    def __repr__(self):
        return (f"GameState(cards={self.hole_cards}, board={self.board}, "
                f"pos={self.position}, pot={self.pot}, to_call={self.to_call}, "
                f"street={self.street})")


def decide(state: GameState) -> dict:
    """
    主决策函数
    返回 {'action': 'fold'|'call'|'raise', 'amount': float, 'reason': str}
    """
    if state.street == "preflop":
        return _preflop_decision(state)
    else:
        return _postflop_decision(state)


def _preflop_decision(state: GameState) -> dict:
    hand_str = normalize_hand(state.hole_cards)
    pos = state.position
    bb = state.big_blind

    # BB 已投 1BB，to_call 是额外需要跟注的
    pot_odds = state.to_call / (state.pot + state.to_call) if state.to_call > 0 else 0

    if not state.is_facing_bet:
        # 没有人加注 → 判断是否 RFI（首次加注）
        if is_in_range(hand_str, pos, "RFI"):
            raise_size = round(bb * 2.5, 2)
            return {"action": "raise", "amount": raise_size,
                    "reason": f"{hand_str} 在 {pos} RFI 范围内，加注 2.5BB"}
        else:
            return {"action": "fold", "amount": 0,
                    "reason": f"{hand_str} 不在 {pos} RFI 范围内"}

    else:
        # 面对加注 → 3bet 或 call 或 fold
        strength = hand_strength(state.hole_cards, [])

        if strength > 0.80:
            # 超强牌：4bet
            raise_size = round(state.to_call * 3, 2)
            return {"action": "raise", "amount": raise_size,
                    "reason": f"{hand_str} 强度 {strength:.0%}，4bet"}

        elif strength > 0.63:
            # 强牌（AKs/AQs/QQ/JJ 等）：跟注 3bet
            return {"action": "call", "amount": state.to_call,
                    "reason": f"{hand_str} 强度 {strength:.0%}，跟注 3bet"}

        elif strength > 0.55 and pot_odds < 0.28:
            # 中等牌力且赔率优秀时跟注
            return {"action": "call", "amount": state.to_call,
                    "reason": f"{hand_str} 强度 {strength:.0%}，赔率好跟注"}

        else:
            return {"action": "fold", "amount": 0,
                    "reason": f"{hand_str} 强度 {strength:.0%} / 底池赔率 {pot_odds:.0%}，弃牌"}


def _postflop_decision(state: GameState) -> dict:
    cfg = GTO["postflop_strategy"]
    strength = hand_strength(state.hole_cards, state.board)
    pot = state.pot
    to_call = state.to_call

    bet_sizes = {
        "flop": cfg["default_bet_size_flop"],
        "turn": cfg["default_bet_size_turn"],
        "river": cfg["default_bet_size_river"],
    }
    bet_fraction = bet_sizes.get(state.street, 0.6)

    if not state.is_facing_bet:
        # 主动下注
        if strength > 0.70:
            amount = round(pot * bet_fraction, 2)
            return {"action": "raise", "amount": amount,
                    "reason": f"强度 {strength:.0%}，价值下注 {bet_fraction:.0%} 底池"}
        elif strength > 0.50:
            # 中等牌力，混合策略：50% 下注作为保护/半诈唬
            import random
            if random.random() < 0.5:
                amount = round(pot * bet_fraction * 0.75, 2)
                return {"action": "raise", "amount": amount,
                        "reason": f"强度 {strength:.0%}，半诈唬/保护下注"}
            else:
                return {"action": "call", "amount": 0,
                        "reason": f"强度 {strength:.0%}，选择过牌"}
        else:
            # 弱牌：偶尔诈唬
            import random
            if random.random() < 0.25:
                amount = round(pot * bet_fraction, 2)
                return {"action": "raise", "amount": amount,
                        "reason": f"强度 {strength:.0%}，诈唬下注"}
            return {"action": "call", "amount": 0,
                    "reason": f"强度 {strength:.0%}，过牌"}

    else:
        # 面对对手下注
        pot_odds = to_call / (pot + to_call) if to_call > 0 else 0
        required_equity = pot_odds

        if strength > 0.75:
            amount = round((pot + to_call) * 2.5, 2)
            return {"action": "raise", "amount": amount,
                    "reason": f"强度 {strength:.0%}，加注价值"}

        elif strength > required_equity + 0.05:
            return {"action": "call", "amount": to_call,
                    "reason": f"强度 {strength:.0%} > 所需权益 {required_equity:.0%}，跟注"}

        else:
            return {"action": "fold", "amount": 0,
                    "reason": f"强度 {strength:.0%} < 所需权益 {required_equity:.0%}，弃牌"}
