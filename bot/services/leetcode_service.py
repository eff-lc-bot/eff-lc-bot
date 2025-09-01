import aiohttp
import json
import asyncio
from typing import Dict, List, Optional
from datetime import datetime, date
from loguru import logger


class LeetCodeService:
    """力扣API服务类"""
    
    def __init__(self, session: str, csrf_token: str):
        self.base_url = "https://leetcode.cn"
        self.session_cookie = session
        self.csrf_token = csrf_token
        self.session = None
        
    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": f"{self.base_url}/",
            "Cookie": f"LEETCODE_SESSION={self.session_cookie}; csrftoken={self.csrf_token}",
            "X-CSRFToken": self.csrf_token,
            "Content-Type": "application/json",
        }
    
    async def _make_graphql_request(self, query: str, variables: Dict = None) -> Optional[Dict]:
        """发送GraphQL请求"""
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        payload = {
            "query": query,
            "variables": variables or {}
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/graphql/",
                json=payload,
                headers=self._get_headers(),
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"GraphQL请求失败: HTTP {response.status}")
                    return None
        except asyncio.TimeoutError:
            logger.error("GraphQL请求超时")
            return None
        except Exception as e:
            logger.error(f"GraphQL请求异常: {e}")
            return None
    
    async def get_user_submissions(self, username: str, target_date: date = None) -> Dict:
        """获取用户的提交记录"""
        if target_date is None:
            target_date = date.today()
        
        # 获取用户最近的AC提交
        query = """
        query recentAcSubmissions($username: String!) {
            recentAcSubmissionList(username: $username) {
                id
                title
                titleSlug
                timestamp
            }
        }
        """
        
        data = await self._make_graphql_request(query, {"username": username})
        if not data or "data" not in data:
            return {"error": "获取提交记录失败", "username": username}
        
        submissions = data.get("data", {}).get("recentAcSubmissionList", [])
        if not submissions:
            return {
                "username": username,
                "date": target_date.strftime("%Y-%m-%d"),
                "submissions": [],
                "count": 0
            }
        
        # 筛选指定日期的提交
        daily_submissions = []
        for submission in submissions:
            try:
                submission_timestamp = int(submission["timestamp"])
                submission_date = datetime.fromtimestamp(submission_timestamp).date()
                
                if submission_date == target_date:
                    daily_submissions.append({
                        "id": submission["id"],
                        "title": submission["title"],
                        "titleSlug": submission["titleSlug"],
                        "timestamp": submission_timestamp
                    })
            except (ValueError, TypeError) as e:
                logger.warning(f"解析提交时间戳失败: {e}")
                continue
        
        return {
            "username": username,
            "date": target_date.strftime("%Y-%m-%d"),
            "submissions": daily_submissions,
            "count": len(daily_submissions)
        }
    
    async def get_daily_problem(self) -> Dict:
        """获取每日一题信息"""
        query = """
        query questionOfToday {
            todayRecord {
                question {
                    questionFrontendId
                    title
                    titleSlug
                    difficulty
                    content
                }
                date
            }
        }
        """
        
        data = await self._make_graphql_request(query)
        if not data or "data" not in data:
            return {"error": "获取每日一题失败"}
        
        today_record = data.get("data", {}).get("todayRecord")
        if not today_record or len(today_record) == 0:
            return {"error": "今日暂无每日一题"}
        
        question_data = today_record[0]
        question = question_data["question"]
        
        # 难度映射
        difficulty_map = {
            "Easy": "简单",
            "Medium": "中等", 
            "Hard": "困难"
        }
        
        return {
            "id": question["questionFrontendId"],
            "title": question["title"],
            "slug": question["titleSlug"],
            "difficulty": difficulty_map.get(question["difficulty"], question["difficulty"]),
            "url": f"{self.base_url}/problems/{question['titleSlug']}/",
            "date": question_data.get("date", "")
        }
    
    async def get_user_stats(self, username: str) -> Dict:
        """获取用户的统计信息"""
        query = """
        query userProfile($username: String!) {
            userProfile(username: $username) {
                username
                profile {
                    realName
                    userAvatar
                    ranking
                }
                submitStats {
                    acSubmissionNum {
                        difficulty
                        count
                        submissions
                    }
                    totalSubmissionNum {
                        difficulty
                        count
                        submissions
                    }
                }
            }
        }
        """
        
        data = await self._make_graphql_request(query, {"username": username})
        if not data or "data" not in data:
            return {"error": "获取用户统计信息失败", "username": username}
        
        user_data = data.get("data", {}).get("userProfile")
        if not user_data:
            return {"error": "用户不存在或数据获取失败", "username": username}
        
        submit_stats = user_data.get("submitStats", {})
        ac_stats = submit_stats.get("acSubmissionNum", [])
        
        # 计算各难度题目数量
        stats = {"Easy": 0, "Medium": 0, "Hard": 0}
        for stat in ac_stats:
            difficulty = stat.get("difficulty", "")
            if difficulty in stats:
                stats[difficulty] = stat.get("count", 0)
        
        profile = user_data.get("profile", {})
        
        return {
            "username": username,
            "real_name": profile.get("realName", ""),
            "avatar": profile.get("userAvatar", ""),
            "ranking": profile.get("ranking", 0),
            "total_solved": sum(stats.values()),
            "easy_solved": stats["Easy"],
            "medium_solved": stats["Medium"],
            "hard_solved": stats["Hard"]
        }
    
    async def check_user_exists(self, username: str) -> bool:
        """检查用户是否存在"""
        try:
            result = await self.get_user_stats(username)
            return "error" not in result
        except Exception as e:
            logger.error(f"检查用户存在性失败: {e}")
            return False
    
    async def get_submission_calendar(self, username: str, year: int = None) -> Dict:
        """获取用户提交日历数据"""
        if year is None:
            year = datetime.now().year
            
        query = """
        query userProfile($username: String!) {
            userProfile(username: $username) {
                username
                submissionCalendar
            }
        }
        """
        
        data = await self._make_graphql_request(query, {"username": username})
        if not data or "data" not in data:
            return {"error": "获取提交日历失败", "username": username}
        
        user_data = data.get("data", {}).get("userProfile")
        if not user_data:
            return {"error": "用户不存在", "username": username}
        
        calendar_data = user_data.get("submissionCalendar", "")
        if not calendar_data:
            return {"username": username, "calendar": {}}
        
        try:
            # 解析提交日历数据
            calendar_dict = json.loads(calendar_data)
            return {"username": username, "calendar": calendar_dict}
        except json.JSONDecodeError as e:
            logger.error(f"解析提交日历数据失败: {e}")
            return {"error": "提交日历数据格式错误", "username": username}