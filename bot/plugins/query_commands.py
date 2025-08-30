from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, MessageEvent
from nonebot.params import CommandArg
from nonebot.plugin import PluginMetadata
from nonebot.message import Message

from bot.services import LeetCodeService, UserService

__plugin_meta__ = PluginMetadata(
    name="查询命令",
    description="处理各种查询命令",
    usage="""
    /每日一题 - 获取力扣每日一题
    /查询 [力扣ID] - 查询指定用户的统计数据
    """,
)

# 每日一题命令
daily_problem_command = on_command("每日一题", priority=5, block=True)

@daily_problem_command.handle()
async def handle_daily_problem(bot: Bot, event: MessageEvent):
    """处理每日一题查询"""
    leetcode_service = LeetCodeService()
    problem_data = await leetcode_service.get_daily_problem()
    
    if "error" in problem_data:
        await daily_problem_command.finish(f"获取每日一题失败：{problem_data['error']}")
    
    message = f"""📅 力扣每日一题

🔢 题号：{problem_data['id']}
📝 题目：{problem_data['title']}
⭐ 难度：{problem_data['difficulty']}
🔗 链接：{problem_data['url']}

加油刷题！💪"""
    
    await daily_problem_command.finish(message)


# 查询用户统计
query_user_command = on_command("查询", priority=5, block=True)

@query_user_command.handle()
async def handle_query_user(bot: Bot, event: MessageEvent, args: Message = CommandArg()):
    """处理用户查询命令"""
    leetcode_id = args.extract_plain_text().strip()
    
    if not leetcode_id:
        # 如果没有提供ID，查询自己的
        qq_id = str(event.user_id)
        user = await UserService.get_user_by_qq(qq_id)
        if not user:
            await query_user_command.finish("请先绑定力扣账号，或者指定要查询的力扣ID")
        leetcode_id = user.leetcode_id
    
    leetcode_service = LeetCodeService()
    stats = await leetcode_service.get_user_stats(leetcode_id)
    
    if "error" in stats:
        await query_user_command.finish(f"查询失败：{stats['error']}")
    
    message = f"""📊 {stats['username']} 的力扣数据

✅ 总解题数：{stats['total_solved']}
🟢 简单：{stats['easy_solved']}
🟡 中等：{stats['medium_solved']}
🔴 困难：{stats['hard_solved']}
🏆 排名：{stats['ranking'] if stats['ranking'] > 0 else '未上榜'}

继续加油！🚀"""
    
    await query_user_command.finish(message) 