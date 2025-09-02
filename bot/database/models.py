from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql import func
from datetime import datetime
import asyncio
import aiosqlite
from typing import List, Dict, Optional

Base = declarative_base()


class User(Base):
    """用户表 - 存储QQ号与力扣ID的绑定关系"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    qq_id = Column(String(20), unique=True, nullable=False, comment="QQ号")
    leetcode_id = Column(String(50), nullable=False, comment="力扣用户名")
    created_at = Column(DateTime, default=func.now(), comment="绑定时间")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="更新时间")
    is_active = Column(Boolean, default=True, comment="是否激活")

    def __repr__(self):
        return f"<User(qq_id={self.qq_id}, leetcode_id={self.leetcode_id})>"


class DailyRecord(Base):
    """每日记录表 - 存储用户每日的刷题记录"""
    __tablename__ = "daily_records"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    qq_id = Column(String(20), nullable=False, comment="QQ号")
    leetcode_id = Column(String(50), nullable=False, comment="力扣用户名")
    date = Column(String(10), nullable=False, comment="日期 YYYY-MM-DD")
    submissions_count = Column(Integer, default=0, comment="当日提交数")
    accepted_count = Column(Integer, default=0, comment="当日AC数")
    problems_solved = Column(Text, comment="当日解决的题目列表，JSON格式")
    has_daily_problem = Column(Boolean, default=False, comment="是否完成每日一题")
    created_at = Column(DateTime, default=func.now(), comment="创建时间")
    
    def __repr__(self):
        return f"<DailyRecord(qq_id={self.qq_id}, date={self.date}, ac_count={self.accepted_count})>"


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        # 提取SQLite文件路径
        if database_url.startswith("sqlite:///"):
            self.db_path = database_url[10:]  # 去掉 "sqlite:///" 前缀
        else:
            self.db_path = "data/bot.db"
    
    async def init_database(self):
        """初始化数据库"""
        # 创建表结构
        engine = create_engine(self.database_url, echo=False)
        Base.metadata.create_all(engine)
        engine.dispose()
    
    async def execute_query(self, query: str, params: tuple = ()) -> List[Dict]:
        """执行查询语句"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
    
    async def execute_update(self, query: str, params: tuple = ()) -> int:
        """执行更新语句"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(query, params)
            await db.commit()
            return cursor.rowcount
    
    # 用户相关操作
    async def add_user(self, qq_id: str, leetcode_id: str) -> bool:
        """添加用户绑定"""
        query = """
        INSERT OR REPLACE INTO users (qq_id, leetcode_id, created_at, updated_at, is_active)
        VALUES (?, ?, datetime('now'), datetime('now'), 1)
        """
        try:
            await self.execute_update(query, (qq_id, leetcode_id))
            return True
        except Exception as e:
            print(f"添加用户失败: {e}")
            return False
    
    async def remove_user(self, qq_id: str) -> bool:
        """移除用户绑定"""
        query = "UPDATE users SET is_active = 0, updated_at = datetime('now') WHERE qq_id = ?"
        try:
            count = await self.execute_update(query, (qq_id,))
            return count > 0
        except Exception as e:
            print(f"移除用户失败: {e}")
            return False
    
    async def get_user(self, qq_id: str) -> Optional[Dict]:
        """获取用户信息"""
        query = "SELECT * FROM users WHERE qq_id = ? AND is_active = 1"
        try:
            result = await self.execute_query(query, (qq_id,))
            return result[0] if result else None
        except Exception as e:
            print(f"获取用户失败: {e}")
            return None
    
    async def get_all_active_users(self) -> List[Dict]:
        """获取所有活跃用户"""
        query = "SELECT * FROM users WHERE is_active = 1 ORDER BY created_at"
        try:
            return await self.execute_query(query)
        except Exception as e:
            print(f"获取用户列表失败: {e}")
            return []
    
    async def get_user_by_leetcode_id(self, leetcode_id: str) -> Optional[Dict]:
        """根据力扣ID获取用户"""
        query = "SELECT * FROM users WHERE leetcode_id = ? AND is_active = 1"
        try:
            result = await self.execute_query(query, (leetcode_id,))
            return result[0] if result else None
        except Exception as e:
            print(f"获取用户失败: {e}")
            return None
    
    # 每日记录相关操作
    async def add_daily_record(self, qq_id: str, leetcode_id: str, date: str, 
                             accepted_count: int, problems_solved: str = "", 
                             has_daily_problem: bool = False) -> bool:
        """添加每日记录"""
        query = """
        INSERT OR REPLACE INTO daily_records 
        (qq_id, leetcode_id, date, accepted_count, problems_solved, has_daily_problem, created_at)
        VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
        """
        try:
            await self.execute_update(query, (qq_id, leetcode_id, date, accepted_count, problems_solved, has_daily_problem))
            return True
        except Exception as e:
            print(f"添加每日记录失败: {e}")
            return False
    
    async def get_daily_record(self, qq_id: str, date: str) -> Optional[Dict]:
        """获取指定用户和日期的每日记录"""
        query = "SELECT * FROM daily_records WHERE qq_id = ? AND date = ?"
        try:
            result = await self.execute_query(query, (qq_id, date))
            return result[0] if result else None
        except Exception as e:
            print(f"获取每日记录失败: {e}")
            return None
    
    async def get_daily_records_by_date(self, date: str) -> List[Dict]:
        """获取指定日期的所有记录"""
        query = "SELECT * FROM daily_records WHERE date = ?"
        try:
            return await self.execute_query(query, (date,))
        except Exception as e:
            print(f"获取每日记录失败: {e}")
            return []
    
    async def get_user_recent_records(self, qq_id: str, days: int = 7) -> List[Dict]:
        """获取用户最近几天的记录"""
        query = """
        SELECT * FROM daily_records 
        WHERE qq_id = ? AND date >= date('now', '-{} days')
        ORDER BY date DESC
        """.format(days)
        try:
            return await self.execute_query(query, (qq_id,))
        except Exception as e:
            print(f"获取用户历史记录失败: {e}")
            return []
    
    async def get_weekly_records(self, start_date: str, end_date: str) -> List[Dict]:
        """获取指定时间范围的所有记录"""
        query = """
        SELECT dr.*, u.leetcode_id 
        FROM daily_records dr
        JOIN users u ON dr.qq_id = u.qq_id
        WHERE dr.date >= ? AND dr.date <= ? AND u.is_active = 1
        ORDER BY dr.date DESC, dr.accepted_count DESC
        """
        try:
            return await self.execute_query(query, (start_date, end_date))
        except Exception as e:
            print(f"获取周记录失败: {e}")
            return []
    
    async def get_user_weekly_stats(self, start_date: str, end_date: str) -> List[Dict]:
        """获取用户周统计数据"""
        query = """
        SELECT 
            dr.qq_id,
            u.leetcode_id,
            SUM(dr.accepted_count) as total_problems,
            COUNT(CASE WHEN dr.accepted_count > 0 THEN 1 END) as active_days,
            COUNT(*) as total_days,
            AVG(dr.accepted_count) as avg_daily_problems,
            MAX(dr.accepted_count) as max_daily_problems
        FROM daily_records dr
        JOIN users u ON dr.qq_id = u.qq_id
        WHERE dr.date >= ? AND dr.date <= ? AND u.is_active = 1
        GROUP BY dr.qq_id, u.leetcode_id
        ORDER BY total_problems DESC, active_days DESC
        """
        try:
            return await self.execute_query(query, (start_date, end_date))
        except Exception as e:
            print(f"获取用户周统计失败: {e}")
            return []
    
    async def get_weekly_leaderboard(self, start_date: str, end_date: str) -> List[Dict]:
        """获取周排行榜数据"""
        query = """
        SELECT 
            dr.qq_id,
            u.leetcode_id,
            SUM(dr.accepted_count) as total_problems,
            COUNT(CASE WHEN dr.accepted_count > 0 THEN 1 END) as active_days,
            ROUND(AVG(CAST(dr.accepted_count AS FLOAT)), 2) as avg_daily_problems
        FROM daily_records dr
        JOIN users u ON dr.qq_id = u.qq_id
        WHERE dr.date >= ? AND dr.date <= ? AND u.is_active = 1
        GROUP BY dr.qq_id, u.leetcode_id
        HAVING total_problems > 0
        ORDER BY total_problems DESC, active_days DESC
        LIMIT 10
        """
        try:
            return await self.execute_query(query, (start_date, end_date))
        except Exception as e:
            print(f"获取排行榜失败: {e}")
            return []