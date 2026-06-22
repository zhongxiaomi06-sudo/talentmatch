# AGENTS.md — TalentMatch

This file is now a redirect index. The authoritative project documentation lives
in the files below to avoid duplication:

| 文件 | 用途 |
|------|------|
| `CLAUDE.md` | **项目规则 + 当前状态 + 工作流**（Claude Code 自动加载） |
| `工程档案_v7.md` | 详细审计历史与架构档案 |
| `子系统问题清单_2026-06-22.md` | 问题追踪与修复进度 |
| `talentmatch/docs/NAMING.md` | 部署命名规范与统一计划 |

---

## 快速验证

```bash
cd talentmatch
source venv/bin/activate
python -m pytest tests/ --ignore=tests/test_ttc_pipeline.py -k "not TTC" --tb=line -q
```

当前基线：**271 passed, 0 failed, 3 deselected**
