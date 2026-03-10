"""
手牌强度评估模块
评估当前手牌在公共牌上的强度（0.0 ~ 1.0）
"""

from itertools import combinations

RANKS = "23456789TJQKA"
SUITS = "shdc"  # spades, hearts, diamonds, clubs

RANK_MAP = {r: i for i, r in enumerate(RANKS)}


def normalize_hand_str(hole_cards: list[str]) -> str:
    """将手牌转为标准表示，如 ['Ah','Kd'] -> 'AKo'"""
    c1, c2 = hole_cards
    r1, r2 = c1[0].upper(), c2[0].upper()
    s1, s2 = c1[1].lower(), c2[1].lower()
    if RANKS.index(r1) < RANKS.index(r2):
        r1, r2 = r2, r1
        s1, s2 = s2, s1
    if r1 == r2:
        return f"{r1}{r2}"
    suited = "s" if s1 == s2 else "o"
    return f"{r1}{r2}{suited}"


def parse_card(card_str: str) -> tuple[int, str]:
    """将字符串牌转换为 (rank_index, suit)，例如 'Ah' -> (12, 'h')"""
    rank = card_str[0].upper()
    suit = card_str[1].lower()
    return RANK_MAP[rank], suit


def evaluate_5cards(cards: list[tuple[int, str]]) -> int:
    """
    评估5张牌的强度，返回数值（越高越好）
    牌型：皇家同花顺=9，同花顺=8，四条=7，葫芦=6，
          同花=5，顺子=4，三条=3，两对=2，一对=1，高牌=0
    """
    ranks = sorted([c[0] for c in cards], reverse=True)
    suits = [c[1] for c in cards]

    is_flush = len(set(suits)) == 1
    is_straight = (ranks[0] - ranks[4] == 4 and len(set(ranks)) == 5)
    # A-2-3-4-5 顺子
    if set(ranks) == {12, 0, 1, 2, 3}:
        is_straight = True
        ranks = [3, 2, 1, 0, -1]

    rank_counts = {}
    for r in ranks:
        rank_counts[r] = rank_counts.get(r, 0) + 1
    counts = sorted(rank_counts.values(), reverse=True)

    if is_flush and is_straight:
        hand_rank = 8
    elif counts[0] == 4:
        hand_rank = 7
    elif counts[0] == 3 and counts[1] == 2:
        hand_rank = 6
    elif is_flush:
        hand_rank = 5
    elif is_straight:
        hand_rank = 4
    elif counts[0] == 3:
        hand_rank = 3
    elif counts[0] == 2 and counts[1] == 2:
        hand_rank = 2
    elif counts[0] == 2:
        hand_rank = 1
    else:
        hand_rank = 0

    # 用于细分同等牌型的 tiebreaker
    tiebreaker = sorted(rank_counts.keys(), key=lambda r: (rank_counts[r], r), reverse=True)
    return (hand_rank, *tiebreaker)


def best_hand(hole_cards: list[str], board: list[str]) -> tuple:
    """从手牌+公共牌中找出最优5张牌组合"""
    all_cards = [parse_card(c) for c in hole_cards + board]
    best = None
    for combo in combinations(all_cards, 5):
        score = evaluate_5cards(list(combo))
        if best is None or score > best:
            best = score
    return best


def hand_strength(hole_cards: list[str], board: list[str]) -> float:
    """
    返回手牌强度 0.0 ~ 1.0
    通过与随机对手对比来估算获胜概率（蒙特卡洛近似）
    """
    if not board:
        return preflop_strength(hole_cards)

    import random
    known = set(hole_cards + board)
    deck = [r + s for r in "23456789TJQKA" for s in "shdc" if r + s not in known]

    wins = 0
    trials = 200
    cards_needed = 5 - len(board)

    for _ in range(trials):
        sample = random.sample(deck, 2 + cards_needed)
        opp_hole = sample[:2]
        extra_board = sample[2:]
        full_board = board + extra_board

        my_score = best_hand(hole_cards, full_board)
        opp_score = best_hand(opp_hole, full_board)

        if my_score > opp_score:
            wins += 1
        elif my_score == opp_score:
            wins += 0.5

    return wins / trials


