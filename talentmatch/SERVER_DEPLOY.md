# v6 部署到线上服务器 · 操作指南

> 执行时间: ~5分钟
> 你在服务器终端逐条执行即可

---

## 第一步：把新代码传到服务器

在你的**本地电脑**终端执行（不是服务器）：

```bash
# 1. 压缩本地代码（排除缓存和无用文件）
tar -czf /tmp/recruit-v6.tar.gz \
  -C /Users/ashley/Documents/简历的工作信息 recruit-system \
  --exclude="__pycache__" \
  --exclude="*.bak" \
  --exclude=".venv" \
  --exclude=".git"

# 2. 上传到服务器
scp /tmp/recruit-v6.tar.gz root@47.110.93.137:/opt/

# 3. SSH进去操作
ssh root@47.110.93.137
```

---

## 第二步：在服务器上替换代码

```bash
# 备份当前 v5
cd /opt
mv recruit-bot recruit-bot-v5-backup

# 解压 v6
mkdir -p recruit-bot
tar -xzf recruit-v6.tar.gz -C recruit-bot --strip-components=1
cd recruit-bot

# 确保数据目录存在
mkdir -p data/sqlite data/uploads data/chromadb
```

---

## 第三步：安装 Python 依赖

```bash
pip3 install -r requirements.txt
# 或者如果你有 venv:
# python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

---

## 第四步：设置环境变量

编辑 systemd 服务文件 `/etc/systemd/system/recruit-bot.service`，在 `[Service]` 段添加这些环境变量：

```ini
Environment=DASHSCOPE_API_KEY=你的key
Environment=DEEPSEEK_API_KEY=你的key
Environment=SILICONFLOW_API_KEY=你的key
Environment=FEISHU_APP_ID=cli_a0d8ccb4ba5bcb
Environment=FEISHU_APP_SECRET=你的secret
Environment=DB_PATH=/opt/recruit-bot/data/sqlite/recruit.db
Environment=CHROMA_PERSIST_DIR=/opt/recruit-bot/data/chromadb
Environment=UPLOAD_DIR=/opt/recruit-bot/data/uploads
```

`FEISHU_APP_ID` 和 `FEISHU_APP_SECRET` 在飞书开发者后台拿到。

---

## 第五步：启动服务

```bash
systemctl daemon-reload
systemctl restart recruit-bot
sleep 3
systemctl status recruit-bot
```

---

## 第六步：验证

```bash
# 检查健康
curl http://localhost:8878/health

# 检查 v6 新端点
curl http://localhost:8878/api/agents/status

# 运行测试
python3 -m unittest tests.test_agents -v
python3 tests/test_core.py
```

---

## 第七步：配飞书事件订阅

1. 打开 https://open.feishu.cn/app
2. 找到你的应用
3. 左侧「事件与回调」→ 「事件配置」
4. 添加事件: `im.message.receive_v1`
5. 请求地址: `http://47.110.93.137:8878/webhook/event`
6. 发布新版本

---

## 如果出问题回滚

```bash
# 切回 v5
cd /opt
rm -rf recruit-bot
mv recruit-bot-v5-backup recruit-bot
systemctl restart recruit-bot
```
