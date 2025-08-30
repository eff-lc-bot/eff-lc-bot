from pydantic import BaseModel
from typing import Optional


class Config(BaseModel):
    """机器人配置类"""
    
    # 力扣相关配置
    leetcode_session: str = ""
    csrftoken: str = ""
    
    # 飞书相关配置
    feishu_app_id: str = ""
    feishu_app_secret: str = ""
    feishu_sheet_token: str = ""
    
    # QQ群配置
    group_id: str = ""
    
    # 数据库配置
    database_url: str = "sqlite:///data/bot.db"
    
    # 定时任务配置
    daily_check_time: str = "22:00"  # 每日检查时间
    weekly_report_time: str = "MON 09:00"  # 每周报告时间
    
    class Config:
        env_file = ".env" 