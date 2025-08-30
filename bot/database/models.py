from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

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