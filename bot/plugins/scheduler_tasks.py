from nonebot import on_command, get_bot
from nonebot.adapters.onebot.v11 import Bot, MessageEvent
from nonebot.plugin import PluginMetadata
from nonebot_plugin_apscheduler import scheduler
from datetime import date, datetime, timedelta
import json
import os

from bot.services import LeetCodeService, UserService, FeishuService
from bot.database import init_db

__plugin_meta__ = PluginMetadata(
    name="定时任务",
    description="处理每日检查、提醒和报告生成",
    usage="""
    自动任务：
    - 每日22:00检查刷题情况
    - 每周一09:00生成周报
    
    手动命令：
    /今日战况 - 查看今天的刷题情况
    /上周总结 - 查看上周的刷题排行榜
    """,
)

# 获取配置
GROUP_ID = os.getenv("GROUP_ID", "")
DAILY_CHECK_TIME = os.getenv("DAILY_CHECK_TIME", "22:00")
WEEKLY_REPORT_TIME = os.getenv("WEEKLY_REPORT_TIME", "MON 09:00")

# 初始化数据库
@scheduler.scheduled_job("interval", seconds=10, id="init_db", max_instances=1)
async def init_database():
    """初始化数据库（只运行一次）"""
    await init_db()
    scheduler.remove_job("init_db")  # 删除这个一次性任务


# 每日检查任务
@scheduler.scheduled_job("cron", hour=int(DAILY_CHECK_TIME.split(":")[0]), 
                        minute=int(DAILY_CHECK_TIME.split(":")[1]), id="daily_check")
async def daily_check_task():
    """每日检查任务"""
    try:
        bot = get_bot()
        await perform_daily_check(bot)
    except Exception as e:
        print(f"每日检查任务执行失败: {e}")


# 每周报告任务
week_day, week_time = WEEKLY_REPORT_TIME.split(" ")
week_day_map = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "FRI": 4, "SAT": 5, "SUN": 6}
week_hour, week_minute = week_time.split(":")

@scheduler.scheduled_job("cron", day_of_week=week_day_map.get(week_day, 0),
                        hour=int(week_hour), minute=int(week_minute), id="weekly_report")
async def weekly_report_task():
    """每周报告任务"""
    try:
        bot = get_bot()
        await generate_weekly_report(bot)
    except Exception as e:
        print(f"每周报告任务执行失败: {e}")


async def perform_daily_check(bot: Bot):
    """执行每日检查"""
    if not GROUP_ID:
        return
    
    today = date.today()
    users = await UserService.get_all_active_users()
    leetcode_service = LeetCodeService()
    feishu_service = FeishuService()
    
    completed_users = []
    uncompleted_users = []
    daily_records = []
    
    for user in users:
        submissions_data = await leetcode_service.get_user_submissions(user.leetcode_id, today)
        
        if "error" not in submissions_data:
            ac_count = submissions_data["count"]
            problems = [sub["title"] for sub in submissions_data["submissions"]]
            
            # 保存每日记录
            await UserService.save_daily_record(
                user.qq_id, user.leetcode_id, today,
                len(submissions_data["submissions"]), ac_count, problems
            )
            
            # 准备飞书数据
            daily_records.append({
                "date": today.strftime("%Y-%m-%d"),
                "qq_id": user.qq_id,
                "leetcode_id": user.leetcode_id,
                "accepted_count": ac_count,
                "problems_solved": ", ".join(problems)
            })
            
            if ac_count > 0:
                completed_users.append(f"{user.leetcode_id}({ac_count}题)")
            else:
                uncompleted_users.append(user.qq_id)
    
    # 同步数据到飞书
    if daily_records:
        await feishu_service.sync_daily_data(daily_records)
    
    # 发送群消息
    message = f"📊 {today.strftime('%Y-%m-%d')} 刷题战况\n\n"
    
    if completed_users:
        message += f"✅ 今日已刷题 ({len(completed_users)}人)：\n"
        message += "、".join(completed_users) + "\n\n"
    
    if uncompleted_users:
        message += f"❌ 今日未刷题 ({len(uncompleted_users)}人)：\n"
        at_messages = [f"[CQ:at,qq={qq_id}]" for qq_id in uncompleted_users]
        message += " ".join(at_messages) + "\n\n"
        message += "记得刷题哦！💪"
    else:
        message += "🎉 今天大家都完成了刷题任务！"
    
    await bot.send_group_msg(group_id=int(GROUP_ID), message=message)


async def generate_weekly_report(bot: Bot):
    """生成每周报告"""
    if not GROUP_ID:
        return
    
    # 计算上周的日期范围
    today = date.today()
    last_monday = today - timedelta(days=today.weekday() + 7)
    last_sunday = last_monday + timedelta(days=6)
    
    # 获取上周的所有记录
    weekly_stats = {}
    current_date = last_monday
    
    while current_date <= last_sunday:
        records = await UserService.get_daily_records(current_date)
        for record in records:
            if record.leetcode_id not in weekly_stats:
                weekly_stats[record.leetcode_id] = 0
            weekly_stats[record.leetcode_id] += record.accepted_count
        current_date += timedelta(days=1)
    
    if not weekly_stats:
        message = f"📈 上周({last_monday.strftime('%m-%d')}~{last_sunday.strftime('%m-%d')}) 刷题总结\n\n暂无数据"
    else:
        # 排序
        sorted_stats = sorted(weekly_stats.items(), key=lambda x: x[1], reverse=True)
        
        message = f"📈 上周({last_monday.strftime('%m-%d')}~{last_sunday.strftime('%m-%d')}) 刷题排行榜\n\n"
        
        for i, (leetcode_id, count) in enumerate(sorted_stats[:10], 1):
            emoji = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            message += f"{emoji} {leetcode_id}: {count}题\n"
    
    await bot.send_group_msg(group_id=int(GROUP_ID), message=message)


# 手动触发今日战况
today_status_command = on_command("今日战况", priority=5, block=True)

@today_status_command.handle()
async def handle_today_status(bot: Bot, event: MessageEvent):
    """手动触发今日战况查询"""
    await perform_daily_check(bot)


# 手动触发上周总结
weekly_summary_command = on_command("上周总结", priority=5, block=True)

@weekly_summary_command.handle()
async def handle_weekly_summary(bot: Bot, event: MessageEvent):
    """手动触发上周总结"""
    await generate_weekly_report(bot) 