"""
快速测试 GTO 引擎（不需要浏览器）
"""

from gto_engine import GameState, decide

def test(label, hole, board, position, pot, to_call, street, facing_bet, bb=1.0):
    state = GameState()
    state.hole_cards = hole
    state.board = board
    state.position = position
    state.pot = pot
    state.to_call = to_call
    state.street = street
    state.is_facing_bet = facing_bet
    state.big_blind = bb

    decision = decide(state)
    print(f"\n[{label}]")
    print(f"  手牌: {hole}  公共牌: {board}  位置: {position}")
    print(f"  决策: {decision['action'].upper()}  金额: {decision['amount']}")
    print(f"  原因: {decision['reason']}")

if __name__ == "__main__":
    print("=" * 50)
    print("GTO 决策引擎测试")
    print("=" * 50)

    test("AA BTN RFI", ["As","Ah"], [], "BTN", 1.5, 0, "preflop", False)
    test("72o UTG RFI", ["7h","2d"], [], "UTG", 1.5, 0, "preflop", False)
    test("AKs vs 3bet", ["As","Ks"], [], "BTN", 7.0, 9.0, "preflop", True)
    test("KK flop 价值", ["Kh","Kd"], ["2s","7c","Jh"], "BTN", 20.0, 0, "flop", False)
    test("弱牌 river 面对下注", ["3h","5d"], ["As","Kc","Qh","9d","2s"], "BTN", 30.0, 15.0, "river", True)
    test("同花顺听牌 turn", ["9h","8h"], ["7h","6h","2c"], "BTN", 15.0, 0, "turn", False)
