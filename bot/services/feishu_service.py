import aiohttp
import json
import os
from typing import Dict, List
from datetime import datetime


class FeishuService:
    """飞书API服务类"""
    
    def __init__(self):
        self.app_id = os.getenv("FEISHU_APP_ID", "")
        self.app_secret = os.getenv("FEISHU_APP_SECRET", "")
        self.sheet_token = os.getenv("FEISHU_SHEET_TOKEN", "")
        self.base_url = "https://open.feishu.cn/open-apis"
        self._access_token = None
        self._token_expires_at = None
    
    async def get_access_token(self) -> str:
        """获取访问令牌"""
        if (self._access_token and self._token_expires_at and 
            datetime.now().timestamp() < self._token_expires_at):
            return self._access_token
        
        url = f"{self.base_url}/auth/v3/tenant_access_token/internal"
        payload = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("code") == 0:
                            self._access_token = data["tenant_access_token"]
                            self._token_expires_at = datetime.now().timestamp() + data["expire"] - 300  # 提前5分钟刷新
                            return self._access_token
            return ""
        except Exception as e:
            print(f"获取飞书访问令牌失败: {e}")
            return ""
    
    async def append_data_to_sheet(self, data: List[List[str]]) -> bool:
        """向飞书表格追加数据"""
        token = await self.get_access_token()
        if not token:
            return False
        
        url = f"{self.base_url}/sheets/v4/spreadsheets/{self.sheet_token}/values_append"
        
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8"
        }
        
        payload = {
            "valueRange": {
                "values": data
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result.get("code") == 0
            return False
        except Exception as e:
            print(f"飞书表格数据追加失败: {e}")
            return False
    
    async def sync_daily_data(self, daily_records: List[Dict]) -> bool:
        """同步每日数据到飞书表格"""
        if not daily_records:
            return True
        
        # 准备数据格式：[日期, QQ号, 力扣ID, AC数量, 题目列表]
        data_rows = []
        for record in daily_records:
            row = [
                record.get("date", ""),
                record.get("qq_id", ""),
                record.get("leetcode_id", ""),
                str(record.get("accepted_count", 0)),
                record.get("problems_solved", "")
            ]
            data_rows.append(row)
        
        return await self.append_data_to_sheet(data_rows) 