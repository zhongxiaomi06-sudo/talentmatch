#!/usr/bin/env python3
"""
猎头简历智能解析系统 · v5 改进更新脚本
基于 6.15 日 York&Mia 沟通记录 + 当前系统现状

Usage:
  python3 update_v5.py                  # 查看改进项目清单
  python3 update_v5.py --apply          # 执行更新
  python3 update_v5.py --dry-run        # 检查系统状态
"""
import json
import os
import sys
import argparse
import subprocess
from datetime import datetime

SERVER = "root@47.110.93.137"
REMOTE_DIR = "/opt/recruit-bot-v5"

IMPROVEMENTS = [
    {
        "id": "I001", "priority": "P0", "category": "基建", "status": "待执行",
        "title": "服务器升级——新购阿里云服务器+数据库",
        "description": "当前为轻量服务器承载不足，需新购企业级ECS+RDS MySQL",
        "action": "1. 用York账号注册新阿里云\n2. 购买ECS(2核4G)+RDS MySQL\n3. 迁移数据+更换域名",
        "estimation": "1-2天"
    },
    {
        "id": "I002", "priority": "P0", "category": "基建", "status": "待执行",
        "title": "飞书事件订阅打通——Bot可接收消息",
        "description": "v5服务已在8878运行，飞书开发者后台未配事件订阅URL，Bot无法收消息",
        "action": "进飞书开发者后台→事件与回调→请求网址设为 https://yorkteam.cn/webhook/event\n添加事件 im.message.receive_v1 → 加权限 im:message → 发布新版本",
        "manual_steps": True
    },
    {
        "id": "I003", "priority": "P1", "category": "前端", "status": "待执行",
        "title": "前端UI重新设计——简约商务风",
        "description": "当前UI较丑，York要求C端产品第一印象要好，给Mia审美权和命名权",
        "action": "1. 重新设计仪表盘+简约商务风\n2. 所有页面响应式适配\n3. 统一命名规范\n4. 核心功能优先展示，非核心暂隐藏",
        "estimation": "2-3天"
    },
    {
        "id": "I004", "priority": "P1", "category": "匹配引擎", "status": "待执行",
        "title": "评分规则重构——基于猎头真实数据",
        "description": "当前评分基于GitHub开源数据，需猎头提供真实职位+候选人数据重新校准",
        "action": "1. York提供职位表格+客户文档表\n2. 根据职位/公司维度做匹配度评分\n3. 建立反馈闭环自动优化",
        "depends_on": "York提供数据"
    },
    {
        "id": "I005", "priority": "P1", "category": "记忆系统", "status": "待执行",
        "title": "猎头个人记忆仓库——Codex永久记忆",
        "description": "每个猎头建个人记忆仓库，存储擅长/偏好/成功项目等数据",
        "action": "1. 为每位猎头部署独立记忆仓库实例\n2. 打通Codex Skill API\n3. 自动记录偏好和成功案例\n4. 逐步渗透推广",
        "estimation": "2-3天/人"
    },
    {
        "id": "I006", "priority": "P1", "category": "功能", "status": "待执行",
        "title": "职位库+人才库批量导入界面",
        "description": "York需要上传职位表格和客户文档表的批量导入功能",
        "action": "1. 职位库批量导入（Excel/CSV）\n2. 人才库批量导入\n3. 自动解析+结构化入库",
        "estimation": "1天",
        "depends_on": "I003 UI重构后"
    },
    {
        "id": "I007", "priority": "P2", "category": "功能", "status": "已完成(底层)",
        "title": "高级搜索——人岗双向自然语言搜索",
        "description": "底层已实现 /search 和 /match 命令，需优化前端交互",
        "action": "前端集成搜索面板，候选人/岗位双范围搜索，结果可视化对比",
        "estimation": "0.5天"
    },
    {
        "id": "I008", "priority": "P2", "category": "功能", "status": "暂缓",
        "title": "数据洞察模块——BI分析",
        "description": "阅读量/停留时间/关键词识别等，York建议系统流程固定后再开发",
        "action": "先建底层数据采集 → 系统稳定后接入BI → 猎头和候选人双视角分析"
    },
    {
        "id": "I009", "priority": "P2", "category": "集成", "status": "待执行",
        "title": "飞书深度集成——对话式操作",
        "description": "网页版操作迁移到飞书内，Bot对话完成全部操作",
        "action": "1. 飞书卡片消息交互\n2. Bot内完成全部操作\n3. 飞书多维表格同步",
        "estimation": "2天"
    },
    {
        "id": "I010", "priority": "P2", "category": "数据", "status": "待执行",
        "title": "外网数据源集成",
        "description": "TTC人才库API + 领英脉脉RPA爬取，扩大数据来源",
        "action": "对接TTC API + RPA爬取 + York手头简历库和list册入库",
        "estimation": "2-3天"
    }
]


