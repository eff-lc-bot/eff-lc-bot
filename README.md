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
- **每日检查**: 机器人定时（可配置，如每天晚上22:00）检查所有已绑定用户当天是否有通过（Accepted）的提交记录。
- **自动提醒**: 定时在群聊中 `@` 当天还未刷题的成员，进行“友好”提醒。
- **生成报告**:
    - **每日总结**: 发送当日已刷题和未刷题的成员名单。
    - **手动触发**: 支持通过指令手动触发每日总结。
- **指令查询**:
    - `/每日一题`: 获取力扣当天的每日一题信息。
    - `/查询 [力扣ID]`: 查询指定用户的力扣统计数据。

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

# 1. 创建并编辑环境变量文件
# 根据示例文件创建一个 .env 文件
cp .env.example .env

# 使用你喜欢的编辑器打开 .env 文件
nano .env
```

### 3. 配置 `.env` 文件

请打开 `.env` 文件并填入以下**必填信息**:

- `LEETCODE_SESSION`: 你的力扣中国站 Cookie 中的 `LEETCODE_SESSION` 值。
- `CSRFTOKEN`: 你的力扣中国站 Cookie 中的 `csrftoken` 值。
- `QQ_UIN`: 你用作机器人的QQ号。
- `GROUP_ID`: 你需要机器人进行监控和发送通知的QQ群号。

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

## 🤖 如何使用 (机器人指令)

| 指令 | 描述 |
| :--- | :--- |
| `/绑定 [力扣ID]` | 将你的 QQ 与指定的力扣 ID 绑定。 |
| `/解绑` | 解除当前 QQ 的力扣绑定。 |
| `/今日战况` | 手动触发一次，查看今天大家的刷题情况。|
| `/上周总结` | (待实现) 手动触发一次，查看上周的刷题排行榜。|
| `/每日一题` | 获取力扣官方的每日一题。 |
| `/查询 [力扣ID]` | 查询指定用户的统计数据 (不带ID则查询自己)。 |

## 📁 项目结构

```
.
├── bot/                  # Python 机器人代码
│   ├── services/         # 业务逻辑服务 (LeetCode, User等)
│   ├── database/         # 数据库模型和连接
│   └── bot.py            # 主程序入口
├── data/                 # SQLite数据库文件存放目录
├── lagrange/             # Lagrange 的 session 和二维码存放目录
├── .env                  # 环境变量 (本地)
├── .env.example          # 环境变量示例
├── docker-compose.yml    # Docker 服务编排文件
├── Dockerfile            # 机器人服务的 Dockerfile
├── requirements.txt      # Python 依赖列表
└── README.md             # 就是你正在看的这个文件
```

## 🤝 贡献

欢迎提交 Pull Requests 或 Issues 来改进这个项目！

## 📄 开源许可

本项目使用 [MIT License](LICENSE) 开源。
