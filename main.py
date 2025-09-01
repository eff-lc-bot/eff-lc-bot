#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import asyncio
from pathlib import Path
from loguru import logger
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from lagrange import Client
from lagrange.info import DeviceInfo, AppInfo
from lagrange.client.events.group import GroupMessage

from bot.config import load_config
from bot.database.models import DatabaseManager
from bot.services.leetcode_service import LeetCodeService
from bot.services.user_service import UserService
from bot.handlers.message_handler import CommandParser, MessageFormatter
from bot.handlers.schedule_handler import ScheduleService


class LeetCodeBot:
    """力扣监督机器人"""
    
    def __init__(self):
        # 加载配置
        self.config = load_config()
        
        # 设置日志
        self._setup_logging()
        
        # 初始化组件
        self.client = None
        self.db_manager = None
        self.leetcode_service = None
        self.user_service = None
        self.schedule_service = None
        self.is_running = False
        
    def _setup_logging(self):
        """设置日志配置"""
        # 清除默认处理器
        logger.remove()
        
        # 添加控制台输出
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            level=self.config.log_level
        )
        
        # 添加文件输出
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        logger.add(
            log_dir / "bot.log",
            rotation="1 day",
            retention="7 days",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            level=self.config.log_level
        )
        
    async def _init_components(self):
        """初始化各个组件"""
        try:
            # 初始化数据库
            self.db_manager = DatabaseManager(self.config.database_url)
            await self.db_manager.init_database()
            logger.info("数据库初始化完成")
            
            # 初始化LeetCode服务
            self.leetcode_service = LeetCodeService(
                self.config.leetcode_session,
                self.config.csrftoken
            )
            logger.info("LeetCode服务初始化完成")
            
            # 初始化用户服务
            self.user_service = UserService(self.db_manager, self.leetcode_service)
            logger.info("用户服务初始化完成")
            
        except Exception as e:
            logger.error(f"组件初始化失败: {e}")
            raise
    
    async def _init_client(self):
        """初始化Lagrange客户端"""
        try:
            # 创建设备信息
            device_info = DeviceInfo.generate()
            app_info = AppInfo(
                os="Windows",
                version="3.2.10-25765",
                nt_login_type=1,
                package_name="com.tencent.qq",
                wtlogin_sdk="nt.wtlogin.0.0.1"
            )
            
            # 创建客户端
            self.client = Client(
                int(self.config.qq_uin),
                app_info=app_info,
                device_info=device_info,
                sign_provider=None  # 如果需要签名服务，这里可以配置
            )
            
            # 注册事件处理器
            self.client.subscribe(GroupMessage, self._handle_group_message)
            
            logger.info(f"Lagrange客户端初始化完成 (QQ: {self.config.qq_uin})")
            
        except Exception as e:
            logger.error(f"Lagrange客户端初始化失败: {e}")
            raise
    
    async def _handle_group_message(self, event: GroupMessage):
        """处理群消息事件"""
        try:
            # 只处理目标群的消息
            if str(event.group.id) != self.config.group_id:
                return
            
            # 获取消息内容和发送者
            message_text = event.message.extract_plain_text()
            sender_id = str(event.sender.id)
            
            logger.info(f"收到群消息: {sender_id} -> {message_text}")
            
            # 解析命令
            command_info = CommandParser.parse_command(message_text)
            if not command_info:
                return  # 不是命令，忽略
            
            command = command_info["command"]
            args = command_info["args"]
            
            # 处理不同的命令
            response = await self._process_command(command, args, sender_id)
            
            if response:
                # 发送回复
                await self.client.send_group_message(event.group.id, response)
                
        except Exception as e:
            logger.error(f"处理群消息失败: {e}")
            # 发送错误提示
            try:
                await self.client.send_group_message(
                    event.group.id, 
                    "❌ 处理消息时出现错误，请稍后重试"
                )
            except:
                pass
    
    async def _process_command(self, command: str, args: str, sender_id: str) -> str:
        """处理命令"""
        try:
            if command == "bind":
                # 绑定命令
                if not args:
                    return "❌ 请提供力扣用户名，格式: /绑定 用户名"
                
                result = await self.user_service.bind_user(sender_id, args)
                return MessageFormatter.format_bind_result(result)
                
            elif command == "unbind":
                # 解绑命令
                result = await self.user_service.unbind_user(sender_id)
                return MessageFormatter.format_bind_result(result)
                
            elif command == "daily_status":
                # 今日战况
                result = await self.user_service.check_daily_submissions()
                return MessageFormatter.format_daily_status(result)
                
            elif command == "daily_problem":
                # 每日一题
                async with self.leetcode_service as lc:
                    result = await lc.get_daily_problem()
                    return MessageFormatter.format_daily_problem(result)
                
            elif command == "query":
                # 查询统计
                if args:
                    # 查询指定用户
                    result = await self.user_service.get_user_leetcode_stats(leetcode_id=args)
                else:
                    # 查询自己
                    result = await self.user_service.get_user_leetcode_stats(qq_id=sender_id)
                    
                return MessageFormatter.format_user_stats(result)
                
            elif command == "weekly_summary":
                # 上周总结
                result = await self.user_service.get_weekly_summary()
                return MessageFormatter.format_weekly_summary(result)
                
            elif command == "help":
                # 帮助信息
                return MessageFormatter.format_help_message()
                
            else:
                return "❓ 未知命令"
                
        except Exception as e:
            logger.error(f"处理命令失败: {e}")
            return "❌ 命令处理失败，请稍后重试"
    
    async def _init_schedule(self):
        """初始化定时任务"""
        try:
            self.schedule_service = ScheduleService(
                self.config,
                self.user_service,
                self.client
            )
            self.schedule_service.start()
            logger.info("定时任务服务启动完成")
            
        except Exception as e:
            logger.error(f"定时任务初始化失败: {e}")
            raise
    
    async def start(self):
        """启动机器人"""
        if self.is_running:
            logger.warning("机器人已经在运行中")
            return
        
        try:
            logger.info("正在启动力扣监督机器人...")
            
            # 初始化组件
            await self._init_components()
            
            # 初始化客户端
            await self._init_client()
            
            # 登录
            logger.info("正在登录QQ...")
            await self.client.login()
            
            # 初始化定时任务
            await self._init_schedule()
            
            self.is_running = True
            logger.success(f"机器人启动成功！监听群: {self.config.group_id}")
            
            # 发送启动通知到群
            try:
                await self.client.send_group_message(
                    int(self.config.group_id),
                    "🤖 力扣监督机器人已上线！\n\n发送 /每日一题 获取今日推荐\n发送 /绑定 用户名 绑定力扣账号"
                )
            except Exception as e:
                logger.warning(f"发送启动通知失败: {e}")
            
        except Exception as e:
            logger.error(f"启动机器人失败: {e}")
            await self.stop()
            raise
    
    async def stop(self):
        """停止机器人"""
        if not self.is_running:
            return
        
        logger.info("正在停止机器人...")
        
        try:
            # 停止定时任务
            if self.schedule_service:
                self.schedule_service.stop()
            
            # 关闭客户端
            if self.client:
                await self.client.stop()
                
            # 关闭LeetCode服务
            if self.leetcode_service:
                await self.leetcode_service.__aexit__(None, None, None)
            
            self.is_running = False
            logger.info("机器人已停止")
            
        except Exception as e:
            logger.error(f"停止机器人时出错: {e}")
    
    async def run_forever(self):
        """运行机器人直到被停止"""
        await self.start()
        
        try:
            # 保持运行
            while self.is_running:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("收到停止信号")
        finally:
            await self.stop()


async def main():
    """主函数"""
    # 检查必要的环境变量
    required_vars = ["QQ_UIN", "GROUP_ID", "LEETCODE_SESSION", "CSRFTOKEN"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"缺少必要的环境变量: {', '.join(missing_vars)}")
        logger.error("请检查.env文件是否正确配置")
        return
    
    # 创建并运行机器人
    bot = LeetCodeBot()
    await bot.run_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("程序被用户中断")
    except Exception as e:
        logger.error(f"程序运行失败: {e}")
        sys.exit(1)