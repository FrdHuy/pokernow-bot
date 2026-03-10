"""
Pokernow GTO Bot 主程序
用法：python bot.py <房间URL>
"""

import asyncio
import sys
from playwright.async_api import async_playwright

from pokernow_reader import PokernowReader
from pokernow_actor import PokernowActor
from gto_engine import GameState, decide

POLL_INTERVAL = 1.5  # 每隔多少秒检查一次是否轮到自己


async def run(room_url: str):
    async with async_playwright() as pw:
        # 使用有界面的浏览器（方便调试）
        browser = await pw.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        print(f"[启动] 打开房间: {room_url}")
        await page.goto(room_url, timeout=30000)

        # 等待用户手动输入名字、加入游戏等
        print("[等待] 请在浏览器中输入名字并加入游戏，然后按 Enter 继续...")
        input()

        reader = PokernowReader(page)
        actor = PokernowActor(page)

        print("[运行] Bot 开始监控牌局...")
        last_action_board = None  # 防止同一局重复行动

        while True:
            try:
                is_my_turn = await reader.is_my_turn()

                if is_my_turn:
                    data = await reader.read_all()

                    # 防止重复行动（同一局同一街）
                    action_key = (tuple(data["hole_cards"]), tuple(data["board"]))
                    if action_key == last_action_board:
                        await asyncio.sleep(POLL_INTERVAL)
                        continue

                    print(f"\n[状态] {data}")

                    if not data["hole_cards"]:
                        print("[跳过] 未读取到手牌")
                        await asyncio.sleep(POLL_INTERVAL)
                        continue

                    # 构建游戏状态
                    state = GameState()
                    state.hole_cards = data["hole_cards"]
                    state.board = data["board"]
                    state.pot = data["pot"]
                    state.to_call = data["to_call"]
                    state.my_stack = data["my_stack"]
                    state.position = data["position"]
                    state.street = data["street"]
                    state.big_blind = data["big_blind"]
                    state.is_facing_bet = data["is_facing_bet"]

                    # GTO 决策
                    decision = decide(state)

                    # 随机延迟（模拟人工思考）
                    import random
                    delay = random.uniform(1.5, 4.0)
                    print(f"[思考] 等待 {delay:.1f} 秒...")
                    await asyncio.sleep(delay)

                    # 执行行动
                    success = await actor.execute(decision)
                    if success:
                        last_action_board = action_key

                await asyncio.sleep(POLL_INTERVAL)

            except KeyboardInterrupt:
                print("\n[停止] 用户中断，退出 Bot")
                break
            except Exception as e:
                print(f"[错误] {e}")
                await asyncio.sleep(POLL_INTERVAL)

        await browser.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python bot.py <Pokernow房间URL>")
        print("示例: python bot.py https://www.pokernow.club/games/xxxxx")
        sys.exit(1)

    url = sys.argv[1]
    asyncio.run(run(url))
