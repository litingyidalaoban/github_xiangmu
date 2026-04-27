import json
from json import JSONDecodeError  # 显式导入异常类
from openai import OpenAI
import base64
import requests
import re
from jinja2 import Template
import os
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import colorsys
import time
import sys
import uuid
import curlify
from requests_toolbelt.utils import dump
from .ths_token import get_token
import shlex
import http.client
import json
from typing import Optional, Union, Generator, List, Tuple
import datetime
import hashlib
import pickle


# 缓存目录（脚本同级的 cache 文件夹）
CACHE_DIR = 'LLM_cache'
os.makedirs(CACHE_DIR, exist_ok=True)

def _make_cache_key(system_prompt, user_prompt, images, model, temperature, max_tokens):
    """
    构造唯一缓存键：只序列化那些决定回复内容的输入参数，
    并用 SHA-256 计算摘要作为文件名。
    """
    key_obj = {
        "system": system_prompt,
        "user": user_prompt,
        "images": images or [],
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    j = json.dumps(key_obj, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(j.encode("utf-8")).hexdigest()

def _chunkify(text, chunk_size=50):
    """
    将长文本切分为固定长度的假流式块。
    """
    for i in range(0, len(text), chunk_size):
        yield text[i:i+chunk_size]

def save_curl_command(url, headers, payload, method="POST", output_path="curl_cmd.sh"):
    # 构造 header 部分
    header_str = ' '.join([f"-H {shlex.quote(f'{k}: {v}')}" for k, v in headers.items()])

    # 构造 data 部分，注意保留中文，确保是 json 字符串格式
    data_str = json.dumps(payload, ensure_ascii=False)

    # 生成 curl 命令
    curl_cmd = f"curl -X {method} {header_str} -H 'Content-Type: application/json' --data {shlex.quote(data_str)} {shlex.quote(url)}"

    # 保存到文件中
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(curl_cmd + "\n")

def save_image_with_black_background(image_base64, output_folder="./tmp"):
    # 解码base64到字节
    image_data = base64.b64decode(image_base64)
    
    # 打开图像
    image = Image.open(BytesIO(image_data))
    
    # 创建输出文件夹（如果不存在）
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    # 生成唯一的文件名
    unique_filename = str(uuid.uuid4())
    
    # 如果图像是PNG且有透明背景（RGBA模式）
    if image.mode == 'RGBA':
        # 创建一个黑色背景的图像
        black_bg = Image.new('RGBA', image.size, (0, 0, 0, 255))
        
        # 将原图的透明区域合成到黑色背景上
        black_bg.paste(image, (0, 0), mask=image.split()[3])  # 3是Alpha通道
        
        # 将图像转换为RGB模式（去掉透明通道）
        black_bg = black_bg.convert('RGB')
        
        # 保存为JPG
        output_filename = os.path.join(output_folder, unique_filename + ".jpg")
        black_bg.save(output_filename, format='JPEG')
    else:
        # 如果图像不是PNG（没有透明区域），直接保存为JPG
        image = image.convert('RGB')  # 确保转换为RGB模式
        output_filename = os.path.join(output_folder, unique_filename + ".jpg")
        image.save(output_filename, format='JPEG')
    
    return output_filename

def save_image(image_base64, output_folder="./tmp"):
    # 解码base64到字节
    image_data = base64.b64decode(image_base64)
    
    # 打开图像
    image = Image.open(BytesIO(image_data))
    
    # 创建输出文件夹（如果不存在）
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    # 生成唯一的文件名
    unique_filename = str(uuid.uuid4())
    
    # 判断图像格式并保存
    image_format = image.format.lower()  # 获取图像格式（'PNG', 'JPEG', etc.）
    if image_format == 'png':
        output_filename = os.path.join(output_folder, unique_filename + ".png")
        image.save(output_filename, format='PNG')
    elif image_format == 'jpeg' or image_format == 'jpg':
        output_filename = os.path.join(output_folder, unique_filename + ".jpg")
        image.save(output_filename, format='JPEG')
    else:
        # 默认情况下，如果不是PNG或JPG，保存为PNG格式
        output_filename = os.path.join(output_folder, unique_filename + ".png")
        image.save(output_filename, format='PNG')
    
    return output_filename

def save_image_as_jpg(image_base64, output_folder="./tmp"):
    # 解码base64到字节
    image_data = base64.b64decode(image_base64)
    
    # 打开图像
    image = Image.open(BytesIO(image_data))
    
    # 创建输出文件夹（如果不存在）
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    # 生成唯一的文件名
    unique_filename = str(uuid.uuid4()) + ".jpg"
    output_filename = os.path.join(output_folder, unique_filename)
    
    # 转换并保存为JPG格式
    image.convert('RGB').save(output_filename, format='JPEG')
    
    return output_filename

def image_to_jpg_base64(image_base64):
    # 解码base64到字节
    image_data = base64.b64decode(image_base64)
    
    # 打开图像
    image = Image.open(BytesIO(image_data))
    
    # 转换为JPG格式
    with BytesIO() as output:
        image.convert('RGB').save(output, format='JPEG')
        jpg_data = output.getvalue()
    
    # 将JPG图像转换为base64编码
    jpg_base64 = base64.b64encode(jpg_data).decode('utf-8')
    
    return jpg_base64

def is_path(s):
    return os.path.isdir(s) or os.path.isfile(s)

def encode_image(image_path):
    # Get the file extension and map to MIME type
    ext = os.path.splitext(image_path)[1].lower()
    mime_types = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.webp': 'image/webp',
        '.bmp': 'image/bmp',
        '.svg': 'image/svg+xml',
    }
    
    mime_type = mime_types.get(ext, 'application/octet-stream')
    
    with open(image_path, "rb") as f:
        img_bytes = f.read()
        base64_str = base64.b64encode(img_bytes).decode('utf-8')
        
    return f"data:{mime_type};base64," + base64_str

def vl_message(images, system_prompt, user_prompt):
    content = []
    content.append({"type": "text", "text": user_prompt})
    for image in images:
        if is_path(image):
            image = encode_image(image)
        content.append({
            "type": "image_url", 
            "image_url": {
                "url": image
            }
        })
    messages = [
        {
            "role": "system", 
            "content": system_prompt
        },
        {
            "role": "user",
            "content": content,
        },
    ]
    return messages

def text_message(system_prompt, user_prompt):
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    return messages

def chat_ths_claude_full(
    system_prompt,
    user_prompt,
    images=None,
    model: str = 'claude4-sonnet-full',
    temperature: float = 0.2,
    max_tokens: int = 16384,
    stream: bool = False,
    print_stream: bool = False,
    stop_event=None  # 新增终止信号
):
    try:
        # 从配置读取基础 URL 和 token
        base_url = "https://arsenal-openai.10jqka.com.cn:8443/vtuber/ai_access/claude/model/us.anthropic.claude-sonnet-4-20250514-v1:0"
        token = get_token(file_path="ths_token.txt")
        proxies = None

        # 选择接口端点
        if stream:
            url = base_url + "/invoke-with-response-stream"
        else:
            url = base_url + "/invoke"

        image_content = []
        if images is not None:
            for image in images:
                if is_path(image):
                    image = encode_image(image)
                parts = re.split(r"[,;]+", image)
                image_content.append({
                     "type": "image",
                     "source": {
                        "type": "base64", 
                        "media_type": 'image/jpeg',
                        "data": parts[2]
                     }
                })
        # 构造请求体和头
        payload = {
            "anthropic_version": "bedrock-2023-05-31",
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {
                    "role": "user",
                    "content": image_content + [
                        {
                            "type": "text", 
                            "text": user_prompt,
                            "cache_control": {
                                "type": "ephemeral"
                            }
                        }
                    ]
                }
            ],
            "system": system_prompt
        }
        headers = {
            "Content-Type": "application/json",
            "token": token
        }

        # 非流式：一次性拿全量输出
        if not stream:
            resp = requests.post(url, headers=headers, json=payload, timeout=3600, proxies=proxies)

            if not (200 <= resp.status_code < 300):
                return ""
            if 'content' not in resp.json().keys():
                return ""
            return resp.json()['content'][0]['text']
        # 流式处理 SSE
        response = requests.post(url, headers=headers, json=payload, stream=True, timeout=120, proxies=proxies)
        response.raise_for_status()

        def _stream_gen():
            full = []
            for raw_line in response.iter_lines():
                if stop_event and stop_event.is_set():
                    try:
                        response.close()
                    except Exception:
                        pass
                    break
                if not raw_line:
                    continue
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line.startswith("data:"):
                    continue
                data_str = line[len("data:"):].strip()
                if data_str == "[DONE]":
                    break
                try:
                    event = json.loads(data_str)
                    if not event.get("success", True):
                        return
                except json.JSONDecodeError:
                    continue

                # 提取 text 增量
                if event.get("type") == "content_block_delta":
                    delta = event.get("delta", {})
                    text = delta.get("text")
                    sys.stdout.write(text)
                    sys.stdout.flush()
                    if text is not None:
                        full.append(text)
                        yield text
            # generator 结束后 full 包含所有增量

        # 返回 generator 与累积列表
        if not print_stream:
            full_content = []
            # 将 gen 输出 append 到 full_content 脚本外
            def _wrapper():
                for chunk in _stream_gen():
                    full_content.append(chunk)
                    yield chunk
            return _wrapper(), full_content

        # 流式并打印
        full_text = []
        for chunk in _stream_gen():
            # print(chunk, end="", flush=True)
            full_text.append(chunk)
        print()
        return "".join(full_text)
    except Exception:
        return ""

