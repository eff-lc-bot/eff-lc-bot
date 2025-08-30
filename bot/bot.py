#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import nonebot
from nonebot.adapters.onebot.v11 import Adapter as OneBotV11Adapter
from dotenv import load_dotenv
import os

# 加载环境变量
load_dotenv()

# 初始化 NoneBot
nonebot.init(
    host=os.getenv("HOST", "0.0.0.0"),
    port=int(os.getenv("PORT", 8080)),
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    command_start=["/", ""],
    command_sep=["."],
)

# 注册适配器
driver = nonebot.get_driver()
driver.register_adapter(OneBotV11Adapter)

# 加载插件
nonebot.load_plugins("bot/plugins")

if __name__ == "__main__":
    nonebot.run() 