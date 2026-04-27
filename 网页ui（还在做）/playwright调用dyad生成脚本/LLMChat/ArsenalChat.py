import os
import uuid
import requests
import json
from typing import List, Dict, Any
from PIL import Image
import base64
import io
import sys
import json
import re
import asyncio
import sys
import uuid
import requests
from typing import Any, List, Dict, Type, TypeVar, overload, Iterable
# ... 其他已有的导入
# 处理相对导入和绝对导入的兼容性
import threading
try:
    from .ths_token import get_token
except ImportError:
    # 直接运行脚本时使用绝对导入
    from ths_token import get_token

def vl_message(system_prompt, user_inputs, system_role: str = "system", user_role: str = "user"):
    user_content = []
    if not isinstance(user_inputs, list):
        user_inputs = [user_inputs]
    for user_input in user_inputs:
        if user_input.startswith('[IMG]'):
            image_path = user_input[5:]
            if image_path.startswith('data:'):
                data_uri = image_path
            else:
                # 读取图片并转 base64
                with open(image_path, "rb") as img_file:
                    img_base64 = base64.b64encode(img_file.read()).decode('utf-8')
                data_uri = f"data:image/jpeg;base64,{img_base64}"
            user_content.append(
                {
                    "type": "image_url",
                    "image_url":{
                        "url": data_uri
                    }
                }
            )
        else:
            user_content.append(
                {
                    "type": "text",
                    "text": user_input
                }
            )
        
    messages = [
        {
            "role": system_role,
            "content": system_prompt
        },
        {
            "role": user_role,
            "content": user_content
        }
    ]
    
    return messages

def split_text_with_images(text: str):
    """
    将包含 <IMG>path</IMG> 的文本拆分为列表，图片部分转成 [IMG]path。
    """
    # 正则：匹配 <IMG>xxx</IMG>
    pattern = re.compile(r"<IMG>(.*?)</IMG>")
    
    result = []
    last_end = 0
    for match in pattern.finditer(text):
        # 添加前面的普通文本
        if match.start() > last_end:
            result.append(text[last_end:match.start()])
        # 添加图片标记
        result.append(f"[IMG]{match.group(1)}")
        last_end = match.end()
    
    # 添加最后的普通文本
    if last_end < len(text):
        result.append(text[last_end:])
    
    return result

import json
import uuid
import requests
import sys
from typing import List, Dict, Any, Tuple, Union

