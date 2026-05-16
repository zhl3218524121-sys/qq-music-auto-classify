#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QQ音乐网页版 Selenium 自动化操作封装
修复版 v6：支持断点续传 + Session失效自动重启
"""

import json
import os
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options



class QQMusicBrowser:
    def __init__(self, cookie_file="qq_cookies.json", headless=False, debug=False, fast_mode=False):
        self.cookie_file = cookie_file
        self.headless = headless
        self.debug = debug
        self.fast_mode = fast_mode
        self.driver = None
        self.wait = None

        if fast_mode:
            self.delay_page = 2.0
            self.delay_hover = 0.8
            self.delay_click = 1.5
            self.delay_menu = 0.5
            self.delay_confirm = 1.0
        else:
            self.delay_page = 4.0
            self.delay_hover = 2.0
            self.delay_click = 3.0
            self.delay_menu = 1.5
            self.delay_confirm = 2.0

    def start(self):
        options = Options()
        if self.headless:
            options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1600,1000")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        # 自动查找本地 chromedriver，不依赖网络下载
        driver_path = self._find_local_chromedriver()

        if driver_path:
            print(f"  📍 使用本地 ChromeDriver: {driver_path}")
            service = Service(driver_path)
            self.driver = webdriver.Chrome(service=service, options=options)
        else:
            print("\n" + "="*60)
            print("❌ 找不到 chromedriver.exe")
            print("-" * 60)
            print("请访问 https://chromedriver.chromium.org/downloads")
            print("下载对应版本后放到脚本文件夹里")
            print("="*60)
            raise FileNotFoundError("chromedriver.exe not found")

        self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
        })

        self.wait = WebDriverWait(self.driver, 20)
        self.driver.implicitly_wait(5)

    def _find_local_chromedriver(self):
        """自动查找本地已有的 chromedriver.exe"""
        candidates = []
        home = Path.home()
        # 1. webdriver_manager 缓存目录
        wdm_path = home / ".wdm" / "drivers" / "chromedriver"
        if wdm_path.exists():
            for exe in wdm_path.rglob("chromedriver.exe"):
                candidates.append(str(exe))
        # 2. 脚本同级目录
        script_dir = Path(__file__).parent
        for exe in script_dir.glob("chromedriver.exe"):
            candidates.append(str(exe))
        # 3. 当前工作目录
        for exe in Path(".").glob("chromedriver.exe"):
            candidates.append(str(exe.resolve()))
        # 4. 系统 PATH
        path_env = os.environ.get("PATH", "")
        for p in path_env.split(os.pathsep):
            exe = Path(p) / "chromedriver.exe"
            if exe.exists():
                candidates.append(str(exe))
        if candidates:
            candidates.sort(key=lambda x: os.path.getmtime(x), reverse=True)
            return candidates[0]
        return None

    def is_alive(self):
        """检查浏览器 session 是否还活着"""
        try:
            self.driver.current_url
            return True
        except:
            return False

    def restart(self):
        """重启浏览器"""
        print("  🔄 浏览器会话失效，正在重启...")
        try:
            self.driver.quit()
        except:
            pass
        time.sleep(2)
        self.start()
        return self.login()

    def save_cookies(self):
        try:
            cookies = self.driver.get_cookies()
            with open(self.cookie_file, "w", encoding="utf-8") as f:
                json.dump(cookies, f, ensure_ascii=False, indent=2)
        except:
            pass

    def load_cookies(self):
        if not os.path.exists(self.cookie_file):
            return False
        try:
            with open(self.cookie_file, "r", encoding="utf-8") as f:
                cookies = json.load(f)
            for cookie in cookies:
                cookie.pop("sameSite", None)
                try:
                    self.driver.add_cookie(cookie)
                except:
                    pass
            return True
        except:
            return False

    def is_logged_in(self):
        try:
            self.driver.find_element(By.XPATH, "//a[contains(text(),'退出') or contains(@title,'退出')]")
            return True
        except:
            pass
        try:
            login_btn = self.driver.find_element(By.XPATH, "//*[contains(text(),'登录') or contains(text(),'立即登录')]")
            return False
        except:
            return True

    def login(self):
        self.driver.get("https://y.qq.com")
        time.sleep(3)

        if self.load_cookies():
            self.driver.refresh()
            time.sleep(3)

        if self.is_logged_in():
            print("✅ 已检测到登录状态")
            return True

        print("\n" + "="*50)
        print("⚠️ 未登录，请在新打开的浏览器窗口中：")
        print("  1. 点击页面右上角的「登录」按钮")
        print("  2. 选择「QQ登录」→ 扫码或密码登录")
        print("  3. 登录成功后，回到此终端按回车继续...")
        print("="*50)
        input("\n按回车确认已登录...")

        self.save_cookies()
        return True

    def search_and_click_add(self, name, artist, playlist_name, max_retry=2):
        """
        搜索并添加歌曲到歌单，支持自动重试和浏览器重启
        """
        for attempt in range(max_retry):
            try:
                if not self.is_alive():
                    if not self.restart():
                        return False

                return self._do_search_and_add(name, artist, playlist_name)

            except Exception as e:
                err_msg = str(e).lower()
                if "invalid session id" in err_msg or "no such window" in err_msg or "disconnected" in err_msg:
                    print(f"  ⚠️ 浏览器会话断开，尝试重启 ({attempt+1}/{max_retry})")
                    if not self.restart():
                        return False
                    # 重启后重试一次
                    try:
                        return self._do_search_and_add(name, artist, playlist_name)
                    except Exception as e2:
                        print(f"  ❌ 重启后仍然失败: {e2}")
                        return False
                else:
                    print(f"  ❌ 添加失败: {e}")
                    if self.debug:
                        self._screenshot("error.png")
                    return False

        return False

    def _do_search_and_add(self, name, artist, playlist_name):
        keyword = f"{name} {artist}".strip()
        print(f"  🔍 搜索: {keyword}")

        search_url = f"https://y.qq.com/n/ryqq/search?w={keyword}"
        self.driver.get(search_url)
        time.sleep(self.delay_page)

        self._close_popup()

        items = self._get_song_items()
        if not items:
            print("  ❌ 未找到歌曲列表")
            if self.debug:
                self._screenshot("search_no_items.png")
            return False

        best_item = self._find_best_match(name, artist, items)
        if not best_item:
            print("  ❌ 未匹配到合适歌曲")
            return False

        return self._add_to_playlist(best_item, playlist_name)

    def _get_song_items(self):
        selectors = [
            ".songlist__item",
            ".mod_songlist .songlist__list > li",
            ".search_result .mod_songlist li",
            "ul.songlist__list > li",
            "[class*='songlist__item']",
            ".list_item"
        ]

        for sel in selectors:
            try:
                items = self.driver.find_elements(By.CSS_SELECTOR, sel)
                if items and len(items) > 0:
                    if self.debug:
                        print(f"    选择器 {sel} 找到 {len(items)} 项")
                    return items
            except:
                continue
        return []

    def _find_best_match(self, name, artist, items):
        best_item = None
        best_score = -1

        for item in items[:8]:
            try:
                s_name = ""
                name_selectors = [
                    ".songlist__songname_txt span",
                    ".songlist__songname",
                    ".js_song",
                    "a[title]",
                    ".song_name",
                    "span[class*='songname']"
                ]
                for ns in name_selectors:
                    try:
                        s_name = item.find_element(By.CSS_SELECTOR, ns).text.strip()
                        if s_name:
                            break
                    except:
                        continue

                s_artist = ""
                artist_selectors = [
                    ".songlist__artist",
                    ".playlist__author",
                    ".singer_name",
                    ".author",
                    "[class*='artist']",
                    "[class*='singer']"
                ]
                for ars in artist_selectors:
                    try:
                        s_artist = item.find_element(By.CSS_SELECTOR, ars).text.strip()
                        if s_artist:
                            break
                    except:
                        continue

                score = 0
                name_lower = name.lower().replace(" ", "")
                s_name_lower = s_name.lower().replace(" ", "")
                if name_lower in s_name_lower or s_name_lower in name_lower:
                    score += 10

                if artist:
                    artist_lower = artist.lower().replace(" ", "")
                    s_artist_lower = s_artist.lower().replace(" ", "")
                    if artist_lower in s_artist_lower or s_artist_lower in artist_lower:
                        score += 5

                if score > best_score:
                    best_score = score
                    best_item = item

                if self.debug:
                    print(f"    候选: {s_name} - {s_artist} (score={score})")

            except Exception as e:
                if self.debug:
                    print(f"    解析项异常: {e}")
                continue

        return best_item

    def _add_to_playlist(self, item, playlist_name):
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", item)
            time.sleep(0.5 if self.fast_mode else 1)

            actions = ActionChains(self.driver)
            actions.move_to_element(item).perform()
            time.sleep(self.delay_hover)

            add_btn = self._find_add_button(item)
            if not add_btn:
                print("  ❌ 找不到「添加到歌单」按钮")
                if self.debug:
                    self._screenshot("no_add_btn.png")
                return False

            try:
                add_btn.click()
            except:
                self.driver.execute_script("arguments[0].click();", add_btn)

            time.sleep(self.delay_click)

            found = self._click_playlist_anywhere(playlist_name)

            if not found:
                print(f"  ❌ 未找到歌单「{playlist_name}」")
                if self.debug:
                    self._screenshot("playlist_not_found.png")
                return False

            return True

        except Exception as e:
            print(f"  ❌ 添加过程异常: {e}")
            if self.debug:
                self._screenshot("error.png")
            return False

    def _find_add_button(self, item):
        selectors = [
            ".list_menu__add",
            "a[title='添加到歌单']",
            "a[title*='添加']",
            ".songlist__add",
            ".js_addto",
            ".icon-add",
            "[class*='add']",
            ".mod_list_menu a"
        ]

        for sel in selectors:
            try:
                btns = item.find_elements(By.CSS_SELECTOR, sel)
                for btn in btns:
                    title = btn.get_attribute("title") or ""
                    if "添加" in title or "add" in sel:
                        if btn.is_displayed():
                            return btn
            except:
                continue

        for sel in selectors:
            try:
                btns = self.driver.find_elements(By.CSS_SELECTOR, sel)
                for btn in btns:
                    if btn.is_displayed():
                        try:
                            btn_loc = btn.location
                            item_loc = item.location
                            if abs(btn_loc['y'] - item_loc['y']) < 100:
                                return btn
                        except:
                            pass
            except:
                continue

        return None

    def _click_playlist_anywhere(self, playlist_name):
        time.sleep(self.delay_menu)

        menu_item_tags = ["li", "div", "a", "span", "p"]
        for tag in menu_item_tags:
            try:
                items = self.driver.find_elements(By.CSS_SELECTOR, tag)
                for it in items:
                    if it.is_displayed() and playlist_name in it.text:
                        self._safe_click(it)
                        time.sleep(self.delay_confirm)
                        print(f"  ✅ 已添加到 [{playlist_name}]")
                        return True
            except:
                continue

        try:
            xpath = f"//*[contains(text(), '{playlist_name}')]"
            matches = self.driver.find_elements(By.XPATH, xpath)
            for m in matches:
                if m.is_displayed() and m.size['height'] > 10:
                    self._safe_click(m)
                    time.sleep(self.delay_confirm)
                    print(f"  ✅ 已添加到 [{playlist_name}] (XPath)")
                    return True
        except:
            pass

        try:
            xpath = f"//*[contains(text(), '{playlist_name}')]/parent::*"
            matches = self.driver.find_elements(By.XPATH, xpath)
            for m in matches:
                if m.is_displayed() and m.size['height'] > 20:
                    self._safe_click(m)
                    time.sleep(self.delay_confirm)
                    print(f"  ✅ 已添加到 [{playlist_name}] (父元素)")
                    return True
        except:
            pass

        return False

    def _safe_click(self, element):
        try:
            element.click()
        except:
            self.driver.execute_script("arguments[0].click();", element)

    def _close_popup(self):
        close_selectors = [
            ".popup_close",
            ".mod_popup .close",
            ".btn_close",
            "[class*='close'] i",
            ".icon_close"
        ]
        for sel in close_selectors:
            try:
                btns = self.driver.find_elements(By.CSS_SELECTOR, sel)
                for btn in btns:
                    if btn.is_displayed():
                        try:
                            btn.click()
                        except:
                            self.driver.execute_script("arguments[0].click();", btn)
                        time.sleep(0.3)
            except:
                pass

    def _screenshot(self, filename):
        try:
            path = f"debug_{filename}"
            self.driver.save_screenshot(path)
            print(f"    📸 截图已保存: {path}")
        except:
            pass

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
