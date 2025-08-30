from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload
from typing import List, Optional, Dict
from datetime import date, datetime
import json

from bot.database import get_session, User, DailyRecord


class UserService:
    """用户服务类"""
    
    @staticmethod
    async def bind_user(qq_id: str, leetcode_id: str) -> Dict[str, str]:
        """绑定用户QQ号与力扣ID"""
        async with get_session() as session:
            try:
                # 检查是否已经绑定
                result = await session.execute(
                    select(User).where(User.qq_id == qq_id)
                )
                existing_user = result.scalar_one_or_none()
                
                if existing_user:
                    # 更新绑定
                    existing_user.leetcode_id = leetcode_id
                    existing_user.updated_at = datetime.now()
                    existing_user.is_active = True
                    await session.commit()
                    return {"status": "success", "message": f"更新绑定成功！QQ {qq_id} -> 力扣 {leetcode_id}"}
                else:
                    # 新建绑定
                    new_user = User(
                        qq_id=qq_id,
                        leetcode_id=leetcode_id
                    )
                    session.add(new_user)
                    await session.commit()
                    return {"status": "success", "message": f"绑定成功！QQ {qq_id} -> 力扣 {leetcode_id}"}
                    
            except Exception as e:
                await session.rollback()
                return {"status": "error", "message": f"绑定失败：{str(e)}"}
    
    @staticmethod
    async def unbind_user(qq_id: str) -> Dict[str, str]:
        """解绑用户"""
        async with get_session() as session:
            try:
                result = await session.execute(
                    select(User).where(User.qq_id == qq_id)
                )
                user = result.scalar_one_or_none()
                
                if user:
                    user.is_active = False
                    await session.commit()
                    return {"status": "success", "message": "解绑成功！"}
                else:
                    return {"status": "error", "message": "未找到绑定记录"}
                    
            except Exception as e:
                await session.rollback()
                return {"status": "error", "message": f"解绑失败：{str(e)}"}
    
    @staticmethod
    async def get_all_active_users() -> List[User]:
        """获取所有活跃用户"""
        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.is_active == True)
            )
            return result.scalars().all()
    
    @staticmethod
    async def get_user_by_qq(qq_id: str) -> Optional[User]:
        """根据QQ号获取用户"""
        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.qq_id == qq_id, User.is_active == True)
            )
            return result.scalar_one_or_none()
    
    @staticmethod
    async def save_daily_record(qq_id: str, leetcode_id: str, target_date: date, 
                               submissions_count: int, accepted_count: int, 
                               problems_solved: List[str], has_daily_problem: bool = False):
        """保存每日记录"""
        async with get_session() as session:
            try:
                date_str = target_date.strftime("%Y-%m-%d")
                
                # 检查是否已有记录
                result = await session.execute(
                    select(DailyRecord).where(
                        DailyRecord.qq_id == qq_id,
                        DailyRecord.date == date_str
                    )
                )
                existing_record = result.scalar_one_or_none()
                
                if existing_record:
                    # 更新记录
                    existing_record.submissions_count = submissions_count
                    existing_record.accepted_count = accepted_count
                    existing_record.problems_solved = json.dumps(problems_solved, ensure_ascii=False)
                    existing_record.has_daily_problem = has_daily_problem
                else:
                    # 新建记录
                    new_record = DailyRecord(
                        qq_id=qq_id,
                        leetcode_id=leetcode_id,
                        date=date_str,
                        submissions_count=submissions_count,
                        accepted_count=accepted_count,
                        problems_solved=json.dumps(problems_solved, ensure_ascii=False),
                        has_daily_problem=has_daily_problem
                    )
                    session.add(new_record)
                
                await session.commit()
                return True
            except Exception as e:
                await session.rollback()
                return False
    
    @staticmethod
    async def get_daily_records(target_date: date) -> List[DailyRecord]:
        """获取指定日期的所有记录"""
        async with get_session() as session:
            date_str = target_date.strftime("%Y-%m-%d")
            result = await session.execute(
                select(DailyRecord).where(DailyRecord.date == date_str)
            )
            return result.scalars().all() 