class ArsenalChat:
    """Arsenal Chat API 客户端（支持流式输出，支持 GPT/Gemini 适配，统一返回元组）"""

    def __init__(self, model: str = "gpt-5", 
                 token: str = None,
                 use_auth_header: bool = False, 
                 base_url: str = None, **kwargs):
        self.model = model
        self.token = token
        self.use_auth_header = use_auth_header
        self.base_url = base_url
        self.kwargs = kwargs

    def chat(self, 
                    messages: List[Dict[str, Any]],
                    temperature: float = 1.0, 
                    **kwargs) -> Tuple[str, Dict[str, Any]]:
                
                # 自动识别当前是否在子线程，或者是显式传入不打印
                is_main_thread = (threading.current_thread() is threading.main_thread())
                
                payload = {
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "stream": True,  # 既然网关强制要求，这里写死为 True
                    "stream_options": {"include_usage": True}
                }
                payload.update(kwargs)

                headers = {
                    "Content-Type": "application/json",
                    "token": self.token if not self.use_auth_header else None,
                    "Authorization": self.token if self.use_auth_header else None,
                    "X-Trace-Id": str(uuid.uuid4()),
                }
                headers = {k: v for k, v in headers.items() if v is not None}

                try:
                    # 调大读取超时，应对 GPT-5 大 Token 的处理时间
                    with requests.post(self.base_url, headers=headers, json=payload, stream=True, timeout=(10, 120)) as response:
                        if response.status_code != 200:
                            return "", {"error": response.text}

                        final_text = ""
                        final_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

                        for raw_line in response.iter_lines():
                            if not raw_line: continue
                            line = raw_line.decode("utf-8", errors="replace").strip()
                            if not line.startswith("data:"): continue
                            
                            data_str = line[len("data:"):].strip()
                            if data_str == "[DONE]": break

                            try:
                                data = json.loads(data_str)
                                if data.get("usage"):
                                    final_usage.update(data["usage"])

                                choices = data.get("choices", [])
                                if choices:
                                    delta = choices[0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        final_text += content
                                        # ⚠️ 关键：仅在主线程且非调试时才打印
                                        # 在 asyncio.to_thread 中务必跳过这块逻辑
                                        if is_main_thread:
                                            sys.stdout.write(content)
                                            # sys.stdout.flush() # 建议连 flush 都不要，让它自然缓冲
                            except:
                                continue
                        
                        return final_text, final_usage
                except Exception as e:
                    return "", {"error": str(e)}


    # def chat(self, 
    #             messages: List[Dict[str, Any]],
    #             temperature: float = 1.0, 
    #             **kwargs) -> Tuple[str, Dict[str, Any]]:
            
    #         payload = {
    #             "model": self.model,
    #             "messages": messages,
    #             "temperature": temperature,
    #             "stream":True,
    #             "stream_options": {"include_usage": True}
    #         }
    #         payload.update(kwargs)

    #         headers = {
    #             "Content-Type": "application/json",
    #             "token": self.token if not self.use_auth_header else None,
    #             "Authorization": self.token if self.use_auth_header else None,
    #             "X-Trace-Id": str(uuid.uuid4()),
    #         }
    #         # 移除 None 值的 header
    #         headers = {k: v for k, v in headers.items() if v is not None}
            
    #         # 增加一个控制参数，允许关闭打印
    #         disable_print = kwargs.pop('disable_print', True) # 在异步线程中建议关闭

    #         try:
    #             # timeout=(连接超时, 读取超时)
    #             with requests.post(self.base_url, headers=headers, json=payload, stream=True, timeout=(15, 90)) as response:
    #                 if response.status_code != 200:
    #                     return "", {"error": f"Status {response.status_code}: {response.text}"}

    #                 final_text = ""
    #                 final_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    #                 for raw_line in response.iter_lines():
    #                     if not raw_line: continue
    #                     line = raw_line.decode("utf-8", errors="replace").strip()
    #                     if not line.startswith("data:"): continue
                        
    #                     data_str = line[len("data:"):].strip()
    #                     if data_str == "[DONE]": break

    #                     try:
    #                         data = json.loads(data_str)
    #                         if data.get("usage"):
    #                             final_usage.update(data["usage"])

    #                         choices = data.get("choices", [])
    #                         if choices:
    #                             delta = choices[0].get("delta", {})
    #                             content = delta.get("content", "")
    #                             if content:
    #                                 final_text += content
    #                                 # 只有在非异步线程或显式开启时才打印
    #                                 if not disable_print:
    #                                     sys.stdout.write(content)
    #                                     sys.stdout.flush()
    #                     except:
    #                         continue
                    
    #                 return final_text, final_usage
    #         except Exception as e:
    #             # 调试阶段建议把错误打印出来，否则外层只看到空字符串
    #             print(f"ArsenalChat Error: {e}")
    #             return "", {"error": str(e)}



    
    def create_response(self,
                       input_text: str,
                       background: bool = True,
                       tools: List[Dict[str, Any]] = None,
                       stream: bool = True,
                       reasoning: Dict[str, Any] = None,
                       trace_id: str = None,
                       **kwargs) -> str:
        """
        调用 responses.create API（用于 o3-deep-research 等模型）
        
        Args:
            input_text: 输入文本
            background: 是否后台运行
            tools: 工具列表
            stream: 是否流式输出
            reasoning: 推理配置，如 {"effort": "medium", "summary": "detailed"}
            trace_id: 追踪ID
            **kwargs: 其他参数
            
        Returns:
            返回 output_text 字符串
        """
        proxies = None
        payload = {
            "model": self.model,
            "input": input_text,
            "background": background,
            "stream": stream,
        }
        
        if tools:
            payload["tools"] = tools
        
        if reasoning:
            payload["reasoning"] = reasoning
        
        payload.update(self.kwargs)
        payload.update(kwargs)

        headers = {
            "Content-Type": "application/json",
        }
        
        if trace_id:
            headers["X-Trace-Id"] = trace_id

        if self.use_auth_header:
            headers["Authorization"] = self.token
        else:
            headers["token"] = self.token

        try:
            with requests.post(
                self.base_url,
                headers=headers,
                json=payload,
                proxies=proxies,
                timeout=(3600, 3600),  # 使用更长的超时时间，因为 research 可能需要较长时间
                stream=stream,
            ) as response:
                if response.status_code != 200:
                    try:
                        error_data = response.json()
                        print(f"请求失败: {error_data}")
                        return str(error_data)
                    except Exception:
                        print(f"请求失败: {response.text}")
                        return {"error": response.text}

                # 处理流式响应
                if stream:
                    final_text = ""
                    line_count = 0
                    for raw_line in response.iter_lines():
                        if not raw_line:
                            continue
                        # 强制 UTF-8 解码
                        line = raw_line.decode("utf-8", errors="replace")
                        line_count += 1
                        print(f"line: {line}")
                        # SSE 格式: 跳过注释行和空行
                        if not line or line.startswith(":"):
                            continue
                        
                        # 处理 data: 开头的行
                        if line.startswith("data:"):
                            data_str = line[len("data:"):].strip()
                            if data_str == "[DONE]":
                                break

                            try:
                                data = json.loads(data_str)
                                
                                # 处理不同的响应格式
                                # 格式1: output_text 字段（responses API 的标准格式）
                                if "output_text" in data:
                                    delta = data["output_text"]
                                    if delta:
                                        sys.stdout.write(delta)
                                        sys.stdout.flush()
                                        final_text += delta
                                
                                # 格式2: choices 格式（兼容 chat completions 格式）
                                elif "choices" in data and len(data["choices"]) > 0:
                                    choice = data["choices"][0]
                                    if "delta" in choice:
                                        delta_obj = choice["delta"]
                                        # delta.content
                                        if "content" in delta_obj and delta_obj["content"]:
                                            delta = delta_obj["content"]
                                            sys.stdout.write(delta)
                                            sys.stdout.flush()
                                            final_text += delta
                                        # delta.output_text
                                        elif "output_text" in delta_obj and delta_obj["output_text"]:
                                            delta = delta_obj["output_text"]
                                            sys.stdout.write(delta)
                                            sys.stdout.flush()
                                            final_text += delta
                                    # message.content
                                    elif "message" in choice:
                                        msg = choice["message"]
                                        if "content" in msg and msg["content"]:
                                            content = msg["content"]
                                            sys.stdout.write(content)
                                            sys.stdout.flush()
                                            final_text += content
                                        elif "output_text" in msg and msg["output_text"]:
                                            content = msg["output_text"]
                                            sys.stdout.write(content)
                                            sys.stdout.flush()
                                            final_text += content
                                
                                # 格式3: 直接包含文本内容
                                elif "text" in data:
                                    text = data["text"]
                                    sys.stdout.write(text)
                                    sys.stdout.flush()
                                    final_text += text
                                
                                # 格式4: content 字段
                                elif "content" in data:
                                    content = data["content"]
                                    sys.stdout.write(content)
                                    sys.stdout.flush()
                                    final_text += content
                                
                            except json.JSONDecodeError as e:
                                # 如果不是 JSON，可能是纯文本数据
                                if data_str and data_str != "[DONE]":
                                    sys.stdout.write(data_str)
                                    sys.stdout.flush()
                                    final_text += data_str
                            except Exception as e:
                                # 其他错误，打印调试信息（可选）
                                print(f"\n[DEBUG] 解析错误: {e}, line={line}")
                                continue
                        else:
                            # 非 data: 开头的行，可能是其他 SSE 字段，忽略
                            continue
                    
                    print()  # 换行
                    return final_text
                else:
                    # 非流式响应
                    result = response.json()
                    if "output_text" in result:
                        output = result["output_text"]
                        print(output)
                        return output
                    else:
                        print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
                        return json.dumps(result, indent=2, ensure_ascii=False)

        except Exception as e:
            print("请求异常:", e)
            return {"error": str(e)}
            



# 注意: Azure OpenAI 需要使用 Azure API key（不是 JWT token）
# API key 格式类似: Dog8QFiV4Y9IGY...lxfj9As
# 如果使用 ths_token.txt 中的 JWT token，会返回 401 错误
# 请确保 token 是正确的 Azure OpenAI API key
# o3_deep_research = ArsenalChat(
#     model='gpt-5',
#     token=get_token(file_path="ths_token.txt"),  # 需要替换为 Azure API key
#     base_url="https://arsenal-openai.10jqka.com.cn:8443/vtuber/ai_access/chatgpt/v1/responses",
#     use_auth_header=False
# )

# gemini3 = ArsenalChat(
#     model='gemini-3-pro-preview',
#     token=get_token(file_path="ths_token.txt"),
#     base_url="https://arsenal-openai.10jqka.com.cn:8443/vtuber/ai_access/gemini/v1/chat/completions",
#     use_auth_header=False
# )

if __name__ == "__main__":
    response = gemini3.chat(messages=[{"role": "user", "content": "你好"}])
    print(response)
