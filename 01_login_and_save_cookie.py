#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
首次登录并保存 Cookie
"""
from qq_music_browser import QQMusicBrowser

print("🎵 QQ音乐自动登录工具")
print("-" * 40)

browser = QQMusicBrowser(debug=True)
browser.start()
browser.login()

print("\n✅ 登录态已保存，可以运行 03_auto_add_selenium.py 了")
browser.close()
