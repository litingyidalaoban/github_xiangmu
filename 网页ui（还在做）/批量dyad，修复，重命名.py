import os
import time
import subprocess
from playwright.sync_api import sync_playwright

# ================= 配置 =================
DYAD_EXE = r"C:\Users\李挺一\AppData\Local\dyad\dyad.exe"
BASE_MD_DIR = r"C:\huyanjing\Mind2web\generated_md_files"
DEBUG_PORT = 9225
# =======================================

def scan_md_files():
    md_files = []
    if not os.path.exists(BASE_MD_DIR):
        print(f"❌ 路径不存在: {BASE_MD_DIR}")
        return md_files
    for root, dirs, files in os.walk(BASE_MD_DIR):
        for f in files:
            if f.endswith(".md"):
                md_files.append(os.path.join(root, f))
    return md_files

def kill_dyad():
    os.system("taskkill /IM dyad.exe /F /T >nul 2>&1")
    time.sleep(2)

def start_dyad():
    print(f"启动 Dyad (端口: {DEBUG_PORT})...")
    subprocess.Popen([DYAD_EXE, f"--remote-debugging-port={DEBUG_PORT}"])
    print("等待应用加载 (15s)...")
    time.sleep(15)

def monitor_generation_and_fix(page):
    """监控并修复错误"""
    print("开始监控生成状态与 AI 修复...")
    while True:
        cancel_btn = page.get_by_role("button", name="取消生成")
        if cancel_btn.is_visible():
            time.sleep(5)
            continue
        
        print("「取消生成」消失，检查 Fix 按钮...")
        fix_btn = page.get_by_role("button", name="Fix error with AI")
        if fix_btn.is_visible():
            print("点击 Fix error with AI...")
            fix_btn.click()
            time.sleep(10)
        else:
            break

def check_preview_and_rename(page, app_name):
    """重启、检查预览要素并执行重命名流程"""
    try:
        # 1. 确保预览面板已展开
        restart_btn = page.get_by_role("button", name="Restart")
        if not restart_btn.is_visible():
            print("⚠️ 未检测到 Restart 按钮，尝试展开预览面板...")
            page.get_by_test_id("toggle-preview-panel-button").click()
            time.sleep(2) # 等待面板展开动画

        # 2. 点击 Restart
        print("执行预览重启 (Restart)...")
        page.get_by_role("button", name="Restart").click()
        print("等待重启加载 (20s)...")
        time.sleep(20)

        # 3. 检查预览内容
        preview_frame = page.locator("[data-testid=\"preview-iframe-element\"]").content_frame
        target_div = preview_frame.locator("div").nth(2)
        if target_div.count() > 0:
            print("✅ 预览检测正常。")
        else:
            print("⚠️ 预览检测可能无要素。")

        # 4. 重命名
        print(f"开始重命名流程 -> {app_name}")
        page.get_by_test_id("title-bar-app-name-button").click()
        time.sleep(1)
        page.get_by_test_id("app-details-rename-app-button").click()
        time.sleep(1)
        
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        page.keyboard.type(app_name)
        
        page.get_by_role("button", name="Continue").click()
        page.get_by_role("button", name="Recommended Rename app and").click()
        print(f"🎉 项目 {app_name} 重命名成功！")

    except Exception as e:
        print(f"❌ 重命名环节出错: {e}")

def run_zero_to_one_pipeline():
    files = scan_md_files()
    if not files: return

    kill_dyad()
    start_dyad()

    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(f"http://localhost:{DEBUG_PORT}")
            context = browser.contexts[0]
            page = context.pages[0]

            for i, path in enumerate(files):
                filename = os.path.basename(path)
                app_name = os.path.splitext(filename)[0]
                
                print(f"\n>>> [任务 {i+1}/{len(files)}] {filename}")

                try:
                    if i > 0:
                        page.get_by_role("link", name="Apps").click()
                        time.sleep(5)

                    with open(path, "r", encoding="utf-8") as f:
                        md_content = f.read()
                    
                    page.get_by_role("textbox").fill(md_content)
                    time.sleep(1)
                    page.get_by_role("button", name="Send message").click()
                    
                    # --- 核心修改点 ---
                    print("初始生成中，等待 150 秒...")
                    time.sleep(150)

                    # 判断是否需要展开面板
                    if not page.get_by_role("button", name="Restart").is_visible():
                        print("检测到预览面板未打开，执行展开操作...")
                        page.get_by_test_id("toggle-preview-panel-button").click()
                        time.sleep(2)
                    # -----------------

                    monitor_generation_and_fix(page)
                    check_preview_and_rename(page, app_name)

                except Exception as e:
                    print(f"❌ 任务 {filename} 异常: {e}")
                    try:
                        page.get_by_role("link", name="Apps").click()
                        time.sleep(3)
                    except: pass

            print("\n🎉 全部处理完毕！")

        except Exception as e:
            print(f"❌ 主连接失败: {e}")

if __name__ == "__main__":
    run_zero_to_one_pipeline()