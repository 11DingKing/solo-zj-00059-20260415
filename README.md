# Flask RESTful Example

## 项目简介
Flask 后端 API 示例项目，包含 JWT 认证、Redis 缓存、Celery 异步任务、定时任务、图形验证码、Excel/Word/PDF 报表生成等功能。技术栈：Flask + MySQL + Redis + Celery。

## 快速启动

### Docker 启动（推荐）

```bash
# 克隆项目
git clone https://github.com/11DingKing/solo-zj-00059-20260415
cd solo-zj-00059-20260415

# 启动所有服务
docker compose up -d

# 查看运行状态
docker compose ps
```

### 访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 后端 API | http://localhost:3010 | Flask API 服务 |
| MySQL | localhost:3306 | 数据库 |
| Redis | localhost:6379 | 缓存 |

### 停止服务

```bash
docker compose down
```

## 项目结构
- `app/api/` - API 接口
- `app/models/` - 数据模型
- `app/utils/` - 工具类
- `app/task/` - 定时任务
- `config/` - 配置文件

## 来源
- 原始来源: https://github.com/qzq1111/flask-restful-example
- GitHub（上传）: https://github.com/11DingKing/solo-zj-00059-20260415
