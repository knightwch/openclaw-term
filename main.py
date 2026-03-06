"""
OpenClaw 桌面客户端
跨平台 SSH 隧道连接工具

Usage:
    python main.py
"""

import os
import sys

# 添加图标到环境变量（用于 PyInstaller 打包）
icon_path = os.path.join(os.path.dirname(__file__), 'lobster_icon.ico')

from main_window import main

if __name__ == "__main__":
    main()
