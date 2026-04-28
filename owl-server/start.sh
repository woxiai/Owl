#!/bin/bash
# Owl Fund NAV System - 启动脚本

# 激活虚拟环境（如使用）
# source venv/bin/activate

# 启动 FastAPI 服务
# 开发模式（热重载）
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# 生产模式（PM2 管理）
# pm2 start "uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4" --name owl-server
