# RuoYi-Vue3-FastAPI 项目 Docker 部署指南

## 项目概述

本项目是一个基于 Vue3 和 FastAPI 的前后端分离系统。当前部署方案仅包含后端服务、MySQL 数据库和 Redis 缓存服务。

## 部署前准备

### 1. 系统要求
- 操作系统：Windows 10/11, Linux 或 macOS
- Docker 版本：20.10 或更高
- Docker Compose 版本：v2.0 或更高

### 2. 安装 Docker
请访问 [Docker 官网](https://www.docker.com/products/docker-desktop/) 下载并安装适合您操作系统的 Docker Desktop。

## 部署步骤

### 1. 准备项目文件
将以下文件和目录复制到目标电脑：
- `docker-compose-simplified.yml` - 简化版的 Docker Compose 配置文件
- `ruoyi-fastapi-backend/` - 后端项目目录

### 2. 启动服务
在项目根目录下打开终端，执行以下命令：

```bash
docker-compose -f docker-compose-simplified.yml up -d --build
```

### 3. 检查服务状态
```bash
docker-compose -f docker-compose-simplified.yml ps
```

## 服务信息

| 服务名称 | 端口 | 描述 |
|---------|------|------|
| ruoyi-backend-my | 19099 | FastAPI 后端服务 |
| ruoyi-mysql | 13306 | MySQL 数据库 |
| ruoyi-redis | 16379 | Redis 缓存 |

## 访问应用

- 后端 API 接口：http://localhost:19099
- 默认账号密码：
  - 账号：admin
  - 密码：admin123

## 数据持久化

本配置已启用数据卷以确保数据持久化：
- MySQL 数据存储在 `mysql_data` 卷中
- Redis 数据存储在 `redis_data` 卷中

## 常见问题

### 1. 构建失败
如果遇到构建失败，请检查：
- 确保所有项目文件都已正确复制
- 检查网络连接是否正常
- 查看详细错误日志：`docker-compose -f docker-compose-simplified.yml logs`

### 2. 端口冲突
如果遇到端口冲突，请修改 `docker-compose-simplified.yml` 中的端口映射。

### 3. 数据库初始化
首次启动时，MySQL 会自动执行 `ruoyi-fastapi-backend/sql/ruoyi-fastapi.sql` 初始化脚本。

## 停止服务

要停止所有服务，请运行：
```bash
docker-compose -f docker-compose-simplified.yml down
```

## 附注

当前部署方案缺少前端界面。如需完整功能体验，请获取前端代码并使用原始的 `docker-compose.my.yml` 配置文件。