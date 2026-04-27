import os
import cv2
import pandas as pd
import numpy as np
from datetime import datetime

# ===== 参数输入区 =====
image_folder = input("请输入图片文件夹路径: ").strip()
class_input = input("请输入类别映射（如 1:苔白,2:苔黄,3:苔少）: ").strip()
class_mapping = {}
for item in class_input.split(','):
    k, v = item.split(':')
    class_mapping[k.strip()] = v.strip()
excel_path = input("请输入输出Excel文件路径（如 result.xlsx）: ").strip()
# =====================

def imread_unicode(path):
    try:
        with open(path, 'rb') as f:
            img_array = np.frombuffer(f.read(), np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        return img
    except Exception as e:
        print(f'读取图片失败: {path}, 错误: {e}')
        return None

# 初始化
images = [f for f in os.listdir(image_folder) if f.lower().endswith((".jpg", ".png", ".jpeg"))]
labels = {img: "" for img in images}  # 存储标签

# ===== 断点续标功能 =====
if os.path.exists(excel_path):
    df_exist = pd.read_excel(excel_path)
    for idx, row in df_exist.iterrows():
        img_name = str(row["图片名"]).strip()  # 只保留主名
        label = str(row["标签"]).strip()
        if label and label != 'nan':
            # 恢复labels（需加后缀匹配）
            for ext in [".jpg", ".png", ".jpeg"]:
                full_name = img_name + ext
                if full_name in labels:
                    labels[full_name] = label
                    break
    # 只保留未标注的图片
    images = [img for img in images if not labels[img]]
else:
    df_exist = None

print(f"待标注图片数量: {len(images)}")
if len(images) == 0:
    print("所有图片已标注完成，无需继续。")
    exit(0)

current_idx = 0

# 创建窗口并设置大小
cv2.namedWindow("Image Labeling Tool", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Image Labeling Tool", 800, 800)

def save_to_excel(labels, excel_path):
    import pandas as pd
    try:
        df = pd.DataFrame([
            (os.path.splitext(name)[0], label)
            for name, label in labels.items() if label and label != 'nan'
        ], columns=["图片名", "标签"])
        df.to_excel(excel_path, index=False)
        print(f"进度已保存到: {excel_path}")
    except PermissionError:
        print(f"Excel文件被占用，未能保存本次进度，请关闭 {excel_path} 后再试。")

while current_idx < len(images):
    img_name = images[current_idx]
    img_path = os.path.join(image_folder, img_name)
    img = imread_unicode(img_path)
    if img is None:
        print(f"无法读取图片: {img_path}，请检查文件是否存在或路径是否有中文/特殊字符。")
        current_idx += 1
        continue
    
    # 显示图片名和操作提示
    display_img = img.copy()
    # 文件名更大更醒目
    cv2.putText(display_img, f"图片: {img_name}", (20, 80), 
                cv2.FONT_HERSHEY_SIMPLEX, 2.5, (0, 255, 255), 5)
    cv2.putText(display_img, f"当前标签: {labels[img_name]}", (20, 160), 
                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
    cv2.putText(display_img, "操作: 数字键标记 | ESC退出 | DEL删除标签 | S保存", (20, 220), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

    # 绘制标签按钮
    button_start_y = display_img.shape[0] - 120
    button_height = 80
    button_width = 220
    button_gap = 30
    button_x = 30
    for idx, (num, label) in enumerate(class_mapping.items()):
        x1 = button_x + idx * (button_width + button_gap)
        y1 = button_start_y
        x2 = x1 + button_width
        y2 = y1 + button_height
        color = (0, 128, 255) if labels[img_name] == num else (180, 180, 180)
        cv2.rectangle(display_img, (x1, y1), (x2, y2), color, -1)
        cv2.putText(display_img, f"{num}: {label}", (x1 + 20, y1 + 55),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 3)

    cv2.imshow("Image Labeling Tool", display_img)
    
    # 检测按键
    key = cv2.waitKey(0) & 0xFF
    
    if key == 27:  # ESC退出
        break
    elif key == 8:  # DEL删除当前标签
        labels[img_name] = ""
    elif key == 32:  # SPACE跳过
        current_idx += 1
    elif key == 115 or key == 83:  # S键或s键保存进度
        save_to_excel(labels, excel_path)
    elif 49 <= key <= 57:  # 数字1-9
        num = chr(key)
        if num in class_mapping:
            labels[img_name] = num
            print(f"你标注了：{num}")
            save_to_excel(labels, excel_path)
            current_idx += 1  # 自动下一张

# 保存Excel（带时间戳），只保存有标签的图片
save_to_excel(labels, excel_path)

cv2.destroyAllWindows()
print(f"标注完成！结果已保存到: {excel_path}")