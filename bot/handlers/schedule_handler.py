import asyncio
from datetime import datetime, time
from typing import Callable, Optional
from loguru import logger
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from lagrange.client.message.elems import Text


class ScheduleManager:
    """定时任务管理器"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.is_running = False
    
    def start(self):
        """启动调度器"""
        if not self.is_running:
            self.scheduler.start()
            self.is_running = True
            logger.info("定时任务调度器已启动")
    
    def stop(self):
        """停止调度器"""
        if self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("定时任务调度器已停止")
    
    def add_daily_check_job(self, hour: int, minute: int, callback: Callable):
        """添加每日检查任务"""
        self.scheduler.add_job(
            callback,
            trigger=CronTrigger(hour=hour, minute=minute),
            id="daily_check",
            name="每日刷题检查",
            replace_existing=True,
            max_instances=1
        )
        logger.info(f"已添加每日检查任务: {hour:02d}:{minute:02d}")
    
    def add_daily_reminder_job(self, hour: int, minute: int, callback: Callable):
        """添加每日提醒任务"""
        self.scheduler.add_job(
            callback,
            trigger=CronTrigger(hour=hour, minute=minute),
            id="daily_reminder", 
            name="每日刷题提醒",
            replace_existing=True,
            max_instances=1
        )
        logger.info(f"已添加每日提醒任务: {hour:02d}:{minute:02d}")
    
    def add_weekly_summary_job(self, day_of_week: int, hour: int, minute: int, callback: Callable):
        """添加每周总结任务"""
        self.scheduler.add_job(
            callback,
            trigger=CronTrigger(day_of_week=day_of_week, hour=hour, minute=minute),
            id="weekly_summary",
            name="每周刷题总结",
            replace_existing=True,
            max_instances=1
        )
        logger.info(f"已添加每周总结任务: 周{day_of_week} {hour:02d}:{minute:02d}")
    
    def remove_job(self, job_id: str):
        """移除任务"""
        try:
            self.scheduler.remove_job(job_id)
            logger.info(f"已移除任务: {job_id}")
        except Exception as e:
            logger.warning(f"移除任务失败: {e}")
    
    def list_jobs(self):
        """列出所有任务"""
        jobs = self.scheduler.get_jobs()
        for job in jobs:
            logger.info(f"任务: {job.id} - {job.name} - 下次执行: {job.next_run_time}")
        return jobs


class TaskExecutor:
    """任务执行器"""
    
    def __init__(self, user_service, bot_instance, group_id: str, send_message_func=None):
        self.user_service = user_service
        self.bot = bot_instance
        self.group_id = int(group_id)
        self.send_message_func = send_message_func
    
    async def daily_check_task(self):
        """每日检查任务"""
        try:
            logger.info("开始执行每日检查任务")
            
            # 检查所有用户的提交情况
            result = await self.user_service.check_daily_submissions()
            
            if "error" in result:
                logger.error(f"每日检查失败: {result['error']}")
                return
            
            # 发送今日战况到群聊
            from bot.handlers.message_handler import MessageFormatter
            message = MessageFormatter.format_daily_status(result)
            
            if self.bot and self.group_id:
                await self._send_group_message(message)
            
            logger.info(f"每日检查任务完成: 已完成{len(result['completed'])}人，未完成{len(result['incomplete'])}人")
            
        except Exception as e:
            logger.error(f"每日检查任务执行失败: {e}")
    
    async def daily_reminder_task(self):
        """每日提醒任务"""
        try:
            logger.info("开始执行每日提醒任务")
            
            # 检查未完成的用户
            result = await self.user_service.check_daily_submissions()
            
            if "error" in result:
                logger.error(f"每日提醒检查失败: {result['error']}")
                return
            
            incomplete_users = result.get("incomplete", [])
            
            # 如果有未完成的用户，发送提醒
            if incomplete_users:
                from bot.handlers.message_handler import MessageFormatter
                message = MessageFormatter.format_reminder_message(incomplete_users)
                
                if self.bot and self.group_id and message:
                    await self._send_group_message(message)
                    logger.info(f"已发送提醒消息给 {len(incomplete_users)} 个用户")
            else:
                logger.info("所有用户都已完成今日刷题，无需发送提醒")
                
        except Exception as e:
            logger.error(f"每日提醒任务执行失败: {e}")
    
    async def weekly_summary_task(self):
        """每周总结任务"""
        try:
            logger.info("开始执行每周总结任务")
            
            # 获取每周总结数据
            result = await self.user_service.get_weekly_summary()
            
            if not result.get("success", False):
                logger.error(f"获取每周总结数据失败: {result.get('message', '未知错误')}")
                # 发送错误消息到群聊
                error_message = "📊 每周总结生成失败，请稍后重试..."
                if self.bot and self.group_id:
                    await self._send_group_message(error_message)
                return
            
            # 格式化消息并发送到群聊
            from bot.handlers.message_handler import MessageFormatter
            message = MessageFormatter.format_weekly_summary(result)
            
            if self.bot and self.group_id:
                await self._send_group_message(message)
                logger.info("每周总结消息已发送到群聊")
            
            # 记录统计信息
            summary_data = result["data"]
            stats = summary_data["statistics"]
            logger.info(f"每周总结任务完成: 参与用户 {stats['active_users']}/{stats['total_users']}, "
                       f"总题数 {stats['total_problems']}, 参与率 {stats['participation_rate']}%")
            
        except Exception as e:
            logger.error(f"每周总结任务执行失败: {e}")
            # 发送错误通知
            try:
                if self.bot and self.group_id:
                    await self._send_group_message("📊 每周总结任务执行出现异常，请检查系统状态")
            except:
                pass
    
    async def _send_group_message(self, message: str):
        """发送群消息的内部方法"""
        try:
            # 优先使用传入的send_message_func函数（来自main.py）
            if self.send_message_func and self.bot and hasattr(self.bot, 'client') and self.bot.client:
                await self.send_message_func(self.bot.client, self.group_id, message)
            else:
                logger.warning(f"无法发送消息 - send_message_func={self.send_message_func}, bot={self.bot is not None}, group_id={self.group_id}")
                if self.bot:
                    logger.info(f"Bot实例类型: {type(self.bot)}")
                    logger.info(f"Bot是否有client属性: {hasattr(self.bot, 'client')}")
                    if hasattr(self.bot, 'client'):
                        logger.info(f"Client对象: {self.bot.client}")
        except Exception as e:
            logger.error(f"发送群消息失败: {e}")
            import traceback
            logger.error(f"异常详情: {traceback.format_exc()}")


class ScheduleService:
    """调度服务"""
    
    def __init__(self, config, user_service, bot_instance, send_message_func=None):
        self.config = config
        self.user_service = user_service
        self.bot = bot_instance
        self.manager = ScheduleManager()
        self.executor = TaskExecutor(user_service, bot_instance, config.group_id, send_message_func)
    
    def setup_tasks(self):
        """设置所有定时任务"""
        try:
            # 每日检查任务 (默认22:00)
            self.manager.add_daily_check_job(
                self.config.daily_check_hour,
                self.config.daily_check_minute,
                self.executor.daily_check_task
            )
            
            # 每日提醒任务 (晚上21:30)
            reminder_hour = max(0, self.config.daily_check_hour - 1)
            self.manager.add_daily_reminder_job(
                reminder_hour,
                30,
                self.executor.daily_reminder_task
            )
            
            # 每周总结任务
            self.manager.add_weekly_summary_job(
                self.config.weekly_summary_day,
                self.config.weekly_summary_hour,
                self.config.weekly_summary_minute,
                self.executor.weekly_summary_task
            )
            
            logger.info("所有定时任务设置完成")
            
        except Exception as e:
            logger.error(f"设置定时任务失败: {e}")
    
    def start(self):
        """启动调度服务"""
        self.setup_tasks()
        self.manager.start()
    
    def stop(self):
        """停止调度服务"""
        self.manager.stop()