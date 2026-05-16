#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把分类结果 txt 转换为 tasks.json
"""
import json
import csv
import re
import sys
import io
from pathlib import Path

# 修复 Windows 终端 emoji 输出乱码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

INPUT_DIR = "分类结果"
OUTPUT = "tasks.json"
CONFIG_FILE = "config.json"

def parse_txt(filepath):
    songs = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = re.split(r"\s+[-–—]\s+", line, maxsplit=1)
            if len(parts) == 2:
                songs.append({"name": parts[0].strip(), "artist": parts[1].strip()})
            else:
                songs.append({"name": line, "artist": ""})
    return songs

def parse_csv(filepath):
    songs = []
    with open(filepath, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("歌曲名") or row.get("name") or row.get("song") or "未知"
            artist = row.get("歌手") or row.get("artist") or row.get("singer") or "未知"
            songs.append({"name": name, "artist": artist})
    return songs

def load_existing_config():
    """读取已有的 config.json，如果不存在则返回空字典"""
    config_path = Path(CONFIG_FILE)
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"playlists": {}}


def generate_config(playlist_names):
    """根据分类结果自动生成/更新 config.json"""
    config = load_existing_config()
    existing_playlists = config.get("playlists", {})
    new_playlists = {}
    has_changes = False

    for name in sorted(playlist_names):
        if name in existing_playlists:
            # 保留已有的映射关系
            new_playlists[name] = existing_playlists[name]
        else:
            # 新发现的分类，默认 1:1 映射
            new_playlists[name] = name
            has_changes = True
            print(f"   🆕 发现新歌单: '{name}'")

    config["playlists"] = new_playlists

    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    if has_changes:
        print(f"\n📝 已自动更新 {CONFIG_FILE}，请检查歌单名称映射是否正确")
    else:
        print(f"\n📝 {CONFIG_FILE} 无需更新")

    return config


def main():
    tasks = []
    input_path = Path(INPUT_DIR)
    if not input_path.exists():
        print(f"❌ 找不到 '{INPUT_DIR}' 文件夹，请把分类 txt 放进来")
        return

    playlist_names = set()

    for fp in sorted(input_path.iterdir()):
        if fp.suffix not in (".txt", ".csv"):
            continue
        playlist_name = fp.stem
        if playlist_name in ("未分类", "分类报告"):
            continue

        print(f"📄 读取: {fp.name}")
        if fp.suffix == ".csv":
            songs = parse_csv(fp)
        else:
            songs = parse_txt(fp)

        playlist_names.add(playlist_name)

        for s in songs:
            tasks.append({
                "name": s["name"],
                "artist": s["artist"],
                "playlist": playlist_name
            })

    # 生成/更新 config.json
    print()
    generate_config(playlist_names)

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 共生成 {len(tasks)} 条任务 → {OUTPUT}")
    print("下一步：运行 03_auto_add_selenium.py")

if __name__ == "__main__":
    main()
