# RetailMind AI 云服务器部署说明（Docker Compose + Nginx）

目标：Ubuntu 22.04 / 24.04 云服务器，通过 **公网 IP 的 80 端口** 直接访问系统。
整体结构：

```
浏览器 ──> Nginx(80)
              ├── /            前端 dist（Vue3）
              └── /api/        反向代理到 FastAPI(8000)
FastAPI ──> MySQL 8.0（仅容器内网，不暴露公网）
```

组成文件：

```
backend/Dockerfile          后端镜像
backend/.dockerignore
deploy/docker-compose.yml   MySQL + FastAPI + Nginx
deploy/nginx/default.conf   Nginx 站点配置
deploy/.env.example         生产环境变量模板
deploy/deploy.sh            服务器一键部署脚本
deploy/package.ps1          Windows 本地打包脚本
```

---

## 1. 本地打包

先确保前端已构建：

```powershell
cd frontend
npm run build
```

然后在项目根目录执行打包（会自动排除 `.venv`、`data`、`node_modules`、真实 `.env`）：

```powershell
powershell -ExecutionPolicy Bypass -File deploy\package.ps1
```

会生成类似 `retailmind-deploy-20261203-2210.tar.gz` 的文件。

> 只想手动打包时，至少需要上传：`backend/`（排除 `.venv`、`data`、`.env`）、`frontend/dist/`、`deploy/`。

---

## 2. 服务器准备

以 Ubuntu 22.04/24.04、root 或具备 sudo 的用户登录服务器：

```bash
sudo apt update
sudo apt install -y curl tar

# 安装 Docker 与 compose 插件
curl -fsSL https://get.docker.com | sudo sh
sudo systemctl enable --now docker
docker version
docker compose version
```

云厂商安全组放行：

- **22**：SSH（建议只对自己的 IP 开放）
- **80**：公网访问系统

**不要**放行 3306（MySQL）和 8000（FastAPI），它们只在 Docker 内网使用。

如果服务器启用了 ufw：

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw enable
```

---

## 3. 上传并解压

本地执行（把 IP 换成你的服务器公网 IP）：

```powershell
scp .\retailmind-deploy-20261203-2210.tar.gz root@1.2.3.4:/opt/
```

服务器执行：

```bash
mkdir -p /opt/retailmind
tar -xzf /opt/retailmind-deploy-20261203-2210.tar.gz -C /opt/retailmind
cd /opt/retailmind
ls
```

应能看到 `backend/`、`frontend/`、`deploy/`。

---

## 4. 配置环境变量

```bash
cd /opt/retailmind/deploy
cp .env.example .env
chmod 600 .env
vim .env
```

必须修改的项：

| 配置 | 说明 |
| --- | --- |
| `MYSQL_ROOT_PASSWORD` | MySQL root 密码，改成强密码 |
| `DB_PASSWORD` | 业务账号 `retailmind` 的密码，改成强密码 |
| `DB_USER` | 不能是 `root`，保持 `retailmind` |
| `JWT_SECRET_KEY` | 至少 32 位随机字符串 |
| `CORS_ORIGINS` | 改成 `http://你的公网IP` |
| `LLM_API_KEY` | DeepSeek Key；不填则 AI 问答/NL2SQL 不可用 |

生成随机密钥可以用：

```bash
openssl rand -hex 32
```

> 数据库密码建议只使用字母、数字、下划线，避免 `#`、空格、`$` 等字符，防止 `.env` 解析异常。
> MySQL 的账号密码只在**数据卷第一次初始化**时生效，之后再改 `.env` 不会改数据库密码。

---

## 5. 一键启动

```bash
cd /opt/retailmind/deploy
chmod +x deploy.sh
sudo ./deploy.sh
```

脚本会：

1. 检查 Docker、`.env`、前端 dist、SQL 文件；
2. 构建后端镜像；
3. 启动 MySQL（首次自动执行 `01_schema.sql`、`02_seed.sql`）；
4. 启动 FastAPI 和 Nginx；
5. 等待健康检查并打印访问地址。

首次启动拉取镜像和初始化数据库需要几分钟。

---

## 6. 验证

```bash
# 容器状态
sudo docker compose ps

# 后端日志
sudo docker compose logs -f backend

# 健康检查
curl http://127.0.0.1/api/health
```

浏览器访问：

- 系统：`http://你的公网IP`
- 接口文档：`http://你的公网IP/docs`
- 健康检查：`http://你的公网IP/api/health`

演示账号：

- 管理员：`admin / admin123456`
- 店长：`manager01 / manager123`
- 店员：`staff01 / staff123`
- 售后：`sale01 / sale123`

> 上线后请尽快修改默认管理员密码。

