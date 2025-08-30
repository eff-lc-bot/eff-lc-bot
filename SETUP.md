# 项目设置指南

## 🚀 快速开始

### 1. 环境准备

确保你的系统已安装：
- Python 3.10+
- Docker & Docker Compose
- Git

### 2. 项目配置

#### 2.1 克隆项目并配置环境变量

```bash
# 克隆项目
git clone <your-repo-url>
cd eff-lc-bot

# 复制环境变量文件
cp .env.example .env
```

#### 2.2 配置 `.env` 文件

编辑 `.env` 文件，填入以下必要信息：

```bash
# 力扣相关配置
LEETCODE_SESSION=你的力扣session值
CSRFTOKEN=你的力扣csrf token

# 飞书相关配置（可选）
FEISHU_APP_ID=你的飞书应用ID
FEISHU_APP_SECRET=你的飞书应用密钥
FEISHU_SHEET_TOKEN=你的飞书表格token

# QQ群配置
GROUP_ID=你要监控的QQ群号

# 其他配置保持默认即可
```

#### 2.3 配置 Go-CQHttp

```bash
cd gocqhttp
cp config.example.yml config.yml
# 编辑 config.yml，修改 uin 为你的机器人QQ号
vim config.yml
cd ..
```

### 3. 获取力扣 Cookie

1. 打开浏览器，登录 [力扣中国站](https://leetcode.cn)
2. 按F12打开开发者工具
3. 切换到 Network 标签页
4. 刷新页面
5. 找到任意一个请求，查看 Request Headers
6. 复制 `Cookie` 中的 `LEETCODE_SESSION` 和 `csrftoken` 值

### 4. 配置飞书应用（可选）

如果需要数据同步到飞书表格：

1. 在飞书开发者后台创建自建应用
2. 获取 App ID 和 App Secret
3. 创建一个飞书电子表格
4. 获取表格的 token（URL中的标识符）

### 5. 启动项目

#### 使用 Docker（推荐）

```bash
# 构建并启动服务
docker compose up --build -d

# 查看日志（首次需要扫码登录）
docker compose logs -f gocqhttp
```

#### 本地开发

```bash
# 安装依赖
pip install -e .

# 启动机器人
python start.py
```

### 6. 机器人登录

首次启动时，查看 gocqhttp 的日志获取二维码：

```bash
docker compose logs -f gocqhttp
```

使用机器人QQ扫码登录即可。

## 🤖 使用指南

### 用户命令

- `/绑定 [力扣ID]` - 绑定力扣账号
- `/解绑` - 解绑当前账号
- `/每日一题` - 获取每日一题
- `/查询 [力扣ID]` - 查询用户统计（可省略ID查询自己）
- `/今日战况` - 查看今天刷题情况
- `/上周总结` - 查看上周排行榜

### 自动功能

- 每日22:00自动检查刷题情况并提醒
- 每周一09:00生成上周排行榜
- 自动同步数据到飞书表格（如果配置了）

## 🔧 故障排除

### 常见问题

1. **机器人无法连接**
   - 检查 Go-CQHttp 配置中的 universal 地址
   - 确保防火墙允许相应端口

2. **力扣数据获取失败**
   - 检查 LEETCODE_SESSION 和 CSRFTOKEN 是否正确
   - Cookie 可能已过期，需要重新获取

3. **飞书同步失败**
   - 检查飞书应用配置
   - 确保表格权限正确

### 日志查看

```bash
# 查看机器人日志
docker compose logs -f bot

# 查看 Go-CQHttp 日志
docker compose logs -f gocqhttp
``` 