#!/usr/bin/env python3
"""
宁波大学就业网 - 辅导员后台数据导出工具
用法: python3 nbu_export.py
"""

import requests
import re
import base64
import json
import os
import time
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

session = requests.Session()
headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

def js_encrypt(pwd):
    """模拟前端AES加密"""
    key = b'YzU2MmFmZGM0Zjcy'
    iv = b'42e07d2f7199c35d'
    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded = pad(pwd.encode(), AES.block_size)
    enc = cipher.encrypt(padded)
    return "A:" + base64.b64encode(enc).decode().replace('=', '-')

def login(username, password):
    """登录系统"""
    print("[1] 获取cookie...")
    session.get("https://ndjy.nbu.edu.cn/", timeout=15, headers=headers)
    
    print("[2] 获取验证码...")
    r = session.get("https://ndjy.nbu.edu.cn/user/login?referer=/home/intention", timeout=15, headers=headers)
    
    m = re.search(r'id="verifyCodeImage"[^>]*src="([^"]+)"', r.text)
    if not m:
        print("❌ 无法获取验证码")
        return False
    
    captcha_url = "https://ndjy.nbu.edu.cn" + m.group(1)
    captcha = session.get(captcha_url, timeout=10, headers=headers)
    
    captcha_file = "/tmp/nbu_captcha.png"
    with open(captcha_file, "wb") as f:
        f.write(captcha.content)
    
    # Open captcha image
    subprocess.run(["open", captcha_file], check=False)  # macOS
    
    captcha_code = input("请输入验证码: ")
    
    # 加密密码
    encrypted_pwd = js_encrypt(password)
    
    print("[3] 登录中...")
    login_data = {
        "username": username,
        "password": encrypted_pwd,
        "verifyCode": captcha_code,
        "loginsubmit": "1",
        "rememberMe": "1"
    }
    
    r2 = session.post("https://ndjy.nbu.edu.cn/user/login", 
                      data=login_data, 
                      headers={**headers, "Referer": "https://ndjy.nbu.edu.cn/user/login"},
                      timeout=15)
    
    print(f"登录响应: {r2.text[:200] if r2.text else 'empty'}")
    
    # 检查是否成功
    if "succeed" in r2.text or "location" in r2.text:
        print("✅ 登录成功!")
        return True
    else:
        print("❌ 登录失败，请检查账号密码或验证码")
        return False

def explore_menu():
    """探索后台菜单和功能"""
    print("\n[4] 探索后台功能...")
    
    # 尝试访问几个常见的辅导员后台路径
    paths = [
        "/home/intention",          # 就业意向
        "/vip/home",                # 教师后台首页
        "/vip/student/index",       # 学生管理
        "/vip/student/employment",  # 就业管理
        "/vip/class/index",         # 班级管理
        "/vip/intention/index",     # 意向管理
        "/campus",                  # 就业信息
        "/affair/sinfo",            # 办事大厅 - 生源信息
    ]
    
    for path in paths:
        try:
            r = session.get("https://ndjy.nbu.edu.cn" + path, timeout=10, headers=headers)
            print(f"  {path} -> {r.status_code} ({'✅' if r.status_code == 200 else '⛔'} {len(r.text)} bytes)")
            
            # 如果是200，提取页面标题
            m = re.search(r'<title>([^<]+)', r.text)
            if m:
                print(f"    标题: {m.group(1)}")
                
            # 提取菜单项
            menus = re.findall(r'<a[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', r.text)
            for href, text in menus[:20]:
                text = text.strip()
                if text and len(text) < 30 and not href.startswith('/') and not href.startswith('#'):
                    continue
                if text and len(text) < 30:
                    print(f"    链接: {text} -> {href}")
                    
            # 提取表格数据
            tables = re.findall(r'<table[^>]*>.*?</table>', r.text, re.DOTALL)
            if tables:
                print(f"    包含 {len(tables)} 个表格")
                
        except Exception as e:
            print(f"  {path} -> 错误: {e}")

def export_student_data():
    """尝试导出学生数据"""
    print("\n[5] 尝试导出数据...")
    
    # 常见的数据导出接口
    exports = [
        # 才立方系统常见的导出路径
        {"url": "/vip/student/export", "name": "学生信息导出"},
        {"url": "/vip/student/employment/export", "name": "就业信息导出"},
        {"url": "/vip/intention/export", "name": "意向数据导出"},
        {"url": "/vip/class/student/export", "name": "班级学生导出"},
    ]
    
    for exp in exports:
        try:
            r = session.get("https://ndjy.nbu.edu.cn" + exp["url"], timeout=10, headers=headers)
            if r.status_code == 200 and len(r.text) > 100:
                # 检查是页面还是文件
                ct = r.headers.get("Content-Type", "")
                if "excel" in ct or "spreadsheet" in ct or "octet" in ct:
                    filename = f"/tmp/nbu_export_{exp['name']}.xls"
                    with open(filename, "wb") as f:
                        f.write(r.content)
                    print(f"  ✅ {exp['name']} -> {filename} ({len(r.content)} bytes)")
                else:
                    print(f"  {exp['name']} -> 页面 ({len(r.text)} bytes)")
                    # 检查是否有导出按钮
                    if "export" in r.text.lower():
                        print(f"    页面包含导出相关链接")
            else:
                print(f"  {exp['name']} -> {r.status_code}")
        except Exception as e:
            print(f"  {exp['name']} -> 错误: {e}")

def try_json_api():
    """尝试JSON API接口"""
    print("\n[6] 尝试JSON API...")
    
    apis = [
        "/vip/student/list?page=1&pageSize=100",
        "/vip/intention/list?page=1&pageSize=100",
        "/vip/class/studentList?page=1&pageSize=100",
    ]
    
    for api in apis:
        try:
            r = session.get("https://ndjy.nbu.edu.cn" + api, 
                          headers={**headers, "X-Requested-With": "XMLHttpRequest", "Accept": "application/json"},
                          timeout=10)
            print(f"  {api} -> {r.status_code}")
            
            # 尝试解析JSON
            try:
                data = r.json()
                print(f"    JSON响应: {json.dumps(data, ensure_ascii=False)[:300]}")
            except:
                text_preview = r.text[:200]
                if text_preview.strip():
                    print(f"    非JSON: {text_preview}")
                else:
                    print(f"    空响应")
        except Exception as e:
            print(f"  {api} -> 错误: {e}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("用法: python3 nbu_export.py <学号> <密码>")
        print("示例: python3 nbu_export.py 256002597 你的密码")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    if login(username, password):
        explore_menu()
        export_student_data()
        try_json_api()
    else:
        print("\n提示：登录失败，检查账号密码或验证码是否正确")
