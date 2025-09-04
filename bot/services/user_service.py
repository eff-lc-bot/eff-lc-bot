from typing import Dict, List, Optional
from datetime import date, datetime
from loguru import logger
from bot.database.models import DatabaseManager
from bot.services.leetcode_service import LeetCodeService


class UserService:
    """用户服务类"""
    
    def __init__(self, db_manager: DatabaseManager, leetcode_service: LeetCodeService):
        self.db = db_manager
        self.leetcode = leetcode_service
    
    async def bind_user(self, qq_id: str, leetcode_id: str) -> Dict[str, str]:
        """绑定用户"""
        try:
            # 检查力扣用户是否存在
            async with self.leetcode as lc:
                if not await lc.check_user_exists(leetcode_id):
                    return {
                        "success": False,
                        "message": f"力扣用户 {leetcode_id} 不存在，请检查用户名是否正确"
                    }
            
            # 检查该力扣ID是否已被其他QQ号绑定
            existing_user = await self.db.get_user_by_leetcode_id(leetcode_id)
            if existing_user and existing_user["qq_id"] != qq_id:
                return {
                    "success": False,
                    "message": f"力扣ID {leetcode_id} 已被其他用户绑定"
                }
            
            # 添加或更新用户绑定
            success = await self.db.add_user(qq_id, leetcode_id)
            if success:
                return {
                    "success": True,
                    "message": f"绑定成功！QQ {qq_id} 已绑定力扣账号 {leetcode_id}"
                }
            else:
                return {
                    "success": False,
                    "message": "绑定失败，请稍后重试"
                }
                
        except Exception as e:
            logger.error(f"绑定用户失败: {e}")
            return {
                "success": False,
                "message": "绑定过程中出现错误，请稍后重试"
            }
    
    async def unbind_user(self, qq_id: str) -> Dict[str, str]:
        """解绑用户"""
        try:
            # 检查用户是否存在
            user = await self.db.get_user(qq_id)
            if not user:
                return {
                    "success": False,
                    "message": "您尚未绑定力扣账号"
                }
            
            # 解绑用户
            success = await self.db.remove_user(qq_id)
            if success:
                return {
                    "success": True,
                    "message": f"解绑成功！已解除与力扣账号 {user['leetcode_id']} 的绑定"
                }
            else:
                return {
                    "success": False,
                    "message": "解绑失败，请稍后重试"
                }
                
        except Exception as e:
            logger.error(f"解绑用户失败: {e}")
            return {
                "success": False,
                "message": "解绑过程中出现错误，请稍后重试"
            }
    
    async def get_user_info(self, qq_id: str) -> Optional[Dict]:
        """获取用户信息"""
        try:
            return await self.db.get_user(qq_id)
        except Exception as e:
            logger.error(f"获取用户信息失败: {e}")
            return None
    
    async def get_user_leetcode_stats(self, qq_id: str = None, leetcode_id: str = None) -> Dict:
        """获取用户的力扣统计信息"""
        try:
            target_leetcode_id = leetcode_id
            
            # 如果没有提供力扣ID，尝试通过QQ号获取
            if not target_leetcode_id and qq_id:
                user = await self.db.get_user(qq_id)
                if not user:
                    return {
                        "success": False,
                        "message": "您尚未绑定力扣账号，请先使用 /绑定 命令绑定"
                    }
                target_leetcode_id = user["leetcode_id"]
            
            if not target_leetcode_id:
                return {
                    "success": False,
                    "message": "请提供力扣用户名"
                }
            
            # 获取力扣统计信息
            async with self.leetcode as lc:
                stats = await lc.get_user_stats(target_leetcode_id)
                if "error" in stats:
                    return {
                        "success": False,
                        "message": f"获取 {target_leetcode_id} 的统计信息失败: {stats['error']}"
                    }
            
            return {
                "success": True,
                "data": stats
            }
            
        except Exception as e:
            logger.error(f"获取用户力扣统计失败: {e}")
            return {
                "success": False,
                "message": "获取统计信息时出现错误，请稍后重试"
            }
    
    async def check_daily_submissions(self, target_date: date = None) -> Dict[str, List]:
        """检查所有用户的每日提交情况"""
        if target_date is None:
            target_date = date.today()
        
        try:
            # 获取每日一题信息
            daily_problem = None
            async with self.leetcode as lc:
                daily_problem_data = await lc.get_daily_problem()
                if "error" not in daily_problem_data:
                    daily_problem = {
                        "slug": daily_problem_data.get("slug", ""),
                        "title": daily_problem_data.get("title", ""),
                        "id": daily_problem_data.get("id", "")
                    }
            
            # 获取所有活跃用户
            users = await self.db.get_all_active_users()
            all_users = []  # 所有用户（包含详细信息）
            error_users = []  # 查询出错的用户
            
            for user in users:
                qq_id = user["qq_id"]
                leetcode_id = user["leetcode_id"]
                
                try:
                    # 获取用户当日提交记录
                    async with self.leetcode as lc:
                        submissions = await lc.get_user_submissions(leetcode_id, target_date)
                    
                    if "error" in submissions:
                        error_users.append({
                            "qq_id": qq_id,
                            "leetcode_id": leetcode_id,
                            "error": submissions["error"]
                        })
                        continue
                    
                    ac_count = submissions["count"]
                    solved_problems = [s["titleSlug"] for s in submissions["submissions"]]
                    
                    # 检查是否完成每日一题
                    daily_completed = False
                    if daily_problem and daily_problem["slug"] in solved_problems:
                        daily_completed = True
                    
                    # 更新数据库记录
                    await self.db.add_daily_record(
                        qq_id=qq_id,
                        leetcode_id=leetcode_id,
                        date=target_date.strftime("%Y-%m-%d"),
                        accepted_count=ac_count,
                        problems_solved=",".join(solved_problems)
                    )
                    
                    # 用户信息
                    user_info = {
                        "qq_id": qq_id,
                        "leetcode_id": leetcode_id,
                        "ac_count": ac_count,
                        "total_ac_count": submissions["total_ac_count"],  # 添加总正确提交次数
                        "problems": [s["title"] for s in submissions["submissions"]],
                        "daily_completed": daily_completed
                    }
                    
                    all_users.append(user_info)
                        
                except Exception as e:
                    logger.error(f"检查用户 {leetcode_id} 提交记录失败: {e}")
                    error_users.append({
                        "qq_id": qq_id,
                        "leetcode_id": leetcode_id,
                        "error": str(e)
                    })
            
            # 按完成情况分类用户
            completed_users = [u for u in all_users if u["ac_count"] > 0]
            incomplete_users = [u for u in all_users if u["ac_count"] == 0]
            daily_completed_users = [u for u in all_users if u["daily_completed"]]
            
            return {
                "date": target_date.strftime("%Y-%m-%d"),
                "completed": completed_users,
                "incomplete": incomplete_users,
                "errors": error_users,
                "daily_completed": daily_completed_users,
                "daily_problem": daily_problem,
                "total_users": len(users)
            }
            
        except Exception as e:
            logger.error(f"检查每日提交情况失败: {e}")
            return {
                "date": target_date.strftime("%Y-%m-%d"),
                "completed": [],
                "incomplete": [],
                "errors": [],
                "total_users": 0,
                "error": str(e)
            }
    
    async def get_user_recent_performance(self, qq_id: str, days: int = 7) -> Dict:
        """获取用户最近几天的表现"""
        try:
            user = await self.db.get_user(qq_id)
            if not user:
                return {
                    "success": False,
                    "message": "您尚未绑定力扣账号"
                }
            
            records = await self.db.get_user_recent_records(qq_id, days)
            
            # 统计信息
            total_days = days
            active_days = len(records)
            total_problems = sum(record["accepted_count"] for record in records)
            
            return {
                "success": True,
                "data": {
                    "username": user["leetcode_id"],
                    "days": total_days,
                    "active_days": active_days,
                    "total_problems": total_problems,
                    "average_daily": round(total_problems / max(active_days, 1), 2),
                    "records": records
                }
            }
            
        except Exception as e:
            logger.error(f"获取用户近期表现失败: {e}")
            return {
                "success": False,
                "message": "获取数据时出现错误，请稍后重试"
            }
    
    async def get_weekly_summary(self, weeks_back: int = 0) -> Dict:
        """获取每周总结数据"""
        try:
            # 计算日期范围（过去7天）
            from datetime import date, timedelta
            
            end_date = date.today() - timedelta(days=weeks_back * 7)
            start_date = end_date - timedelta(days=6)
            
            start_date_str = start_date.strftime("%Y-%m-%d")
            end_date_str = end_date.strftime("%Y-%m-%d")
            
            # 获取排行榜数据
            leaderboard = await self.db.get_weekly_leaderboard(start_date_str, end_date_str)
            
            # 获取用户周统计
            user_stats = await self.db.get_user_weekly_stats(start_date_str, end_date_str)
            
            # 获取所有用户（用于计算参与率）
            all_users = await self.db.get_all_active_users()
            
            # 计算统计数据
            total_users = len(all_users)
            active_users = len([u for u in user_stats if u["active_days"] > 0])
            total_problems = sum(u["total_problems"] for u in user_stats)
            
            # 计算平均数据
            avg_problems_per_user = round(total_problems / max(active_users, 1), 2)
            participation_rate = round(active_users / max(total_users, 1) * 100, 1)
            
            # 找出最活跃的用户
            most_active_user = None
            if user_stats:
                most_active_user = max(user_stats, key=lambda x: x["active_days"])
            
            # 找出单日最高的用户
            daily_champion = None
            if user_stats:
                daily_champion = max(user_stats, key=lambda x: x["max_daily_problems"])
            
            return {
                "success": True,
                "data": {
                    "period": f"{start_date_str} 至 {end_date_str}",
                    "start_date": start_date_str,
                    "end_date": end_date_str,
                    "leaderboard": leaderboard,
                    "statistics": {
                        "total_users": total_users,
                        "active_users": active_users,
                        "total_problems": total_problems,
                        "avg_problems_per_user": avg_problems_per_user,
                        "participation_rate": participation_rate,
                        "most_active_user": most_active_user,
                        "daily_champion": daily_champion
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"获取每周总结失败: {e}")
            return {
                "success": False,
                "message": "获取每周总结数据时出现错误，请稍后重试"
            }