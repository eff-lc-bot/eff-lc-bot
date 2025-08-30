from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, Event, MessageEvent
from nonebot.params import CommandArg
from nonebot.plugin import PluginMetadata
from nonebot.message import Message

from bot.services import UserService

__plugin_meta__ = PluginMetadata(
    name="用户绑定",
    description="处理用户绑定和解绑力扣账号",
    usage="""
    /绑定 [力扣ID] - 绑定力扣账号
    /解绑 - 解绑当前账号
    """,
)

# 绑定命令
bind_command = on_command("绑定", priority=5, block=True)

@bind_command.handle()
async def handle_bind(bot: Bot, event: MessageEvent, args: Message = CommandArg()):
    """处理绑定命令"""
    leetcode_id = args.extract_plain_text().strip()
    
    if not leetcode_id:
        await bind_command.finish("请输入力扣ID，格式：/绑定 [力扣ID]")
    
    qq_id = str(event.user_id)
    result = await UserService.bind_user(qq_id, leetcode_id)
    
    await bind_command.finish(result["message"])


# 解绑命令
unbind_command = on_command("解绑", priority=5, block=True)

@unbind_command.handle()
async def handle_unbind(bot: Bot, event: MessageEvent):
    """处理解绑命令"""
    qq_id = str(event.user_id)
    result = await UserService.unbind_user(qq_id)
    
    await unbind_command.finish(result["message"]) 