def preflop_strength(hole_cards: list[str]) -> float:
    """
    Preflop 手牌强度（对战随机一个对手的权益，基于预计算表）
    数据来源：PokerStove 统计，6max 近似值
    """
    # 预计算权益表（vs 1 随机对手）
    EQUITY_TABLE = {
        # 对子
        "AA": 0.852, "KK": 0.824, "QQ": 0.800, "JJ": 0.775, "TT": 0.752,
        "99": 0.722, "88": 0.693, "77": 0.663, "66": 0.633, "55": 0.604,
        "44": 0.578, "33": 0.535, "22": 0.508,
        # 同花
        "AKs": 0.671, "AQs": 0.660, "AJs": 0.655, "ATs": 0.647, "A9s": 0.627,
        "A8s": 0.620, "A7s": 0.613, "A6s": 0.606, "A5s": 0.611, "A4s": 0.604,
        "A3s": 0.598, "A2s": 0.592,
        "KQs": 0.634, "KJs": 0.627, "KTs": 0.621, "K9s": 0.600, "K8s": 0.587,
        "K7s": 0.580, "K6s": 0.573, "K5s": 0.566, "K4s": 0.558, "K3s": 0.551,
        "K2s": 0.544,
        "QJs": 0.607, "QTs": 0.601, "Q9s": 0.581, "Q8s": 0.565, "Q7s": 0.552,
        "Q6s": 0.545, "Q5s": 0.537, "Q4s": 0.529, "Q3s": 0.521, "Q2s": 0.514,
        "JTs": 0.578, "J9s": 0.562, "J8s": 0.547, "J7s": 0.532, "J6s": 0.516,
        "J5s": 0.506, "J4s": 0.498, "J3s": 0.491, "J2s": 0.483,
        "T9s": 0.554, "T8s": 0.539, "T7s": 0.523, "T6s": 0.506, "T5s": 0.491,
        "T4s": 0.482, "T3s": 0.474, "T2s": 0.466,
        "98s": 0.531, "97s": 0.516, "96s": 0.499, "95s": 0.482, "94s": 0.469,
        "93s": 0.460, "92s": 0.452,
        "87s": 0.508, "86s": 0.492, "85s": 0.476, "84s": 0.459, "83s": 0.446,
        "82s": 0.436,
        "76s": 0.484, "75s": 0.470, "74s": 0.452, "73s": 0.436, "72s": 0.424,
        "65s": 0.462, "64s": 0.447, "63s": 0.430, "62s": 0.418,
        "54s": 0.451, "53s": 0.436, "52s": 0.420,
        "43s": 0.427, "42s": 0.411, "32s": 0.403,
        # 非同花
        "AKo": 0.655, "AQo": 0.643, "AJo": 0.638, "ATo": 0.629, "A9o": 0.608,
        "A8o": 0.600, "A7o": 0.592, "A6o": 0.584, "A5o": 0.590, "A4o": 0.582,
        "A3o": 0.575, "A2o": 0.568,
        "KQo": 0.614, "KJo": 0.607, "KTo": 0.600, "K9o": 0.578, "K8o": 0.562,
        "K7o": 0.554, "K6o": 0.546, "K5o": 0.538, "K4o": 0.529, "K3o": 0.521,
        "K2o": 0.513,
        "QJo": 0.584, "QTo": 0.577, "Q9o": 0.556, "Q8o": 0.538, "Q7o": 0.524,
        "Q6o": 0.516, "Q5o": 0.507, "Q4o": 0.498, "Q3o": 0.489, "Q2o": 0.481,
        "JTo": 0.554, "J9o": 0.537, "J8o": 0.521, "J7o": 0.504, "J6o": 0.487,
        "J5o": 0.476, "J4o": 0.466, "J3o": 0.458, "J2o": 0.449,
        "T9o": 0.529, "T8o": 0.512, "T7o": 0.495, "T6o": 0.477, "T5o": 0.460,
        "T4o": 0.450, "T3o": 0.441, "T2o": 0.432,
        "98o": 0.505, "97o": 0.488, "96o": 0.470, "95o": 0.452, "94o": 0.437,
        "93o": 0.427, "92o": 0.418,
        "87o": 0.481, "86o": 0.463, "85o": 0.446, "84o": 0.428, "83o": 0.414,
        "82o": 0.404,
        "76o": 0.456, "75o": 0.440, "74o": 0.421, "73o": 0.404, "72o": 0.391,
        "65o": 0.433, "64o": 0.416, "63o": 0.398, "62o": 0.385,
        "54o": 0.421, "53o": 0.405, "52o": 0.388,
        "43o": 0.396, "42o": 0.379, "32o": 0.370,
    }
    key = normalize_hand_str(hole_cards)
    return EQUITY_TABLE.get(key, 0.50)

