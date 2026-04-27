import os
import time
import subprocess
from playwright.sync_api import sync_playwright

# 屏蔽 Node.js 弃用警告，保持控制台整洁
os.environ["NODE_OPTIONS"] = "--no-deprecation"

# ================= 配置 =================
DYAD_EXE = r"C:\Users\李挺一\AppData\Local\dyad\dyad.exe"
BASE_MD_DIR = r"C:\huyanjing\CogGen\web_gen"
DEBUG_PORT = 9224
WAIT_TIME = 50  # 发送 Prompt 后的缓冲等待时间
# =======================================

def scan_md_files():
    """扫描目录下的 MD 文件"""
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
    """彻底强杀现有的 Dyad 进程"""
    try:
        os.system("taskkill /IM dyad.exe /F /T >nul 2>&1")
        print("已清理旧的 Dyad 进程")
        time.sleep(2)
    except:
        pass

def start_dyad():
    """启动 Dyad 并开启 CDP 调试"""
    print(f"启动 Dyad (端口: {DEBUG_PORT})...")
    subprocess.Popen([
        DYAD_EXE,
        f"--remote-debugging-port={DEBUG_PORT}"
    ])
    print("等待应用完全启动...")
    time.sleep(12)

def run_pipeline():
    """主流水线任务"""
    files = scan_md_files()
    if not files:
        print("错误：未找到 MD 文件，请检查路径。")
        return

    print(f"找到 {len(files)} 个文件，准备开始投喂...")

    # 1. 初始启动
    kill_dyad()
    start_dyad()

    with sync_playwright() as p:
        try:
            # 2. 连接到 Dyad 端口
            browser = p.chromium.connect_over_cdp(f"http://localhost:{DEBUG_PORT}")
            context = browser.contexts[0]
            page = context.pages[0]
            print(f"成功连接 Dyad！当前页面: {page.title()}")

            for i, path in enumerate(files):
                filename = os.path.basename(path)
                chat_name = filename.replace("_website_design.md", "")
                
                print(f"\n>>> [{i+1}/{len(files)}] 正在处理: {filename}")

                # --- 步骤 A: 如果不是第一个文件，点击精准的 Apps 按钮重置界面 ---
                if i > 0:
                    try:
                        print("点击精确的 'Apps' 按钮重置界面...")
                        # 使用 exact=True 确保只点击只有这四个字母的元素
                        # 并且它应该在侧边栏容器内
                        apps_btn = page.get_by_text("Apps", exact=True).first
                        apps_btn.click(timeout=5000)
                        time.sleep(4) # 等待界面跳回初始状态
                    except Exception as e:
                        print(f"点击 Apps 失败，尝试暴力点击左侧图标位置: {e}")
                        page.mouse.click(35, 120) 
                        time.sleep(4)

                # --- 步骤 B: 读取内容并发送 ---
                with open(path, "r", encoding="utf-8") as f:
                    md_content = f.read()

                try:
                    # 定位那个带“让 Dyad 来构建” placeholder 的输入框
                    # 通常是页面中最后一个可编辑元素
                    input_selector = '[contenteditable=true], textarea, [placeholder*="让 Dyad"]'
                    page.wait_for_selector(input_selector, timeout=15000)
                    input_box = page.locator(input_selector).last
                    
                    input_box.click()
                    prompt = f"请根据以下内容生成网页：\n\n{md_content}"
                    input_box.fill(prompt)
                    page.keyboard.press("Enter")
                    print("Prompt 已发送。")

                    # 给 UI 一点反应时间
                    time.sleep(WAIT_TIME)

                    # --- 步骤 C: 重命名会话 ---
                    try:
                        # 查找顶部的“新建聊天”或当前活跃的标题
                        # 排除掉侧边栏的“最近的聊天”列表
                        title_area = page.locator('header [contenteditable=true], .chat-header [contenteditable=true]').first
                        if not title_area.is_visible():
                            # 备选：点击页面最上方显示的“新建聊天”文字
                            title_area = page.get_by_text("新建聊天").first
                        
                        title_area.click()
                        time.sleep(0.5)
                        page.keyboard.press("Control+A")
                        page.keyboard.press("Backspace")
                        page.keyboard.type(chat_name)
                        page.keyboard.press("Enter")
                        print(f"已重命名为: {chat_name}")
                    except:
                        print("重命名操作未成功，已跳过。")

                except Exception as e:
                    print(f"处理任务 {filename} 时发生异常: {e}")

            print("\n====================================")
            print("🎉 所有 MD 文件已按流水线投喂完毕！")

        except Exception as e:
            print(f"CDP 连接失败，请检查端口是否被占用: {e}")

if __name__ == "__main__":
    run_pipeline()