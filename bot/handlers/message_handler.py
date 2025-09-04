import re
from typing import Optional, Dict, List
from loguru import logger


class CommandParser:
    """命令解析器"""
    
    @staticmethod
    def parse_command(message: str) -> Optional[Dict[str, str]]:
        """解析消息中的命令"""
        message = message.strip()
        
        # 绑定命令: /绑定 username
        bind_pattern = r'^/绑定\s+(.+)'
        match = re.match(bind_pattern, message)
        if match:
            return {
                "command": "bind",
                "args": match.group(1).strip()
            }
        
        # 解绑命令: /解绑
        if message == "/解绑":
            return {
                "command": "unbind",
                "args": ""
            }
        
        # 今日战况: /今日战况
        if message == "/今日战况":
            return {
                "command": "daily_status",
                "args": ""
            }
        
        # 每日一题: /每日一题
        if message == "/每日一题":
            return {
                "command": "daily_problem",
                "args": ""
            }
        
        # 查询命令: /查询 [username] (username可选)
        query_pattern = r'^/查询(?:\s+(.+))?'
        match = re.match(query_pattern, message)
        if match:
            return {
                "command": "query",
                "args": match.group(1).strip() if match.group(1) else ""
            }
        
        # 上周总结: /上周总结
        if message == "/上周总结":
            return {
                "command": "weekly_summary",
                "args": ""
            }
        
        # 帮助命令: /help 或 /帮助
        if message in ["/help", "/帮助"]:
            return {
                "command": "help",
                "args": ""
            }
        
        return None


