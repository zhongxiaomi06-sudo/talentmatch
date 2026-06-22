"""Frontend configuration"""
import os

# API base URL - connect to the running backend
# 旧 IP 112.124.3.17 已废弃，默认使用 yorkteam.cn
API_BASE = os.environ.get("RECRUIT_API_URL", "https://yorkteam.cn")

# Page config
PAGE_TITLE = "猎头简历智能解析系统"
PAGE_ICON = "🎯"
LAYOUT = "wide"

# Colors
COLORS = {
    "primary": "#1a73e8",
    "success": "#0f8b5e",
    "warning": "#f59e0b",
    "danger": "#dc2626",
    "bg_dark": "#1e1e2e",
    "bg_card": "#2d2d3f",
    "text": "#e0e0e0",
    "text_dim": "#a0a0b0",
    "border": "#3d3d50",
}

MATCH_COLORS = {
    "high": "#0f8b5e",
    "medium": "#f59e0b",
    "low": "#dc2626",
}
