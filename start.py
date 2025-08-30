#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
开发环境快速启动脚本
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 启动机器人
if __name__ == "__main__":
    from bot.bot import * 