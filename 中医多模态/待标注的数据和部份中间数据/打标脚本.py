import cv2
import os
import json

# 配置
image_dir = "/Users/roseprince/Desktop/TCM/pics"  # 需要标注的图片目录
output_json = "points_annotations.json"    # 输出的 JSON 文件
window_name = "Image Annotation"

# 保存所有标注结果
annotations = {}

def mouse_callback(event, x, y, flags, param):
    """鼠标回调：左键点击记录点"""
    if event == cv2.EVENT_LBUTTONDOWN:
        annotations[current_image].append((x, y))
        print(f"[{current_image}] 添加点坐标: ({x}, {y})")

# 遍历图片
image_files = [f for f in os.listdir(image_dir) if f.lower().endswith((".jpg", ".png", ".jpeg"))]
image_files.sort()

if not image_files:
    print("目录下没有图片")
    exit()

cv2.namedWindow(window_name)
cv2.setMouseCallback(window_name, mouse_callback)

for img_name in image_files:
    img_path = os.path.join(image_dir, img_name)
    img = cv2.imread(img_path)

    if img is None:
        print(f"不能读取图片: {img_path}")
        continue

    current_image = img_path
    annotations[current_image] = []

    print(f"\n=== 标注图片: {img_path} ===")
    while True:
        temp_img = img.copy()

        # 画标注的点
        for (px, py) in annotations[current_image]:
            cv2.circle(temp_img, (px, py), 5, (0, 0, 255), -1)

        cv2.imshow(window_name, temp_img)
        key = cv2.waitKey(20) & 0xFF

        # 按空格进入下一张图片
        if key == 32:  # 空格
            print(f"完成 {img_name} 的标注: {annotations[current_image]}")
            break
        # 按 d 撤销最后一个点
        elif key == ord('d'):
            if annotations[current_image]:
                annotations[current_image].pop()
                print("撤销最后一个点")
        # 按 q 退出标注
        elif key == ord('q'):
            print("提前退出标注")
            cv2.destroyAllWindows()
            with open(output_json, "w", encoding="utf-8") as f:
                json.dump(annotations, f, indent=4, ensure_ascii=False)
            exit()

cv2.destroyAllWindows()

# 保存标注结果
with open(output_json, "w", encoding="utf-8") as f:
    json.dump(annotations, f, indent=4, ensure_ascii=False)

print(f"\n 标注完成，结果已保存到: {output_json}")
