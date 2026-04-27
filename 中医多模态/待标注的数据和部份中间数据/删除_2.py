import os

def delete_files_ending_with_2(folder_path):
    deleted_files = []
    for filename in os.listdir(folder_path):
        if filename.endswith("_2") or "_2." in filename:  # 匹配 `_2` 结尾或 `_2.` 后缀
            filepath = os.path.join(folder_path, filename)
            os.remove(filepath)
            deleted_files.append(filename)
    
    print(f"删除完成！共删除 {len(deleted_files)} 个文件。")
    print("被删除的文件：", deleted_files)

# 使用示例
delete_files_ending_with_2(r"C:\Users\李挺一\Desktop\中医\origin\4001_5000")