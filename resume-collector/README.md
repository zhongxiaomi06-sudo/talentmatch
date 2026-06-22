# 简历采集助手 (resume-collector)

Chrome 浏览器扩展，用于从 BOSS直聘、脉脉、猎聘、LinkedIn 等招聘网站采集候选人简历并导入 TalentMatch。

## 功能

- 自动识别招聘网站页面中的候选人信息
- 通过后端 `/api/collect/resume` 接口上报数据
- 支持 `/api/collect/tracking` 行为追踪与 `/api/collect/tracking/session` 会话上报

## 安装与打包

1. 打开 Chrome 扩展管理页面：`chrome://extensions/`
2. 开启「开发者模式」
3. 点击「加载已解压的扩展程序」
4. 选择本目录 (`resume-collector/`)

## 发布前检查

```bash
bash resume-collector/check.sh
```

检查项：
- `manifest.json` 格式与必需字段
- 后端 API 域名配置 (`https://yorkteam.cn`)
- 扩展版本号一致性

## 后端依赖

确保 `talentmatch/app/api/router.py` 已注册 `data_collection.collect_api` 路由，否则 `/api/collect/*` 接口将返回 404。

## 数据流

```
招聘网站页面
    │
    ▼
content.js 解析候选人
    │
    ▼
POST https://yorkteam.cn/api/collect/resume
    │
    ▼
talentmatch/data_collection/collect_api.py
    │
    ▼
talentmatch/data/ 目录（当前为文件存储，后续可接入数据库存储）
```

## TODO（后续增强）

- [ ] 接入数据库存储，替代文件落盘
- [ ] 增加扩展自动测试（Puppeteer / Playwright）
- [ ] CI 中自动打包为 `.zip` 并校验 manifest
