import aiohttp
import json
from typing import Dict, List, Optional
from datetime import datetime, date
import os


class LeetCodeService:
    """力扣API服务类"""
    
    def __init__(self):
        self.base_url = "https://leetcode.cn"
        self.session_cookie = os.getenv("LEETCODE_SESSION", "")
        self.csrf_token = os.getenv("CSRFTOKEN", "")
        
    async def get_user_submissions(self, username: str, target_date: date = None) -> Dict:
        """获取用户的提交记录"""
        if target_date is None:
            target_date = date.today()
            
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": f"{self.base_url}/",
            "Cookie": f"LEETCODE_SESSION={self.session_cookie}; csrftoken={self.csrf_token}",
            "X-CSRFToken": self.csrf_token,
        }
        
        # 构建GraphQL查询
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
        
        payload = {
            "query": query,
            "variables": {"username": username}
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/graphql/",
                    json=payload,
                    headers=headers
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        submissions = data.get("data", {}).get("recentAcSubmissionList", [])
                        
                        # 筛选指定日期的提交
                        target_timestamp = int(target_date.strftime("%Y%m%d"))
                        daily_submissions = []
                        
                        for submission in submissions:
                            submission_date = datetime.fromtimestamp(int(submission["timestamp"])).date()
                            if submission_date == target_date:
                                daily_submissions.append(submission)
                        
                        return {
                            "username": username,
                            "date": target_date.strftime("%Y-%m-%d"),
                            "submissions": daily_submissions,
                            "count": len(daily_submissions)
                        }
                    else:
                        return {"error": f"HTTP {response.status}"}
        except Exception as e:
            return {"error": str(e)}
    
    async def get_daily_problem(self) -> Dict:
        """获取每日一题信息"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": f"{self.base_url}/",
        }
        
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
            }
        }
        """
        
        payload = {"query": query}
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/graphql/",
                    json=payload,
                    headers=headers
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        question_data = data.get("data", {}).get("todayRecord", [])
                        if question_data:
                            question = question_data[0]["question"]
                            return {
                                "id": question["questionFrontendId"],
                                "title": question["title"],
                                "slug": question["titleSlug"],
                                "difficulty": question["difficulty"],
                                "url": f"{self.base_url}/problems/{question['titleSlug']}/"
                            }
                    return {"error": "无法获取每日一题"}
        except Exception as e:
            return {"error": str(e)}
    
    async def get_user_stats(self, username: str) -> Dict:
        """获取用户的统计信息"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": f"{self.base_url}/",
        }
        
        query = """
        query userProfile($username: String!) {
            userProfile(username: $username) {
                username
                profile {
                    realName
                    aboutMe
                    userAvatar
                    location
                    gender
                    websites
                    skillTags
                    playgroundCount
                    asciiCode
                    medals {
                        name
                        year
                        month
                        category
                        hoverText
                        medal {
                            name
                            config {
                                iconGif
                                iconGifBackground
                            }
                        }
                    }
                    ranking
                    skillSet
                    starRating
                }
                submissionCalendar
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
        
        payload = {
            "query": query,
            "variables": {"username": username}
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/graphql/",
                    json=payload,
                    headers=headers
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        user_data = data.get("data", {}).get("userProfile", {})
                        if user_data:
                            submit_stats = user_data.get("submitStats", {})
                            ac_stats = submit_stats.get("acSubmissionNum", [])
                            
                            total_solved = sum(stat["count"] for stat in ac_stats)
                            easy_solved = next((stat["count"] for stat in ac_stats if stat["difficulty"] == "Easy"), 0)
                            medium_solved = next((stat["count"] for stat in ac_stats if stat["difficulty"] == "Medium"), 0)
                            hard_solved = next((stat["count"] for stat in ac_stats if stat["difficulty"] == "Hard"), 0)
                            
                            return {
                                "username": username,
                                "total_solved": total_solved,
                                "easy_solved": easy_solved,
                                "medium_solved": medium_solved,
                                "hard_solved": hard_solved,
                                "ranking": user_data.get("profile", {}).get("ranking", 0)
                            }
                    return {"error": "用户不存在或数据获取失败"}
        except Exception as e:
            return {"error": str(e)} 