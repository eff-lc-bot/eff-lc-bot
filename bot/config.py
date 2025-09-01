from pydantic import BaseModel, Field
from typing import Optional
import os
from pathlib import Path


class BotConfig(BaseModel):
    """机器人基础配置"""
    
    # QQ机器人配置
    qq_uin: str = Field(description="机器人QQ号")
    group_id: str = Field(description="监督的QQ群号")
    
    # 力扣API配置
    leetcode_session: str = Field(description="力扣Cookie中的LEETCODE_SESSION")
    csrftoken: str = Field(description="力扣Cookie中的csrftoken")
    
    # 飞书配置（可选）
    feishu_app_id: Optional[str] = Field(default="", description="飞书应用ID")
    feishu_app_secret: Optional[str] = Field(default="", description="飞书应用密钥")
    feishu_sheet_token: Optional[str] = Field(default="", description="飞书表格token")
    
    # 数据库配置
    database_url: str = Field(default="sqlite:///data/bot.db", description="数据库连接URL")
    
    # 定时任务配置
    daily_check_hour: int = Field(default=22, description="每日检查时间（小时）")
    daily_check_minute: int = Field(default=0, description="每日检查时间（分钟）")
    
    # 每周总结配置
    weekly_summary_day: int = Field(default=0, description="每周总结日期（0=周一，6=周日）")
    weekly_summary_hour: int = Field(default=9, description="每周总结时间（小时）")
    weekly_summary_minute: int = Field(default=0, description="每周总结时间（分钟）")
    
    # 日志配置
    log_level: str = Field(default="INFO", description="日志级别")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


def load_config() -> BotConfig:
    """加载配置"""
    # 确保数据目录存在
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    # 确保lagrange目录存在
    lagrange_dir = Path("lagrange")
    lagrange_dir.mkdir(exist_ok=True)
    
    return BotConfig(
        qq_uin=os.getenv("QQ_UIN", ""),
        group_id=os.getenv("GROUP_ID", ""),
        leetcode_session=os.getenv("LEETCODE_SESSION", ""),
        csrftoken=os.getenv("CSRFTOKEN", ""),
        feishu_app_id=os.getenv("FEISHU_APP_ID", ""),
        feishu_app_secret=os.getenv("FEISHU_APP_SECRET", ""),
        feishu_sheet_token=os.getenv("FEISHU_SHEET_TOKEN", ""),
        database_url=os.getenv("DATABASE_URL", "sqlite:///data/bot.db"),
        daily_check_hour=int(os.getenv("DAILY_CHECK_HOUR", "22")),
        daily_check_minute=int(os.getenv("DAILY_CHECK_MINUTE", "0")),
        weekly_summary_day=int(os.getenv("WEEKLY_SUMMARY_DAY", "0")),
        weekly_summary_hour=int(os.getenv("WEEKLY_SUMMARY_HOUR", "9")),
        weekly_summary_minute=int(os.getenv("WEEKLY_SUMMARY_MINUTE", "0")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )