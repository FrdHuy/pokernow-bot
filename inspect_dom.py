"""
Pokernow DOM 检查工具
打开 Pokernow 页面后，扫描并打印所有关键元素的 CSS 路径
用于找出正确的选择器，供 pokernow_reader.py 使用
"""

import asyncio
import sys
from playwright.async_api import async_playwright

# 要检查的关键词（在 class 或 text 中出现）
KEYWORDS = [
    "card", "hole", "board", "pot", "call", "fold", "raise", "bet",
    "check", "stack", "blind", "dealer", "player", "action", "chips",
    "seat", "turn", "community"
]

INSPECT_JS = """
() => {
    const results = [];
    const all = document.querySelectorAll('*');
    for (const el of all) {
        const cls = el.className || '';
        const id = el.id || '';
        const tag = el.tagName.toLowerCase();
        const text = (el.innerText || '').slice(0, 50).trim();
        const info = (cls + ' ' + id + ' ' + text).toLowerCase();

        const keywords = %s;
        if (keywords.some(k => info.includes(k))) {
            results.push({
                selector: tag + (cls ? '.' + cls.trim().split(/\\s+/).join('.') : '') + (id ? '#' + id : ''),
                text: text,
                visible: el.offsetParent !== null
            });
        }
    }
    return results.slice(0, 200);
}
""" % str(KEYWORDS).replace("'", '"')


async def inspect(url: str):
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        page = await browser.new_page()
        print(f"[打开] {url}")
        await page.goto(url, timeout=30000)

        print("\n请在浏览器中加入游戏，等到有牌桌界面后，按 Enter 扫描 DOM...")
        input()

        print("\n[扫描中]...\n")
        results = await page.evaluate(INSPECT_JS)

        seen = set()
        for r in results:
            sel = r['selector']
            if sel in seen:
                continue
            seen.add(sel)
            visible = "✓" if r['visible'] else "✗"
            print(f"  [{visible}] {sel}")
            if r['text']:
                print(f"       text: {r['text']!r}")

        print(f"\n共找到 {len(seen)} 个元素")
        print("\n保持浏览器打开，可以继续在控制台检查...")

        # 额外检查特定选择器
        print("\n[检查按钮]")
        for sel in [".fold-button", ".call-button", ".raise-button", ".bet-button",
                    ".check-button", "[class*='fold']", "[class*='call']",
                    "[class*='raise']", "[class*='bet']", "[class*='check']"]:
            el = await page.query_selector(sel)
            if el:
                txt = await el.inner_text()
                visible = await el.is_visible()
                print(f"  找到: {sel!r} | text={txt!r} | visible={visible}")

        print("\n[检查手牌]")
        for sel in [".card", "[class*='card']", "[class*='hole']",
                    ".table-player-cards-wrapper", "[class*='player-card']"]:
            els = await page.query_selector_all(sel)
            if els:
                print(f"  {sel!r}: 找到 {len(els)} 个元素")

        await browser.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: py inspect_dom.py <Pokernow房间URL>")
        print("示例: py inspect_dom.py https://www.pokernow.club/games/xxxxx")
        sys.exit(1)
    asyncio.run(inspect(sys.argv[1]))
