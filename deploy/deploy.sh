#!/usr/bin/env bash
# RetailMind AI 一键部署脚本（Ubuntu 22.04 / 24.04）
# 用法：sudo ./deploy.sh
set -euo pipefail

cd "$(dirname "$0")"

echo "==> 检查 Docker..."
if ! command -v docker >/dev/null 2>&1; then
  echo "未安装 Docker。请先执行："
  echo "  curl -fsSL https://get.docker.com | sudo sh"
  echo "  sudo systemctl enable --now docker"
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "当前用户无法访问 Docker，请用 sudo 运行本脚本：sudo ./deploy.sh"
  exit 1
fi
if ! docker compose version >/dev/null 2>&1; then
  echo "缺少 docker compose 插件，请安装 docker-compose-plugin"
  exit 1
fi

echo "==> 检查配置..."
if [ ! -f .env ]; then
  cp .env.example .env
  echo "已生成 deploy/.env，请先修改里面的密码、公网 IP、大模型 Key，然后重新运行："
  echo "  vim .env"
  echo "  sudo ./deploy.sh"
  exit 1
fi

if grep -Eq 'CHANGE_ME|YOUR_PUBLIC_IP' .env; then
  echo "检测到 .env 里还有未修改的占位符，请修改后再部署："
  grep -nE 'CHANGE_ME|YOUR_PUBLIC_IP' .env || true
  exit 1
fi

# 只读取 DB_USER 做校验，不 source 整个 .env，避免密码里的特殊字符被 shell 解释
DB_USER_VALUE="$(grep -E '^DB_USER=' .env | tail -n 1 | cut -d= -f2- | tr -d '[:space:]')"
if [ "$DB_USER_VALUE" = "root" ]; then
  echo "DB_USER 不能是 root，请改成业务账号（例如 retailmind）"
  exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "==> 安装 curl ..."
  apt-get update -y >/dev/null && apt-get install -y curl >/dev/null
fi

if [ ! -f ../frontend/dist/index.html ]; then
  echo "缺少前端 dist：../frontend/dist/index.html"
  echo "请先在本地执行 cd frontend && npm run build，然后重新上传部署包"
  exit 1
fi

if [ ! -f ../backend/sql/01_schema.sql ] || [ ! -f ../backend/sql/02_seed.sql ]; then
  echo "缺少数据库初始化 SQL：../backend/sql/01_schema.sql / 02_seed.sql"
  exit 1
fi

echo "==> 构建并启动容器（首次会拉取镜像，耗时几分钟）..."
docker compose up -d --build

echo "==> 等待服务就绪..."
ready=0
for _ in $(seq 1 60); do
  if curl -fsS http://127.0.0.1/api/health >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 3
done

echo
if [ "$ready" = "1" ]; then
  echo "部署完成。"
else
  echo "服务已启动，但健康检查暂未通过，可能是数据库首次初始化较慢。"
  echo "可执行查看日志：sudo docker compose logs -f backend"
fi

PUBLIC_IP="$(curl -fsS --max-time 5 https://ifconfig.me 2>/dev/null || true)"
echo
echo "访问地址： http://${PUBLIC_IP:-<服务器公网IP>}"
echo "接口文档： http://${PUBLIC_IP:-<服务器公网IP>}/docs"
echo "健康检查： http://${PUBLIC_IP:-<服务器公网IP>}/api/health"
echo
docker compose ps
