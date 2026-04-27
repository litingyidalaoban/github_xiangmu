import json
import os
import time
from playwright.sync_api import sync_playwright
#     npm run start -- --remote-debugging-port=9225
# ================= 配置 =================
# 确保此处的端口与你手动启动时填写的端口一致
DEBUG_PORT = 9225
BASE_MD_DIR = r"C:\huyanjing\CogGen\playwright调用dyad生成脚本\md_files"

##注释BASE_MD_DIR = r"D:\Deeplearning\Project\CogGen\web_gen\pages_gen_deep\web_design"
# gen_model = "_claude"
gen_model = "_gemini"
# =======================================
STATUS_JSON_DIR = r"D:\dyad-apps"

def get_existing_apps():
    """读取 JSON 文件，获取已经生成的 app 列表"""
    # 构造文件路径，例如: D:\dyad-apps\app_status_claude.json
    json_path = os.path.join(STATUS_JSON_DIR, f"app_status{gen_model}.json")
    existing_names = set()
    
    if not os.path.exists(json_path):
        print(f"提示：状态文件不存在，将处理所有文件: {json_path}")
        return existing_names

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            # 提取 apps 列表中的 app 字段
            for item in data.get("apps", []):
                existing_names.add(item.get("app"))
        print(f"已从 JSON 加载 {len(existing_names)} 个已存在的 App，将跳过它们。")
    except Exception as e:
        print(f"读取 JSON 出错: {e}")
    
    return existing_names

    
def scan_md_files():
    md_files = []
    if not os.path.exists(BASE_MD_DIR):
        print(f"错误：路径不存在 {BASE_MD_DIR}")
        return md_files

    # 获取需要排除的名称
    excluded_apps = get_existing_apps()

    for f in os.listdir(BASE_MD_DIR):
        if f.endswith(".md"):
            app_name_from_file = f.replace(".md", "")
            
            # 逻辑判断：如果文件名（不含后缀）在排除列表中，则跳过
            if app_name_from_file in excluded_apps:
                print(f"跳过已存在的项目: {f}")
                continue
                
            md_files.append(os.path.join(BASE_MD_DIR, f))
    return md_files

def wait_for_generation(page, timeout=240):
    print("等待 AI 生成网页...")
    try:
        # 初始缓冲，等待后端响应
        time.sleep(20)
        # 检查生成是否完成
        page.wait_for_selector("text=App:", timeout=timeout * 1000)
        time.sleep(5)
        print("检测到生成完成 ✅")
    except Exception as e:
        print(f"⚠️ 监测超时，尝试继续: {e}")

def rename_app(page, new_name):
    try:
        print(f"--- 开始重命名: {new_name} ---")
        # 点击状态栏
        app_status_btn = page.locator("button:has-text('App:'), [data-testid*='app-status']").first
        app_status_btn.click(timeout=10000)
        time.sleep(2)

        # 点击铅笔图标
        rename_btn = page.locator('button[data-testid="app-details-rename-app-button"]')
        rename_btn.click(force=True)
        time.sleep(2)

        # 清空并输入
        input_box = page.locator('input[type="text"]:visible, input:not([type]):visible').last
        input_box.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type(new_name)
        time.sleep(1)

        # 确认重命名
        continue_btn = page.locator('button:has-text("Continue"), button:has-text("继续")')
        if continue_btn.is_visible():
            continue_btn.click()
        
        final_btn = page.locator('button:has-text("Rename app and folder")')
        final_btn.click()
        print(f"🎉 重命名成功: {new_name}")
        time.sleep(2)
    except Exception as e:
        print(f"❌ 重命名失败: {e}")

def reset_to_apps(page):
    try:
        print("返回 Apps 列表...")
        apps_link = page.locator('a[href="/"], button:has-text("Apps")').first
        apps_link.click(timeout=5000)
    except:
        page.mouse.click(30, 45) 
    time.sleep(3)

def run_pipeline():
    files = scan_md_files()
    if not files:
        return

    print(f"找到 {len(files)} 个文件，准备执行...")

    with sync_playwright() as p:
        try:
            # 直接连接已经打开的浏览器端口
            browser = p.chromium.connect_over_cdp(f"http://localhost:{DEBUG_PORT}")
            context = browser.contexts[0]
            # 确保至少有一个页面
            if not context.pages:
                page = context.new_page()
            else:
                page = context.pages[0]

            for i, path in enumerate(files):
                filename = os.path.basename(path)
                app_name = filename.replace(".md", "")
                print(f"\n>>> [{i+1}/{len(files)}] 处理中: {filename}")

                # 如果不是第一个，先回到首页
                if i > 0:
                    reset_to_apps(page)
                    try:
                        page.locator('button:has-text("New App")').click(timeout=8000)
                    except:
                        page.mouse.click(100, 80)
                    time.sleep(2)

                # 读取文件
                with open(path, "r", encoding="utf-8") as f:
                    md_content = f.read()

                # 输入并提交
                input_selector = '[contenteditable=true], textarea, [placeholder*="Dyad"]'
                page.wait_for_selector(input_selector, timeout=20000)
                input_box = page.locator(input_selector).last
                input_box.fill(md_content)
                time.sleep(1)
                page.keyboard.press("Enter")

                # 等待任务完成
                wait_for_generation(page)
                rename_app(page, app_name + gen_model)

            print("\n✅ 所有任务已完成！")
            
        except Exception as e:
            print(f"无法连接到 Dyad，请检查是否手动开启了 9225 端口: {e}")

if __name__ == "__main__":
    run_pipeline()