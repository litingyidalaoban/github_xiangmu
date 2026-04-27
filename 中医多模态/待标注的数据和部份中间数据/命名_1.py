import os

def remove_suffix(folder_path):
    renamed_files = []
    for filename in os.listdir(folder_path):
        if filename.endswith("_1"):  # 处理无扩展名的文件
            new_name = filename[:-2]
            os.rename(
                os.path.join(folder_path, filename),
                os.path.join(folder_path, new_name)
            )
            renamed_files.append((filename, new_name))
        elif "_1." in filename:  # 处理有扩展名的文件
            base, ext = os.path.splitext(filename)
            if base.endswith("_1"):
                new_name = base[:-2] + ext
                os.rename(
                    os.path.join(folder_path, filename),
                    os.path.join(folder_path, new_name)
                )
                renamed_files.append((filename, new_name))
    
    print(f"重命名完成！共处理 {len(renamed_files)} 个文件。")
    for old, new in renamed_files:
        print(f"{old} -> {new}")

# 使用示例
remove_suffix(r"C:\Users\李挺一\Desktop\中医\origin\0001_1000")