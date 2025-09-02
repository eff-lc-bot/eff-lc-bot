FROM node:18-slim

WORKDIR /app

# 安装curl用于健康检查
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY . .

# 安装项目依赖
RUN npm install

# 构建库
RUN npm run build

# 安装API服务器依赖
RUN cp api-package.json package.json && npm install

# 暴露端口
EXPOSE 8000

# 启动应用
CMD ["npm", "start"]