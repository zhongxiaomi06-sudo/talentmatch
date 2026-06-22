# TalentMatch 部署命名规范

## 当前命名现状

| 层级 | 当前名称 | 说明 |
|------|----------|------|
| 产品名 | **TalentMatch** | 对外产品名称 |
| 代码仓库目录 | `talentmatch/` | 活跃开发版 |
| 部署目录（服务器） | `/opt/recruit-bot-v5/` | 历史遗留路径名 |
| systemd 服务 | `recruit-bot.service` | 历史遗留服务名 |
| nginx 配置 | `recruit-bot` | 与 systemd 服务名一致 |
| 进程/容器名 | `recruit-bot` | 与 systemd 服务名一致 |
| 根入口脚本 | `main.py` | 调用 `app:create_app()` |
| FastAPI app | `app:create_app()` | 官方推荐的 ASGI 入口 |

## 建议的统一方向

为减少认知负担，建议逐步迁移到以下统一命名：

| 层级 | 目标名称 | 备注 |
|------|----------|------|
| 产品名 | TalentMatch | 保持不变 |
| 部署目录 | `/opt/talentmatch/` | 需要迁移脚本 |
| systemd 服务 | `talentmatch.service` | 需要更新服务器配置 |
| nginx 配置 | `talentmatch` | 需要更新服务器配置 |
| 进程/容器名 | `talentmatch` | 随 systemd 变更 |

## 为什么现在不一次性改名

- 服务器路径、systemd、nginx 改名需要线上操作和回滚方案
- 当前 `deploy.sh` / `verify.sh` 依赖 `recruit-bot` 服务名和 `/opt/recruit-bot-v5` 路径
- 改名应在一次独立、可回滚的部署窗口中完成

## 当前明确的入口规范

1. **开发/测试入口**：`python main.py`
2. **ASGI 入口**：`app:create_app()`
3. **废弃入口**：`recruit-system/server_main.py`（已废弃，禁止修改）
4. **已归档的旧模块**：`archive/legacy_root/`（原根目录 `match.py` / `matcher.py` / `base.py`）

## 待办

- [ ] 制定线上改名迁移计划（路径 + systemd + nginx）
- [ ] 更新 `deploy.sh` / `verify.sh` 支持新旧名称切换
- [ ] 在低峰期执行迁移并验证
