@echo off
echo 安装 Pokernow GTO Bot 依赖...
py -m pip install -r requirements.txt
py -m playwright install chromium
echo.
echo 安装完成！
echo 运行方式: py bot.py https://www.pokernow.club/games/你的房间ID
pause
