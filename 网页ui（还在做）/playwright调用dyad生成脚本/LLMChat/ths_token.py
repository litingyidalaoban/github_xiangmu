import os
import requests
from datetime import datetime, timedelta

TOKEN_FILE = "ths_token.txt"
REFRESH_URL = "https://arsenal-openai.10jqka.com.cn:8443/vtuber/auth/api/oauth/v1/login"  # 替换为实际的API
POST_DATA = {
    "app_id": "1d40b6b529c6422bbd1abed246d4c327",
    "app_secret": "IOZ3NYptqxCWGV1OG/qrZ17Fv8yA7fBHlkMvLad5iEE="
}
# PROXIES = {
#     "http": "http://10.240.24.13:3129",
#     "https": "http://10.240.24.13:3129"
# }
PROXIES = None

def get_token(
    file_path=TOKEN_FILE,
    refresh_url=REFRESH_URL,
    post_data=POST_DATA,
    headers=None,
    proxies=PROXIES,  # 新增：代理设置
):
    """
    读取token文件，如果文件超过7天未修改则刷新token
    
    参数:
        file_path (str): token文件路径
        refresh_url (str): 刷新token的API地址
        post_data (dict): POST请求的数据，可选
        headers (dict): 额外的请求头部，可选
        proxies (dict): 代理设置，例如 {"http": "http://proxy.example.com:8080", "https": "https://proxy.example.com:8080"}
    
    返回:
        str: token字符串
    """
    if not os.path.exists(file_path):
        new_token = refresh_token(refresh_url, post_data, headers, proxies)
        write_token(file_path, new_token)
        return new_token
    
    mod_time = os.path.getmtime(file_path)
    last_mod_time = datetime.fromtimestamp(mod_time)
    
    if datetime.now() - last_mod_time > timedelta(days=7):
        new_token = refresh_token(refresh_url, post_data, headers, proxies)
        write_token(file_path, new_token)
        return new_token
    else:
        with open(file_path, 'r') as f:
            token = f.read().strip()
        return token

def refresh_token(url, data=None, headers=None, proxies=None):
    """
    通过POST请求获取新token（支持代理）
    
    参数:
        url (str): API地址
        data (dict): POST数据，可选
        headers (dict): 请求头部，可选
        proxies (dict): 代理设置，例如 {"http": "http://proxy.example.com:8080", "https": "https://proxy.example.com:8080"}
    
    返回:
        str: 新token
    """
    default_headers = {"Content-Type": "application/json"}
    if headers:
        default_headers.update(headers)
    
    try:
        response = requests.post(
            url,
            json=data,
            headers=default_headers,
            proxies=proxies,  # 使用代理
        )
        response.raise_for_status()
        return response.json()['data']['token']
    except requests.RequestException as e:
        print(f"刷新token失败: {e}")
        raise

def write_token(file_path, token):
    """写入token到文件"""
    with open(file_path, 'w') as f:
        f.write(token)
    os.utime(file_path, None)  # 更新文件修改时间

# 使用示例
if __name__ == "__main__":
    
    try:
        # 方式2：使用代理
        token_with_proxy = get_token()
    except Exception as e:
        print(f"获取token失败: {e}")