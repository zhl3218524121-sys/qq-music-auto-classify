#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主脚本：自动搜索歌曲并添加到对应歌单（Selenium 网页版）
支持断点续传 + 浏览器崩溃自动重启
"""
import json
import time
import os
import sys
from qq_music_browser import QQMusicBrowser

CONFIG = "config.json"
TASKS = "tasks.json"
FAILED = "failed_songs.json"
PROGRESS = "progress.json"  # 断点记录文件

def load_progress():
    """加载断点进度"""
    if os.path.exists(PROGRESS):
        with open(PROGRESS, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"last_index": 0, "success": 0, "failed": []}

def save_progress(last_index, success_count, failed_list):
    """保存断点进度"""
    with open(PROGRESS, "w", encoding="utf-8") as f:
        json.dump({
            "last_index": last_index,
            "success": success_count,
            "failed": failed_list
        }, f, ensure_ascii=False, indent=2)

def main():
    fast_mode = "--fast" in sys.argv

    if fast_mode:
        print("⚡ 极速模式已开启")
    else:
        print("🐢 安全模式（默认）")
        print("   加速：python 03_auto_add_selenium.py --fast")
        print()

    with open(CONFIG, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    with open(TASKS, "r", encoding="utf-8") as f:
        tasks = json.load(f)

    playlists = cfg.get("playlists", {})

    # 加载断点
    progress = load_progress()
    start_idx = progress["last_index"]
    success = progress["success"]
    failed = progress["failed"]

    if start_idx > 0:
        print(f"📌 检测到断点，从第 {start_idx+1} 首继续（已成功 {success} 首）")
        print(f"   如需从头开始，请删除 {PROGRESS} 文件")
        print()

    browser = QQMusicBrowser(debug=True, fast_mode=fast_mode)
    browser.start()

    if not browser.login():
        print("❌ 登录失败")
        browser.close()
        return

    print(f"\n🎵 共 {len(tasks)} 首，从第 {start_idx+1} 首开始处理...")
    print("⚠️  请勿关闭浏览器窗口！崩溃后会自动重启并续传\n")

    try:
        for idx in range(start_idx, len(tasks)):
            task = tasks[idx]
            name = task["name"]
            artist = task.get("artist", "")
            pl_name = task["playlist"]

            if pl_name not in playlists:
                print(f"[{idx+1}/{len(tasks)}] ⚠️ 歌单「{pl_name}」未配置，跳过")
                save_progress(idx + 1, success, failed)
                continue

            print(f"[{idx+1}/{len(tasks)}] {name} - {artist} → [{pl_name}]")

            ok = browser.search_and_click_add(name, artist, pl_name, max_retry=2)
            if ok:
                success += 1
            else:
                failed.append(task)

            # 每首保存进度
            save_progress(idx + 1, success, failed)

    except KeyboardInterrupt:
        print("\n\n⏹️ 用户中断，进度已保存")
        save_progress(idx, success, failed)
        browser.close()
        return

    browser.close()

    # 清理进度文件（全部完成）
    if os.path.exists(PROGRESS):
        os.remove(PROGRESS)

    if failed:
        with open(FAILED, "w", encoding="utf-8") as f:
            json.dump(failed, f, ensure_ascii=False, indent=2)
        print(f"\n⚠️  失败 {len(failed)} 首 → {FAILED}")
    else:
        if os.path.exists(FAILED):
            os.remove(FAILED)

    print(f"\n📊 完成: 成功 {success} / {len(tasks)}")
    print("\n💡 提示：")
    print("   - Cookie 约 3 天过期")
    print("   - 失败的歌曲建议用 QQ音乐PC端 手动批量添加")

if __name__ == "__main__":
    main()
