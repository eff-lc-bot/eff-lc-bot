# eff-lc-bot

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python" alt="Python Version">
  <img src="https://img.shields.io/badge/Framework-NoneBot2-green?logo=none" alt="NoneBot2">
  <img src="https://img.shields.io/badge/Adapter-Go--CQHttp-orange" alt="Go-CQHttp">
  <img src="https://img.shields.io/badge/Deployment-Docker-blue?logo=docker" alt="Docker">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
</p>

一个功能强大的 QQ 机器人，旨在帮助 QQ 群友监督彼此的力扣（LeetCode）刷题进度。它能定时获取群成员的刷题记录，自动提醒未完成任务的成员，并生成每日和每周的总结报告，同时支持将数据同步至飞书表格。

## ✨ 主要功能

- **用户绑定**: 用户可通过命令将自己的 QQ 号与力扣账号绑定。
- **每日签到检查**: 机器人定时（如每天晚上22:00）检查所有已绑定用户当天是否有通过（Accepted）的提交记录。
- **自动提醒**: 定时在群聊中 `@` 当天还未刷题的成员，进行“友好”提醒。
- **生成报告**:
    - **每日总结**: 发送当日已刷题和未刷题的成员名单。
    - **每周总结**: 发送上周各成员的刷题总数排行榜。
- **飞书表格集成**: 自动将每日的刷题数据（如AC题目数、题目列表等）追加到指定的飞书电子表格中。
- **指令查询**:
    - `/每日一题`: 获取力扣当天的每日一题信息。
    - `/查询 [力扣ID]`: 查询指定用户的力扣统计数据。

## 🚀 技术栈

- **后端**: Python 3.10+
- **机器人框架**: [NoneBot2](https://nonebot.dev/)
- **QQ 协议适配**: [Go-CQHttp](https://docs.go-cqhttp.org/)
- **力扣 API**: [python-leetcode](https://github.com/zerotrac/python-leetcode)
- **定时任务**: APScheduler (由 NoneBot2 集成)
- **部署**: Docker & Docker Compose

## 🔧 部署指南 (推荐使用 Docker)

使用 Docker Compose 是部署本项目的最佳方式，它能一键启动机器人和 Go-CQHttp 服务。

### 1. 先决条件

- [Git](https://git-scm.com/)
- [Docker](https://www.docker.com/get-started)
- [Docker Compose](https://docs.docker.com/compose/install/)

### 2. 克隆并配置项目

```bash
# 克隆本项目
git clone [https://github.com/your-username/your-repo-name.git](https://github.com/your-username/your-repo-name.git)
cd your-repo-name

# 1. 配置环境变量 (关键)
# 根据示例文件创建一个 .env 文件，并填入你的敏感信息
cp .env.example .env
nano .env

# 2. 配置 Go-CQHttp
# 进入 gocqhttp 目录，根据示例文件创建你的配置文件
cd gocqhttp
cp config.example.yml config.yml
# 编辑 config.yml，至少填入你的机器人 QQ 号 (uin)
vim config.yml
cd ..
```

### 3. 启动服务

在项目根目录下，执行以下命令：

```bash
# 启动服务 (首次启动或有代码/依赖变更时使用 --build)
docker compose up --build -d
```

### 4. 首次登录 Go-CQHttp

机器人需要扫码登录。查看 Go-CQHttp 容器的日志来获取二维码。

```bash
# 查看 gocqhttp 服务的日志
docker compose logs -f gocqhttp
```

终端会显示一个二维码，使用你的机器人手机 QQ 扫描登录。登录成功后，你的机器人就正式上线了！

## ⚙️ 详细配置

### 环境变量 `.env`

项目的所有敏感信息都应配置在 `.env` 文件中。

| 变量名 | 说明 | 示例 |
| :--- | :--- | :--- |
| `LEETCODE_SESSION` | 你的力扣中国站 Cookie | `your_leetcode_session_value` |
| `CSRFTOKEN` | 你的力扣中国站 CSRF Token | `your_csrf_token_value` |
| `FEISHU_APP_ID` | 你的飞书自建应用 App ID | `cli_a1b2c3d4e5f6` |
| `FEISHU_APP_SECRET`| 你的飞书自建应用 App Secret | `your_feishu_app_secret` |
| `GROUP_ID` | 需要通知的QQ群号 | `123456789` |
| `FEISHU_SHEET_TOKEN` | 飞书电子表格的Token | `shtcnxxxxxxxxxxxxxx` |

### Go-CQHttp 配置 `gocqhttp/config.yml`

确保你的反向 WebSocket 配置正确，以便连接到 Docker 中的机器人服务。

```yaml
# gocqhttp/config.yml
servers:
  # 反向WS设置
  - ws-reverse:
      # universal 地址，主机名 "bot" 是 Docker Compose 中定义的服务名
      universal: ws://bot:8080/onebot/v11/ws
      reconnect-interval: 3000
```

## 🤖 如何使用 (机器人指令)

| 指令 | 描述 |
| :--- | :--- |
| `/绑定 [力扣ID]` | 将你的 QQ 与指定的力扣 ID 绑定。 |
| `/解绑` | 解除当前 QQ 的力扣绑定。 |
| `/今日战况` | 手动触发一次，查看今天大家的刷题情况。|
| `/上周总结` | 手动触发一次，查看上周的刷题排行榜。|
| `/每日一题` | 获取力扣官方的每日一题。 |

## 📁 项目结构

```
.
├── bot/                  # NoneBot2 项目代码
├── gocqhttp/             # Go-CQHttp 的配置和数据
│   ├── config.yml
│   └── config.example.yml
├── data/                 # 持久化数据 (如SQLite数据库)
├── .env                  # 环境变量 (本地)
├── .env.example          # 环境变量示例
├── .gitignore
├── docker-compose.yml    # Docker 服务编排文件
├── Dockerfile            # 机器人服务的 Dockerfile
├── pyproject.toml        # Python 依赖管理 (或 requirements.txt)
└── README.md             # 就是你正在看的这个文件
```

## 🤝 贡献

欢迎提交 Pull Requests 或 Issues 来改进这个项目！

1.  Fork 本仓库
2.  创建你的 Feature Branch (`git checkout -b feature/AmazingFeature`)
3.  提交你的更改 (`git commit -m 'Add some AmazingFeature'`)
4.  Push 到 Branch (`git push origin feature/AmazingFeature`)
5.  创建 Pull Request

## 📄 开源许可

本项目使用 [MIT License](LICENSE) 开源。

## 🙏 致谢

- [NoneBot2](https://github.com/nonebot/nonebot2)
- [Go-CQHttp](https://github.com/Mrs4s/go-cqhttp)
- [python-leetcode](https://github.com/zerotrac/python-leetcode)
