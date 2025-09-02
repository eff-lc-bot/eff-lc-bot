#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import asyncio
from lagrange import Lagrange
from lagrange.client.events.group import GroupMessage
from lagrange.client.message.elems import Text
from loguru import logger

from bot.config import load_config
from bot.database.models import DatabaseManager
from bot.services.leetcode_service import LeetCodeService
from bot.services.user_service import UserService
from bot.handlers.message_handler import CommandParser, MessageFormatter
from bot.handlers.schedule_handler import ScheduleService

# 全局变量
config = None
db_manager = None
leetcode_service = None
user_service = None
schedule_service = None
lag = None


async def handle_group_message(client, event: GroupMessage):
    """处理群消息事件"""
    try:
        # 只处理目标群的消息
        group_id = str(event.grp_id)
        if group_id != config.group_id:
            return
        
        # 获取消息内容和发送者
        message_text = event.msg  # 直接使用msg属性
        sender_id = str(event.uin)
        
        logger.info(f"收到群消息: {sender_id} -> {message_text}")
        
        # 解析命令
        command_info = CommandParser.parse_command(message_text)
        if not command_info:
            return  # 不是命令，忽略
        
        command = command_info["command"]
        args = command_info["args"]
        
        # 处理不同的命令
        response = await process_command(command, args, sender_id)
        
        if response:
            # 发送回复 - 通过传入的client发送消息
            await send_group_message(client, int(group_id), response)
            
    except Exception as e:
        logger.error(f"处理群消息失败: {e}")
        import traceback
        logger.error(f"异常详情: {traceback.format_exc()}")
        # 发送错误提示
        try:
            await send_group_message(client, int(event.grp_id), "❌ 处理消息时出现错误，请稍后重试")
        except:
            pass


async def send_group_message(client, group_id: int, message: str):
    """发送群消息的辅助函数"""
    try:
        # 使用传入的client发送消息，注意参数顺序：消息列表在前，群ID在后
        await client.send_grp_msg([Text(message)], group_id)
    except Exception as e:
        logger.error(f"发送群消息失败: {e}")


async def process_command(command: str, args: str, sender_id: str) -> str:
    """处理命令"""
    try:
        if command == "bind":
            # 绑定命令
            if not args:
                return "❌ 请提供力扣用户名，格式: /绑定 用户名"
            
            result = await user_service.bind_user(sender_id, args)
            return MessageFormatter.format_bind_result(result)
            
        elif command == "unbind":
            # 解绑命令
            result = await user_service.unbind_user(sender_id)
            return MessageFormatter.format_bind_result(result)
            
        elif command == "daily_status":
            # 今日战况
            result = await user_service.check_daily_submissions()
            return MessageFormatter.format_daily_status(result)
            
        elif command == "daily_problem":
            # 每日一题
            async with leetcode_service as lc:
                result = await lc.get_daily_problem()
                return MessageFormatter.format_daily_problem(result)
            
        elif command == "query":
            # 查询统计
            if args:
                # 查询指定用户
                result = await user_service.get_user_leetcode_stats(leetcode_id=args)
            else:
                # 查询自己
                result = await user_service.get_user_leetcode_stats(qq_id=sender_id)
                
            return MessageFormatter.format_user_stats(result)
            
        elif command == "weekly_summary":
            # 上周总结
            result = await user_service.get_weekly_summary()
            return MessageFormatter.format_weekly_summary(result)
            
        elif command == "help":
            # 帮助信息
            return MessageFormatter.format_help_message()
            
        else:
            return "❓ 未知命令"
            
    except Exception as e:
        logger.error(f"处理命令失败: {e}")
        return "❌ 命令处理失败，请稍后重试"


async def init_components():
    """初始化各个组件"""
    global db_manager, leetcode_service, user_service
    
    try:
        # 初始化数据库
        db_manager = DatabaseManager(config.database_url)
        await db_manager.init_database()
        logger.info("数据库初始化完成")
        
        # 初始化LeetCode服务 - 现在不需要认证信息
        leetcode_service = LeetCodeService()
        logger.info("LeetCode服务初始化完成")
        
        # 初始化用户服务
        user_service = UserService(db_manager, leetcode_service)
        logger.info("用户服务初始化完成")
        
    except Exception as e:
        logger.error(f"组件初始化失败: {e}")
        raise


async def init_schedule_service(lag_instance):
    """初始化定时任务服务"""
    global schedule_service
    
    try:
        # 初始化定时任务，传入send_group_message函数
        schedule_service = ScheduleService(
            config,
            user_service,
            lag_instance,
            send_group_message  # 传入main.py中的发送消息函数
        )
        schedule_service.start()
        logger.info("定时任务服务启动完成")
        
    except Exception as e:
        logger.error(f"定时任务服务初始化失败: {e}")
        raise


async def main():
    """主函数"""
    global config, lag
    
    # 检查必要的环境变量
    required_vars = ["QQ_UIN", "GROUP_ID", "LEETCODE_SESSION", "CSRFTOKEN"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"缺少必要的环境变量: {', '.join(missing_vars)}")
        logger.error("请检查.env文件是否正确配置")
        return
    
    # 加载配置
    config = load_config()
    
    # 设置日志
    logger.remove()
    logger.add(
        lambda msg: print(msg, end=""),
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )
    
    # 初始化组件
    await init_components()
    
    # 创建Lagrange实例
    lag = Lagrange(
        uin=int(config.qq_uin),
        protocol="linux",
        sign_url="https://sign.lagrangecore.org/api/sign/25765"
    )
    
    # 注册事件处理器
    lag.subscribe(GroupMessage, handle_group_message)
    
    # 初始化定时任务服务(需要在创建lag实例之后)
    await init_schedule_service(lag)
    
    # 运行机器人
    logger.info("正在启动力扣监督机器人...")
    await lag.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("程序被用户中断")
    except Exception as e:
        logger.error(f"程序运行失败: {e}")
        import traceback
        logger.error(f"异常堆栈: {traceback.format_exc()}")