def run_cmd(cmd, local=True):
    if local:
        ret = subprocess.run(cmd, capture_output=True, text=True)
        return ret.stdout, ret.stderr, ret.returncode
    else:
        ssh_cmd = f"ssh {SERVER} '{cmd}'"
        ret = subprocess.run(["ssh", SERVER, cmd],
                           capture_output=True, text=True, timeout=30)
        return ret.stdout, ret.stderr, ret.returncode


def print_status(msg, status="INFO"):
    icons = {"INFO": "ℹ️", "OK": "✅", "WARN": "⚠️", "ERROR": "❌", "DOING": "🔄"}
    print(f"{icons.get(status, '📌')} {msg}")


def check_server():
    print_status("检查服务器状态...", "DOING")
    stdout, stderr, rc = run_cmd("systemctl status recruit-bot.service | head -3", local=False)
    if rc == 0:
        print_status("recruit-bot 服务运行正常", "OK")
    else:
        print_status(f"服务异常: {stderr[:100]}", "ERROR")

    stdout, _, _ = run_cmd("curl -s http://127.0.0.1:8878/health", local=False)
    if "ok" in stdout:
        data = json.loads(stdout)
        stats = data.get("stats", {})
        print_status(f"系统健康: {json.dumps(stats, ensure_ascii=False)}", "OK")
    else:
        print_status("健康检查失败", "ERROR")

    stdout, _, _ = run_cmd("df -h / | tail -1", local=False)
    print_status(f"磁盘: {stdout.strip()}", "INFO")

    stdout, _, _ = run_cmd("free -h | grep Mem", local=False)
    print_status(f"内存: {stdout.strip()}", "INFO")


def check_webhook():
    print_status("检查飞书事件订阅...", "DOING")
    stdout, _, _ = run_cmd(
        "journalctl -u recruit-bot.service --since '1 hour ago' --no-pager "
        "| grep -i 'webhook\\|event\\|challenge' | tail -3",
        local=False
    )
    if stdout.strip():
        print_status(f"近期webhook事件: {stdout[:200]}", "INFO")
    else:
        print_status("未检测到webhook回调——飞书开发者后台事件订阅未配置", "WARN")


def check_db():
    print_status("检查数据库状态...", "DOING")
    out, _, _ = run_cmd(
        "cd /opt/recruit-bot-v5 && python3 -c 'import sqlite3; c=sqlite3.connect(\"data/sqlite/recruit.db\"); "
        "c.row_factory=lambda c,r:[t[0] for t in c.description]; "
        "tables=c.execute(\"SELECT name FROM sqlite_master WHERE type=\\'table\\'\").fetchall(); print(tables)'",
        local=False
    )
    print_status(f"数据表: {out.strip()[:200]}", "INFO")


def main():
    parser = argparse.ArgumentParser(description="猎头简历系统 v5 改进更新")
    parser.add_argument("--apply", action="store_true", help="执行更新")
    parser.add_argument("--dry-run", action="store_true", help="检查系统状态")
    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f"  猎头简历智能解析系统 · v5 改进更新")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*60}\n")

    if args.apply:
        print("🚀 执行更新...\n")
        check_server()
        check_webhook()
        check_db()
        print("\n📋 待办事项（需手动操作）:")
        for imp in IMPROVEMENTS:
            if imp["status"] == "待执行":
                print(f"  [{imp['priority']}] {imp['title']}")

    elif args.dry_run:
        print("🔍 试运行 — 系统状态检查\n")
        check_server()
        check_webhook()
        check_db()

    else:
        print("📋 改进项目清单\n")
        print(f"{'ID':<6} {'优先级':<6} {'分类':<10} {'状态':<14} {'标题'}")
        print("-" * 68)
        for imp in IMPROVEMENTS:
            print(f"{imp['id']:<6} {imp['priority']:<6} {imp['category']:<10} {imp['status']:<14} {imp['title']}")

        print(f"\n总计 {len(IMPROVEMENTS)} 项")
        p0 = sum(1 for i in IMPROVEMENTS if i['priority'] == 'P0')
        p1 = sum(1 for i in IMPROVEMENTS if i['priority'] == 'P1')
        print(f"  P0(阻塞): {p0}项  |  P1(核心): {p1}项  |  P2(增强): {len(IMPROVEMENTS)-p0-p1}项\n")
        print("用法:")
        print("  python3 update_v5.py               # 查看改进清单")
        print("  python3 update_v5.py --dry-run      # 检查系统状态")
        print("  python3 update_v5.py --apply        # 执行更新+报告")

    return 0


if __name__ == "__main__":
    sys.exit(main())
