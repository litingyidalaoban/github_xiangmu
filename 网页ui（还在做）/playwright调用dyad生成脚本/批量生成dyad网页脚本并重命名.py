import os
import time
import subprocess
from playwright.sync_api import sync_playwright

# ================= 配置 =================
DYAD_EXE = r"C:\Users\李挺一\AppData\Local\dyad\dyad.exe"
BASE_MD_DIR = r"C:\huyanjing\CogGen\web_gen"
DEBUG_PORT = 9225
# =======================================

def scan_md_files():
    md_files = []
    if not os.path.exists(BASE_MD_DIR):
        return md_files
    for folder in os.listdir(BASE_MD_DIR):
        if not folder.startswith("md_"):
            continue
        folder_path = os.path.join(BASE_MD_DIR, folder)
        if not os.path.isdir(folder_path):
            continue
        for f in os.listdir(folder_path):
            if f.endswith("_website_design.md"):
                md_files.append(os.path.join(folder_path, f))
    return md_files

def kill_dyad():
    try:
        os.system("taskkill /IM dyad.exe /F /T >nul 2>&1")
        print("已清理旧的 Dyad 进程")
        time.sleep(2)
    except:
        pass

def start_dyad():
    print(f"启动 Dyad (端口: {DEBUG_PORT})...")
    subprocess.Popen([
        DYAD_EXE,
        f"--remote-debugging-port={DEBUG_PORT}"
    ])
    print("等待应用完全启动...")
    time.sleep(12)

def wait_for_generation(page, timeout=180):
    print("等待生成完成...")
    try:
        # 等 App:xxx 出现
        time.sleep(40)
        page.wait_for_selector("text=App:", timeout=timeout * 1000)
        # 再等 iframe（网页预览）
        page.wait_for_selector("iframe", timeout=timeout * 1000)
        print("检测到生成完成 ✅")
        time.sleep(2) # 稳一手
    except:
        print("⚠️ 未检测到完整生成信号，继续尝试重命名")

def rename_app(page, new_name):
    """
    使用精准的 test_id 进行重命名
    """
    try:
        print(f"--- 开始重命名流程: {new_name} ---")

        # 1. 点击左上角 "App:xxxx" 进入详情页
        # 这里建议加上 wait_for，确保详情页入口是可点击的
        app_status_btn = page.locator("text=App:").first
        app_status_btn.click(timeout=10000)
        print("已进入详情页，等待重命名按钮出现...")
        
        # 2. 使用你获取到的 test_id 定位铅笔按钮
        # 增加 wait_for_selector 确保元素在内存中加载完成
        rename_btn_selector = 'data-testid=app-details-rename-app-button'
        page.wait_for_selector(rename_btn_selector, state="visible", timeout=10000)
        
        pencil_btn = page.get_by_test_id("app-details-rename-app-button")
        
        # 强制点击，防止被其他透明层遮挡
        pencil_btn.click(force=True)
        print("✅ 已点击铅笔图标")
        time.sleep(1.5)

        # 3. 输入新名字 (MD文件名)
        # 弹窗出现后，定位输入框
        # 如果 test_id 点击后弹出了 input，通常它会获得焦点
        input_box = page.locator('input:visible').last
        input_box.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type(new_name)
        time.sleep(0.5)

        # 4. 点击 Continue
        # 如果 Continue 也有 test_id 最好，没有的话用 role 匹配
        page.get_by_role("button", name="Continue").click()
        print("- 点击 Continue")
        time.sleep(1)

        # 5. 点击最终确认按钮
        final_btn = page.get_by_text("Rename app and folder", exact=True)
        final_btn.click(timeout=5000)
        print(f"🎉 重命名完成: {new_name}")
        
        # 给 UI 刷新留 2 秒缓冲，避免立即 reset 导致冲突
        time.sleep(2)

    except Exception as e:
        print(f"❌ 重命名失败，请检查 test_id 是否一致: {e}")

def reset_to_apps(page):
    """
    回到 Apps 列表页面
    """
    try:
        print("正在重置到 Apps 列表...")
        # 尝试点击左侧菜单栏的 Apps
        page.get_by_role("link", name="Apps").click(timeout=5000)
    except:
        try:
            page.get_by_text("Apps", exact=True).first.click(timeout=3000)
        except:
            print("Apps 点击失败，使用坐标 fallback")
            page.mouse.click(30, 45) # 侧边栏 Apps 图标位置一般在左上
    time.sleep(3)

def run_pipeline():
    files = scan_md_files()
    if not files:
        print("错误：未找到 MD 文件，请检查路径。")
        return

    print(f"找到 {len(files)} 个文件，准备开始投喂...")

    kill_dyad()
    start_dyad()

    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(f"http://localhost:{DEBUG_PORT}")
            context = browser.contexts[0]
            page = context.pages[0]

            print(f"成功连接 Dyad！当前页面: {page.title()}")

            for i, path in enumerate(files):
                filename = os.path.basename(path)
                # 提取文件名作为 App 名字
                app_name = filename.replace("_website_design.md", "")

                print(f"\n>>> [{i+1}/{len(files)}] 正在处理: {filename}")

                # Step A: 只有在第二个及以后的任务时才需要重置回 Apps 列表
                if i > 0:
                    reset_to_apps(page)
                    # 点击 "New App" 开始新任务
                    try:
                        page.get_by_text("New App").click(timeout=5000)
                        time.sleep(2)
                    except:
                        page.mouse.click(100, 80) # New App 按钮坐标 fallback

                # Step B: 读取 MD 并输入
                with open(path, "r", encoding="utf-8") as f:
                    md_content = f.read()

                try:
                    #定位 Prompt 输入框
                    input_selector = '[contenteditable=true], textarea, [placeholder*="让 Dyad"]'
                    page.wait_for_selector(input_selector, timeout=15000)
                    input_box = page.locator(input_selector).last

                    input_box.click()
                    prompt = f"请根据以下内容生成网页：\n\n{md_content}"
                    
                    # 使用 fill 会比 type 快且稳
                    input_box.fill(prompt)
                    page.keyboard.press("Enter")
                    print("Prompt 已发送，开始生成...")

                    # Step C: 等待生成完成
                    wait_for_generation(page)

                    #Step D: 执行重命名 (核心修改点)
                    rename_app(page, app_name)

                except Exception as e:
                    print(f"处理任务 {filename} 异常: {e}")

            print("\n====================================")
            print("🎉 所有任务全部完成！")

        except Exception as e:
            print(f"CDP 连接或执行失败: {e}")

if __name__ == "__main__":
    run_pipeline()