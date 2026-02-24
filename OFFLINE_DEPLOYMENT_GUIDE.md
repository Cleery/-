# RuoYi-Vue3-FastAPI 离线 Docker 部署指南

## 离线部署准备工作

在有网络连接的电脑上完成以下准备工作：

### 1. 下载必要的 Docker 镜像
在有网络的电脑上下载以下 Docker 镜像：
```bash
docker pull python:3.10
docker pull mysql:8.0
docker pull redis:latest
```

### 2. 保存 Docker 镜像为文件
将下载的镜像导出为 tar 文件以便在离线环境中加载：
```bash
docker save python:3.10 -o python3.10.tar
docker save mysql:8.0 -o mysql8.0.tar
docker save redis:latest -o redis-latest.tar
```

> **重要提示**：执行上述命令后，您将得到三个 `.tar` 文件，这些文件需要传输到离线电脑。如果执行命令时出现 "Cannot connect to the Docker daemon" 错误，请确保 Docker Desktop 正在运行。

### 3. 准备 Python 依赖包（离线部署关键步骤）
在有网络的电脑上，下载项目所需的所有 Python 依赖包：
```bash
# 进入项目目录
cd RuoYi-Vue3-FastAPI-master/ruoyi-fastapi-backend/

# 下载所有依赖包到本地目录
pip download -r requirements.txt -d ./packages/
```

这将在 `packages` 目录中下载所有必需的 Python 包文件。

### 4. 准备项目文件
将整个项目文件夹 `RuoYi-Vue3-FastAPI-master` 打包压缩，确保包含：
- `ruoyi-fastapi-backend/packages/` 目录（包含所有 Python 依赖包）
- `ruoyi-fastapi-backend/requirements.txt` 文件
- 修改过的 `ruoyi-fastapi-backend/Dockerfile.my` 文件
- `docker-compose-simplified.yml` 文件

### 5. 将文件传输到离线电脑
将以下文件传输到离线电脑：
- `python3.10.tar` - Python 基础镜像
- `mysql8.0.tar` - MySQL 数据库镜像
- `redis-latest.tar` - Redis 缓存镜像
- `RuoYi-Vue3-FastAPI-master.zip` - 项目文件（包含 packages 目录）

## 在离线电脑上的部署步骤

### 1. 确认 Docker 已安装并运行
在使用任何 Docker 命令之前，请确保：
- Docker Desktop 已安装
- Docker 服务正在运行（在系统托盘中应看到鲸鱼图标）

验证 Docker 是否正常工作：
```bash
docker --version
```
如果此命令返回版本信息（如 Docker version 24.x.x），则说明 Docker 已正确安装。

### 2. 检查所需镜像文件是否存在
在命令行中导航到包含镜像文件的目录，并确认以下文件存在：
- python3.10.tar
- mysql8.0.tar
- redis-latest.tar

```bash
dir *.tar
```

### 3. 加载 Docker 镜像
```bash
docker load -i python3.10.tar
docker load -i mysql8.0.tar
docker load -i redis-latest.tar
```

> **重要提示**：`docker load -i filename.tar` 命令中的 `filename.tar` 必须是实际存在的文件名。如果收到 "找不到文件" 错误，请确认：
> 1. 您在正确的目录中（即包含 `.tar` 文件的目录）
> 2. 文件名拼写正确
> 3. 文件确实存在

### 4. 解压项目文件
解压 `RuoYi-Vue3-FastAPI-master.zip` 到指定目录。

### 5. 确认 Docker 服务正在运行
```bash
docker ps
```

### 6. 进入项目目录
```bash
cd RuoYi-Vue3-FastAPI-master
```

### 7. 使用 Docker Compose 启动服务
```bash
docker-compose -f docker-compose-simplified.yml up -d --build
```

> 注意：第一次运行时，Docker 会在本地构建后端服务镜像，但由于已提供本地包，构建过程不会连接互联网下载依赖，这可能需要几分钟时间。

### 8. 检查服务状态
```bash
docker-compose -f docker-compose-simplified.yml ps
```

预期输出应显示三个服务都在运行：
- ruoyi-backend-my
- ruoyi-mysql
- ruoyi-redis

### 9. 查看服务日志（如有问题）
```bash
docker-compose -f docker-compose-simplified.yml logs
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

### 1. Docker 命令无法识别
如果执行 `docker --version` 提示命令不存在，请确认：
- Docker Desktop 已正确安装
- 重启命令提示符或终端
- Docker 服务正在运行

### 2. "找不到文件" 错误
如果执行 `docker load -i python3.10.tar` 时提示找不到文件，请确认：
- 您在包含 python3.10.tar 文件的目录中
- 文件名拼写正确
- 文件确实存在

### 3. 构建失败 - Python 包下载错误
如果 Docker 构建过程中出现网络连接错误，请确认：
- `ruoyi-fastapi-backend/packages/` 目录存在且包含 Python 包文件
- `ruoyi-fastapi-backend/Dockerfile.my` 已按指南修改以支持离线安装

### 4. 端口冲突
如果遇到端口冲突，请修改 `docker-compose-simplified.yml` 中的端口映射。

### 5. 数据库初始化
首次启动时，MySQL 会自动执行 `ruoyi-fastapi-backend/sql/ruoyi-fastapi.sql` 初始化脚本。

## 停止服务

要停止所有服务，请运行：
```bash
docker-compose -f docker-compose-simplified.yml down
```

## 清理数据卷（谨慎操作）

如需完全清除数据（包括数据库内容），请运行：
```bash
docker-compose -f docker-compose-simplified.yml down -v
```
