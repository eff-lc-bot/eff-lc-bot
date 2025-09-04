import aiohttp
import json
import asyncio
import os
from typing import Dict, List, Optional
from datetime import datetime, date
from loguru import logger


class LeetCodeService:
    """力扣API服务类 - 使用本地API服务"""
    
    def __init__(self, session: str = None, csrf_token: str = None):
        # 使用本地API服务
        self.api_base_url = os.getenv("LEETCODE_API_URL", "http://localhost:8000")
        self.session = None
        
    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()
    
    async def _make_api_request(self, endpoint: str) -> Optional[Dict]:
        """发送API请求"""
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        try:
            url = f"{self.api_base_url}{endpoint}"
            logger.info(f"正在请求本地API: {url}")
            
            async with self.session.get(
                url,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.debug(f"API响应成功: {endpoint}")
                    return data
                else:
                    response_text = await response.text()
                    logger.error(f"API请求失败: HTTP {response.status}")
                    logger.error(f"响应内容: {response_text}")
                    return None
        except asyncio.TimeoutError:
            logger.error("API请求超时")
            return None
        except Exception as e:
            logger.error(f"API请求异常: {e}")
            return None
    
    async def get_user_submissions(self, username: str, target_date: date = None) -> Dict:
        """获取用户的提交记录"""
        if target_date is None:
            target_date = date.today()
            
        try:
            # 获取用户最近提交记录
            data = await self._make_api_request(f"/user/{username}/submissions")
            if not data:
                return {"error": "获取提交记录失败", "username": username}
            
            # 解析提交记录，筛选今日提交
            daily_submissions = []  # 存储去重后的提交记录
            # 用于跟踪已添加的题目，确保每道题只算一次
            added_problems = set()
            # 统计总的正确提交次数（不去重）
            total_ac_count = 0
            
            # 处理API返回的提交数据 (LeetCode-Query返回的是RecentSubmission数组)
            submissions = data if isinstance(data, list) else []
            
            for submission in submissions:
                try:
                    # 解析时间戳 (LeetCode-Query返回的是submitTime字段)
                    submit_time = submission.get("submitTime", 0)
                    timestamp = int(submit_time)
                    submission_date = datetime.fromtimestamp(timestamp).date()
                    
                    # 获取题目信息 (在question对象中)
                    question = submission.get("question", {})
                    title_slug = question.get("titleSlug", "")
                    
                    # recent_submissions返回的都是AC的提交，所以无需检查状态
                    # 只需要筛选指定日期的提交
                    if submission_date == target_date:
                        # 增加总的正确提交次数
                        total_ac_count += 1
                        
                        # 如果是该题当天的首次提交，则添加到去重列表
                        if title_slug not in added_problems:
                            added_problems.add(title_slug)
                            daily_submissions.append({
                                "title": question.get("title", ""),
                                "titleSlug": title_slug,
                                "timestamp": timestamp,
                                "status": "Accepted",  # recent_submissions都是AC提交
                                "lang": submission.get("lang", ""),
                                "submissionId": submission.get("submissionId", "")
                            })
                            
                except (ValueError, TypeError, KeyError) as e:
                    logger.warning(f"解析提交记录失败: {e}")
                    continue
            
            return {
                "username": username,
                "date": target_date.strftime("%Y-%m-%d"),
                "submissions": daily_submissions,  # 去重后的提交记录
                "count": len(daily_submissions),  # 去重后的题目数量
                "total_ac_count": total_ac_count  # 总的正确提交次数（不去重）
            }
            
        except Exception as e:
            logger.error(f"获取用户提交记录失败: {e}")
            return {"error": "获取提交记录失败", "username": username}
    
    async def get_daily_problem(self) -> Dict:
        """获取每日一题信息"""
        try:
            data = await self._make_api_request("/daily")
            if not data:
                return {"error": "获取每日一题失败"}
                
            # 根据LeetCode-Query API的DailyChallenge结构提取信息
            question_data = data.get("question", {})
            
            # 难度映射
            difficulty_map = {
                "Easy": "简单",
                "Medium": "中等", 
                "Hard": "困难"
            }
            
            return {
                "id": question_data.get("questionFrontendId", ""),
                "title": question_data.get("title", ""),
                "slug": question_data.get("titleSlug", ""),
                "difficulty": difficulty_map.get(question_data.get("difficulty", ""), question_data.get("difficulty", "")),
                "url": f"https://leetcode.cn/problems/{question_data.get('titleSlug', '')}/",
                "date": data.get("date", datetime.now().strftime("%Y-%m-%d")),
                "link": data.get("link", "")
            }
            
        except Exception as e:
            logger.error(f"获取每日一题失败: {e}")
            return {"error": "获取每日一题失败"}
    
    async def get_user_stats(self, username: str) -> Dict:
        """获取用户的统计信息"""
        try:
            data = await self._make_api_request(f"/user/{username}")
            if not data:
                return {"error": "获取用户统计信息失败", "username": username}
            
            # 适配实际的LeetCode-Query API响应格式
            public_profile = data.get("userProfilePublicProfile")
            question_progress = data.get("userProfileUserQuestionProgress")
            
            if not public_profile or not question_progress:
                return {"error": "用户不存在或数据获取失败", "username": username}
            
            # 提取个人信息
            profile = public_profile.get("profile", {})
            
            # 解析AC题目统计
            accepted_questions = question_progress.get("numAcceptedQuestions", [])
            stats = {"EASY": 0, "MEDIUM": 0, "HARD": 0}
            
            for stat in accepted_questions:
                difficulty = stat.get("difficulty")
                if difficulty in stats:
                    stats[difficulty] = stat.get("count", 0)
            
            return {
                "username": profile.get("userSlug", username),
                "real_name": profile.get("realName", ""),
                "avatar": profile.get("userAvatar", ""),
                "ranking": public_profile.get("siteRanking", 0),
                "total_solved": sum(stats.values()),
                "easy_solved": stats["EASY"],
                "medium_solved": stats["MEDIUM"],
                "hard_solved": stats["HARD"]
            }
            
        except Exception as e:
            logger.error(f"获取用户统计信息失败: {e}")
            return {"error": "获取用户统计信息失败", "username": username}
    
    async def check_user_exists(self, username: str) -> bool:
        """检查用户是否存在"""
        try:
            data = await self._make_api_request(f"/user/{username}")
            # 如果API返回了数据且包含用户profile信息，则用户存在
            return (data is not None and 
                    data.get("userProfilePublicProfile") is not None and
                    data.get("userProfileUserQuestionProgress") is not None)
        except Exception as e:
            logger.error(f"检查用户存在性失败: {e}")
            return False
    
    async def get_submission_calendar(self, username: str, year: int = None) -> Dict:
        """获取用户提交日历数据 - 暂不支持"""
        return {
            "username": username,
            "calendar": {}
        }