---

## 7. 常用运维

```bash
cd /opt/retailmind/deploy

# 查看状态
sudo docker compose ps

# 查看日志
sudo docker compose logs -f backend
sudo docker compose logs -f mysql

# 重启后端（不会丢数据）
sudo docker compose restart backend

# 停止（保留数据）
sudo docker compose down

# 更新代码后重新构建
sudo docker compose up -d --build

# 清理旧镜像（可选）
sudo docker image prune -f
```

### 数据库备份

```bash
cd /opt/retailmind/deploy
sudo docker exec retailmind-mysql sh -c \
  'exec mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction --default-character-set=utf8mb4 retailmind_ai' \
  > backup-$(date +%F).sql
```

### 数据库恢复

```bash
cat backup-2026-12-03.sql | sudo docker exec -i retailmind-mysql sh -c \
  'exec mysql -uroot -p"$MYSQL_ROOT_PASSWORD" retailmind_ai'
sudo docker compose restart backend
```

---

## 8. 迁移本机现有数据（可选）

如果希望服务器上保留本机当前的业务数据，而不是只用演示数据：

1. 本机导出（PowerShell，`mysqldump` 不在 PATH 时用完整路径）：

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe" `
  -uroot -p --single-transaction --default-character-set=utf8mb4 --add-drop-table `
  retailmind_ai > retailmind_data.sql
```

2. 上传到服务器：

```powershell
scp .\retailmind_data.sql root@1.2.3.4:/opt/retailmind/
```

3. 服务器导入（会覆盖同名表）：

```bash
cd /opt/retailmind
cat retailmind_data.sql | sudo docker exec -i retailmind-mysql sh -c \
  'exec mysql -uroot -p"$MYSQL_ROOT_PASSWORD" retailmind_ai'
cd deploy
sudo docker compose restart backend
```

后端重启时会从 `knowledge_chunk` 重建向量索引。

---

## 9. 常见问题

**1）访问返回 502 Bad Gateway**
后端还没启动完成或启动失败：

```bash
sudo docker compose logs --tail=200 backend
sudo docker compose ps
```

**2）MySQL 初始化 SQL 没有执行**
`docker-entrypoint-initdb.d` 只会在数据卷为空时执行。如果是旧数据卷，需要手动导入 SQL，或 `sudo docker compose down -v` 后重新启动（**会清空数据库，谨慎**）。

**3）AI 问答提示 503 / 未配置密钥**
检查 `deploy/.env` 的 `LLM_API_KEY`，改完后：

```bash
sudo docker compose up -d backend
```

**4）上传文档报 413**
Nginx 默认已放宽到 25MB。如果调整了后端 `MAX_UPLOAD_MB`，同步修改 `deploy/nginx/default.conf` 的 `client_max_body_size`，然后 `sudo docker compose restart web`。

**5）80 端口被占用**
服务器上如果已有 Nginx/Apache：

```bash
sudo systemctl stop nginx
sudo systemctl disable nginx
```

或把 `docker-compose.yml` 的端口改成 `"8080:80"`，通过 `http://IP:8080` 访问。

**6）改了前端代码但页面没变**
本地重新 `npm run build`，上传新的 `frontend/dist` 覆盖服务器目录，然后浏览器强制刷新（Nginx 对 `index.html` 不缓存，静态资源带指纹）。

**7）公网仍打不开**
依次检查：安全组 80 是否放行、`sudo ufw status`、`sudo docker compose ps`、`curl http://127.0.0.1` 是否正常。

**8）拉取 Docker Hub 镜像很慢 / 失败**
可以给 Docker 配置国内镜像加速器（阿里云容器镜像服务里能拿到专属地址）：

```bash
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json <<'EOF'
{
  "registry-mirrors": ["https://你的专属镜像加速地址.mirror.aliyuncs.com"]
}
EOF
sudo systemctl daemon-reload
sudo systemctl restart docker
```

**9）后端 pip 依赖下载慢**
`backend/Dockerfile` 已默认使用清华 PyPI 源。如果服务器网络访问清华源不稳定，可重新构建：

```bash
cd /opt/retailmind/deploy
sudo docker compose build --build-arg PIP_INDEX_URL=https://pypi.org/simple backend
sudo docker compose up -d
```

---

## 10. 安全建议

- 只对公网开放 22 和 80，MySQL / 后端端口不要暴露；
- 修改默认数据库密码、JWT 密钥和演示账号密码；
- `deploy/.env` 权限设为 `600`，不要提交到代码仓库；
- 有域名后可以用 Certbot 配置 HTTPS（`/etc/letsencrypt` 挂载到 Nginx），再把 `CORS_ORIGINS` 改成 `https://域名`。