class MessageFormatter:
    """消息格式化器"""
    
    @staticmethod
    def format_daily_status(data: Dict) -> str:
        """格式化每日战况消息"""
        date = data["date"]
        completed = data["completed"]
        incomplete = data["incomplete"]
        errors = data["errors"]
        daily_completed = data.get("daily_completed", [])
        daily_problem = data.get("daily_problem")
        
        message_lines = [f"📅 {date} 今日战况"]
        
        # 每日一题信息
        if daily_problem:
            message_lines.append(f"\n🎯 每日一题: {daily_problem['id']}. {daily_problem['title']}")
            message_lines.append(f"✅ 已完成每日一题 ({len(daily_completed)}人):")
            if daily_completed:
                for user in daily_completed:
                    message_lines.append(f"  • {user['leetcode_id']}")
            else:
                message_lines.append("  (暂无)")
        
        # 今日刷题情况
        message_lines.append(f"\n📊 今日刷题统计:")
        
        # 已刷题的用户
        if completed:
            message_lines.append(f"✅ 已刷题 ({len(completed)}人):")
            for user in completed:
                daily_icon = "🎯" if user.get('daily_completed', False) else ""
                # 同时显示去重后的题目数量和总正确提交次数
                problems_text = f"{user['ac_count']}题 ({user['total_ac_count']}提交)"
                message_lines.append(f"  • {user['leetcode_id']} ({problems_text}) {daily_icon}")
        
        # 未刷题的用户
        if incomplete:
            message_lines.append(f"\n❌ 未刷题 ({len(incomplete)}人):")
            for user in incomplete:
                message_lines.append(f"  • {user['leetcode_id']}")
        
        # 查询出错的用户
        if errors:
            message_lines.append(f"\n⚠️ 查询异常 ({len(errors)}人):")
            for user in errors:
                message_lines.append(f"  • {user['leetcode_id']}")
        
        # 总体统计信息
        total = len(completed) + len(incomplete) + len(errors)
        if total > 0:
            completion_rate = round(len(completed) / total * 100, 1)
            daily_rate = round(len(daily_completed) / total * 100, 1)
            total_problems = sum(user['ac_count'] for user in completed)
            total_submissions = sum(user['total_ac_count'] for user in completed)  # 计算总的提交次数
            
            message_lines.append(f"\n📈 统计数据:")
            message_lines.append(f"  刷题率: {len(completed)}/{total} ({completion_rate}%)")
            message_lines.append(f"  每日一题完成率: {len(daily_completed)}/{total} ({daily_rate}%)")
            message_lines.append(f"  今日总计: {total_problems} 题 ({total_submissions} 提交)")
        
        return "\n".join(message_lines)
    
    @staticmethod
    def format_daily_problem(data: Dict) -> str:
        """格式化每日一题消息"""
        if "error" in data:
            return f"❌ {data['error']}"
        
        difficulty_emoji = {
            "简单": "🟢",
            "中等": "🟡", 
            "困难": "🔴"
        }
        
        emoji = difficulty_emoji.get(data["difficulty"], "⭐")
        
        return f"""📖 LeetCode每日一题

{emoji} {data['id']}. {data['title']}
🏷️ 难度: {data['difficulty']}
🔗 链接: {data['url']}

快去刷题吧！💪"""
    
    @staticmethod
    def format_user_stats(data: Dict) -> str:
        """格式化用户统计信息"""
        if not data.get("success", False):
            return f"❌ {data.get('message', '查询失败')}"
        
        stats = data["data"]
        username = stats["username"]
        total = stats["total_solved"]
        easy = stats["easy_solved"]
        medium = stats["medium_solved"] 
        hard = stats["hard_solved"]
        ranking = stats["ranking"]
        
        message = f"""📊 {username} 的力扣统计

🎯 总题数: {total} 题
🟢 简单: {easy} 题
🟡 中等: {medium} 题  
🔴 困难: {hard} 题"""
        
        if ranking > 0:
            message += f"\n🏆 全站排名: {ranking}"
        
        return message
    
    @staticmethod
    def format_weekly_summary(data: Dict) -> str:
        """格式化每周总结消息"""
        if not data.get("success", False):
            return f"❌ {data.get('message', '获取每周总结失败')}"
        
        summary_data = data["data"]
        period = summary_data["period"]
        leaderboard = summary_data["leaderboard"]
        stats = summary_data["statistics"]
        
        # 构建消息
        message_lines = [f"📊 本周刷题总结 ({period})"]
        
        # 整体统计
        message_lines.append(f"\n📈 整体数据:")
        message_lines.append(f"  • 参与用户: {stats['active_users']}/{stats['total_users']} ({stats['participation_rate']}%)")
        message_lines.append(f"  • 总解题数: {stats['total_problems']} 题")
        message_lines.append(f"  • 人均解题: {stats['avg_problems_per_user']} 题")
        
        # 排行榜
        if leaderboard:
            message_lines.append(f"\n🏆 本周排行榜:")
            
            # 生成排行榜
            for i, user in enumerate(leaderboard):
                rank = i + 1
                name = user['leetcode_id']
                total = user['total_problems']
                active_days = user['active_days']
                avg_daily = user['avg_daily_problems']
                
                # 排名emoji
                if rank == 1:
                    rank_emoji = "🥇"
                elif rank == 2:
                    rank_emoji = "🥈"  
                elif rank == 3:
                    rank_emoji = "🥉"
                else:
                    rank_emoji = f"{rank}."
                
                message_lines.append(f"  {rank_emoji} {name}: {total}题 ({active_days}天活跃, 日均{avg_daily})")
        else:
            message_lines.append(f"\n🏆 本周排行榜: 暂无数据")
        
        # 特别奖项
        if stats.get('most_active_user'):
            most_active = stats['most_active_user']
            message_lines.append(f"\n🌟 最活跃奖: {most_active['leetcode_id']} ({most_active['active_days']}天连续)")
        
        if stats.get('daily_champion'):
            champion = stats['daily_champion']
            message_lines.append(f"⚡ 单日最高: {champion['leetcode_id']} ({champion['max_daily_problems']}题)")
        
        # 结尾鼓励
        message_lines.append(f"\n💪 继续加油，一起进步！")
        
        return "\n".join(message_lines)
    
    @staticmethod
    def format_help_message() -> str:
        """格式化帮助消息"""
        message_lines = [
            "🤖 力扣监督机器人 - 使用指南",
            "",
            "📋 基础功能:",
            "  /绑定 [力扣ID]    绑定你的力扣账号",
            "  /解绑             解除力扣账号绑定",
            "",
            "📊 查询功能:",
            "  /今日战况         查看群友今天的刷题情况",
            "  /每日一题         获取力扣官方每日推荐题目",
            "  /查询 [力扣ID]    查询用户统计数据(不填ID查询自己)",
            "  /上周总结         查看过去7天的刷题排行榜",
            "",
            "🔔 自动功能:",
            "  • 每日定时检查所有用户刷题情况",
            "  • 自动提醒未刷题的群友",
            "  • 每周自动发送排行榜总结",
            "",
            "💡 使用提示:",
            "  • 首次使用请先绑定力扣账号",
            "  • 绑定的用户名必须是力扣中国站的用户名",
            "  • 机器人每天会自动统计大家的AC记录",
            "",
            "❓ 需要帮助? 发送 /help 或 /帮助 查看此消息"
        ]
        
        return "\n".join(message_lines)
    
    @staticmethod
    def format_bind_result(result: Dict) -> str:
        """格式化绑定结果消息"""
        if result["success"]:
            return f"✅ {result['message']}"
        else:
            return f"❌ {result['message']}"
    
    @staticmethod
    def format_reminder_message(incomplete_users: List[Dict]) -> str:
        """格式化提醒消息"""
        if not incomplete_users:
            return ""
        
        at_users = []
        for user in incomplete_users:
            at_users.append(f"@{user['qq_id']}")
        
        return f"""🔔 刷题提醒

{' '.join(at_users)}

今天还没有AC记录哦！
距离今日截止还有一点时间，快去刷题吧！💪

发送 /每日一题 获取今日推荐题目"""


class AtMessageParser:
    """@消息解析器"""
    
    @staticmethod
    def extract_qq_ids(incomplete_users: List[Dict]) -> List[str]:
        """从未完成用户列表中提取QQ号用于@"""
        return [user["qq_id"] for user in incomplete_users]