# eff-lc-bot

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python" alt="Python Version">
  <img src="https://img.shields.io/badge/Framework-Lagrange.Python-green?logo=python" alt="Lagrange.Python">
  <img src="https://img.shields.io/badge/Deployment-Docker-blue?logo=docker" alt="Docker">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
</p>

一个基于 `lagrange-python` 的 QQ 机器人，旨在帮助 QQ 群友监督彼此的力扣（LeetCode）刷题进度。它能定时获取群成员的刷题记录，自动提醒未完成任务的成员，并生成每日总结报告。

## ✨ 主要功能

- **用户绑定**: 用户可通过命令将自己的 QQ 号与力扣账号绑定。
- **智能定时任务**:
    - **每日检查**: 机器人定时（可配置，默认22:00）检查所有已绑定用户当天是否有通过（Accepted）的提交记录。
    - **自动提醒**: 在每日检查前30分钟自动提醒未刷题的成员。
    - **每周总结**: 每周定时生成刷题统计报告和排行榜。
- **实时报告**:
    - **每日总结**: 自动发送当日已刷题和未刷题的成员名单。
    - **手动触发**: 支持通过指令手动触发各类统计报告。
- **便捷查询**:
    - `/每日一题`: 获取力扣当天的每日一题信息。
    - `/查询 [力扣ID]`: 查询指定用户的力扣统计数据。
    - `/今日战况`: 查看今天大家的刷题情况。

## 🚀 技术栈

- **核心框架**: [lagrange-python](https://github.com/LagrangeDev/lagrange-python)
- **数据库**: SQLAlchemy + aiosqlite
- **定时任务**: APScheduler
- **HTTP请求**: aiohttp
- **部署**: Docker & Docker Compose

## 🔧 部署指南 (推荐使用 Docker)

使用 Docker Compose 是部署本项目的最佳方式，它能一键启动所有服务。

### 1. 先决条件

- [Git](https://git-scm.com/)
- [Docker](https://www.docker.com/get-started)
- [Docker Compose](https://docs.docker.com/compose/install/)

### 2. 克隆并配置项目

```bash
# 克隆本项目
git clone https://github.com/your-username/your-repo-name.git
cd your-repo-name

# 创建环境变量配置文件
# 如果有.env.example文件，可以复制它：
# cp .env.example .env
# 或者直接创建新的.env文件：
touch .env

# 使用你喜欢的编辑器编辑 .env 文件
nano .env
```

### 3. 配置 `.env` 文件

请打开 `.env` 文件并填入以下配置信息:

#### **必填配置**
- `QQ_UIN`: 你用作机器人的QQ号
- `GROUP_ID`: 你需要机器人进行监控和发送通知的QQ群号
- `LEETCODE_SESSION`: 你的力扣中国站 Cookie 中的 `LEETCODE_SESSION` 值
- `CSRFTOKEN`: 你的力扣中国站 Cookie 中的 `csrftoken` 值

#### **定时任务配置（可选）**
- `DAILY_CHECK_HOUR`: 每日检查时间（小时，24小时制，默认22）
- `DAILY_CHECK_MINUTE`: 每日检查时间（分钟，默认0）
- `WEEKLY_SUMMARY_DAY`: 每周总结日期（0=周一，1=周二...6=周日，默认0）
- `WEEKLY_SUMMARY_HOUR`: 每周总结时间（小时，默认9）
- `WEEKLY_SUMMARY_MINUTE`: 每周总结时间（分钟，默认0）

#### **其他配置（可选）**
- `DATABASE_URL`: 数据库连接URL（默认使用SQLite）
- `LOG_LEVEL`: 日志级别（默认INFO）

> **⚠️ 重要提示**: 机器人运行在Docker容器中，使用中国标准时间（CST），无需手动调整时区。

### 4. 启动服务

在项目根目录下，执行以下命令：

```bash
# --no-cache 确保使用最新的依赖配置，首次启动或更新依赖后推荐使用
docker compose build --no-cache

# 以后台模式启动服务
docker compose up -d
```

### 5. 首次登录 (扫码)

机器人需要通过扫码来首次登录。

1.  **查看服务日志**:
    ```bash
    docker compose logs -f bot
    ```

2.  **找到二维码**:
    首次启动时，`lagrange-python` 会在 `lagrange` 目录下生成一个 `qr.png` 文件。日志中会显示提示信息 `Please scan the QR code to login.`

3.  **扫码登录**:
    - 在你的文件浏览器中，进入项目的 `lagrange` 目录。
    - 打开 `qr.png` 图片。
    - 使用你登录着**机器人QQ号**的手机QQ扫描该二维码，并确认登录。

登录成功后，机器人即正式上线！后续重启将自动使用 session 文件登录，无需再次扫码。

## 🤖 机器人指令

| 指令 | 描述 | 示例 |
| :--- | :--- | :--- |
| `/绑定 [力扣ID]` | 将你的 QQ 与指定的力扣 ID 绑定 | `/绑定 ziyan137` |
| `/解绑` | 解除当前 QQ 的力扣绑定 | `/解绑` |
| `/今日战况` | 手动触发查看今天大家的刷题情况 | `/今日战况` |
| `/每日一题` | 获取力扣官方的每日一题信息 | `/每日一题` |
| `/查询 [力扣ID]` | 查询指定用户的统计数据（不带ID则查询自己） | `/查询 ziyan137` |
| `/上周总结` | 查看上周的刷题排行榜和统计 | `/上周总结` |
| `/帮助` | 查看所有可用指令 | `/帮助` |

## ⏰ 自动定时功能

机器人会自动执行以下定时任务：

- **每日提醒**: 在每日检查前30分钟提醒未刷题的成员
- **每日检查**: 在设定时间检查所有绑定用户的刷题情况，并发送总结
- **每周总结**: 在设定时间生成上周的刷题统计和排行榜

> 所有时间都基于中国标准时间（CST）执行。

## 📁 项目结构

```
.
├── bot/                  # Python 机器人代码
│   ├── services/         # 业务逻辑服务 (LeetCode, User等)
│   ├── database/         # 数据库模型和连接
│   ├── handlers/         # 消息处理器和定时任务处理器
│   └── config.py         # 配置文件
├── data/                 # SQLite数据库文件存放目录
├── lagrange/             # Lagrange 的 session 和二维码存放目录
├── leetcode-query/       # LeetCode API 查询服务
├── .env                  # 环境变量配置文件
├── .env.example          # 环境变量配置文件（示例）
├── docker-compose.yml    # Docker 服务编排文件
├── Dockerfile            # 机器人服务的 Dockerfile
├── requirements.txt      # Python 依赖列表
└── README.md             # 项目说明文档
```

## 🛠️ 故障排除

### 定时任务不工作
1. **检查时区配置**：机器人使用中国标准时间（CST），确保 `.env` 中的时间设置正确
2. **查看日志**：使用 `docker compose logs bot` 查看是否有错误信息
3. **验证任务状态**：日志中会显示 "已添加每日检查任务" 等信息

### QQ登录问题
1. **二维码过期**：重新启动服务生成新的二维码
2. **网络连接**：确保服务器网络正常，能够访问QQ服务器
3. **清除缓存**：删除 `lagrange` 目录下的文件，重新扫码登录

### 力扣数据获取失败
1. **Cookie过期**：重新获取 `LEETCODE_SESSION` 和 `CSRFTOKEN`
2. **API服务状态**：检查 `leetcode-query` 服务是否正常运行
3. **网络访问**：确保能够正常访问力扣中国站

### 常用调试命令
```bash
# 查看所有服务状态
docker compose ps

# 查看机器人日志
docker compose logs -f bot

# 查看API服务日志  
docker compose logs -f leetcode-query

# 重启服务
docker compose restart

# 完全重新构建
docker compose down && docker compose up --build
```

## 🤝 贡献

欢迎提交 Pull Requests 或 Issues 来改进这个项目！

如果您在使用过程中遇到问题，请：
1. 查看上方的故障排除部分
2. 检查 GitHub Issues 是否有类似问题
3. 创建新的 Issue 并提供详细的错误信息和日志

## 📄 开源许可

本项目使用 [MIT License](LICENSE) 开源。
