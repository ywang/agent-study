"""
P04: 手写 ReAct Agent
=====================
目标：不依赖 LangChain，纯手写 ReAct（Reasoning + Acting）循环

ReAct 核心思想：
Thought → Action → Observation → Thought → ... → Final Answer

任务清单：
1. 实现 Thought/Action/Observation 的 prompt 模板
2. 实现 ReAct 推理循环
3. 内置 3 个工具：搜索、计算、文件读写
4. 实现最大步数限制和超时处理

验收标准：
- [ ] 能解决需要多步推理的问题（如 "北京今天温度是多少华氏度？"）
- [ ] 推理过程清晰可见（打印每一步 Thought/Action/Observation）
- [ ] 超过最大步数能优雅退出
- [ ] 错误的 Action 能被识别并纠正

参考 Prompt 模板：
你可以使用以下工具：
{tool_descriptions}

使用以下格式：
Question: 输入的问题
Thought: 你应该始终思考下一步该做什么
Action: 要执行的动作，必须是 [{tool_names}] 中的一个
Action Input: 动作的输入
Observation: 动作的结果
... (重复 Thought/Action/Action Input/Observation N 次)
Thought: 我现在知道最终答案了
Final Answer: 对原始问题的最终答案
"""

import re
import json
import sys
import html as html_lib
import urllib.request
import urllib.parse
from pathlib import Path
import os

# 把工作台根目录加入 sys.path，才能引用 common 共享模块
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# 【重构】SSL 上下文和天气工具抽到 common 共享模块，p04/p05 共用一份
from common import SSL_CTX             # certifi SSL 上下文（搜索工具用）
from common.weather import get_weather  # 天气工具
from common.llm import get_client, DEFAULT_MODEL  # LLM 客户端（配置统一来自 .env）



# ============ 工具定义 ============

def search(query: str) -> str:
    """联网搜索：优先 DuckDuckGo，失败时自动降级到 Bing（国内可直接访问）"""
    # 方案1：DuckDuckGo Instant Answer API（免费无需 Key，但国内被屏蔽）
    result = _search_duckduckgo(query)
    if result:
        return result

    # 方案2：Bing 中国版网页搜索（国内可用，解析 HTML）
    result = _search_bing(query)
    if result:
        return result

    return f"搜索 '{query}'：所有搜索源均不可用，建议换个关键词。"


def _search_duckduckgo(query: str) -> str:
    """DuckDuckGo 搜索（国内网络不可用时返回空字符串，触发降级）"""
    try:
        params = urllib.parse.urlencode({
            "q": query,
            "format": "json",
            "no_html": "1",
            "skip_disambig": "1",
        })
        url = f"https://api.duckduckgo.com/?{params}"
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
        })
        with urllib.request.urlopen(req, timeout=5, context=SSL_CTX) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        results = []
        if data.get("AbstractText"):
            results.append(data["AbstractText"])
        for topic in data.get("RelatedTopics", [])[:3]:
            if isinstance(topic, dict):
                text = topic.get("Text", "")
                if text:
                    results.append(text)
        return "\n".join(results) if results else None
    except Exception:
        # 连接失败/超时都返回 None，交给上层降级到 Bing
        return None


def _search_bing(query: str) -> str:
    """Bing 中国版搜索（解析搜索结果页 HTML，国内可直接访问）"""
    try:
        params = urllib.parse.urlencode({"q": query, "count": 5})
        url = f"https://cn.bing.com/search?{params}"
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Accept-Language": "zh-CN,zh;q=0.9",
        })
        with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        # Bing 结果结构：<li class="b_algo"> 里包含 <h2><a>标题</a></h2> 和 <p>摘要</p>
        # 用正则粗提取，学习项目够用；生产环境建议用 BeautifulSoup
        # 去标签 + 还原 HTML 实体（&ensp; &#0183; 这类），并压缩空白
        def clean(s: str) -> str:
            return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", "", s))).strip()

        results = []
        blocks = re.findall(r'<li class="b_algo".*?</li>', html, re.DOTALL)
        for block in blocks[:3]:
            title_m = re.search(r"<h2[^>]*>.*?<a[^>]*>(.*?)</a>", block, re.DOTALL)
            snippet_m = re.search(r"<p[^>]*>(.*?)</p>", block, re.DOTALL)
            title = clean(title_m.group(1)) if title_m else ""
            snippet = clean(snippet_m.group(1)) if snippet_m else ""
            if title:
                results.append(f"【{title}】{snippet}")

        return "\n".join(results) if results else None
    except Exception:
        return None


def calculator(expression: str) -> str:
    """计算器"""
    try:
        # 安全实现（TODO: 用 ast 限制可用节点）
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as e:
        return f"计算错误: {e}"


def read_file(path: str) -> str:
    """读取本地文件"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()[:500]  # 限制返回长度
    except Exception as e:
        return f"读取文件失败: {e}"


def convert_celsius_to_fahrenheit(celsius: float) -> str:
    """将摄氏度转换为华氏度"""
    fahrenheit = (celsius * 9 / 5) + 32
    return f"{fahrenheit:.2f}°F"  # 【修复】原来写成 cahrenheit，会 NameError


TOOLS = {
    "get_weather": get_weather,
    "search": search,
    # 增加一个摄氏度转华氏度的工具
    "convert_celsius_to_fahrenheit": convert_celsius_to_fahrenheit,
    "calculator": calculator,
    "read_file": read_file,
}


# ============ ReAct Prompt ============

REACT_SYSTEM = """你是一个思考型助手。你必须按照以下格式回答：

Question: 输入的问题
Thought: 你应该始终思考下一步该做什么
Action: 要执行的动作，必须是 [{tool_names}] 中的一个
Action Input: 动作的输入
Observation: 动作的结果（系统会自动填充）
... (重复 Thought/Action/Action Input/Observation N 次)
Thought: 我现在知道最终答案了
Final Answer: 对原始问题的最终答案

可用工具：
{tool_descriptions}
"""


def build_react_prompt(question: str) -> str:
    """构建 ReAct prompt"""
    tool_descriptions = "\n".join([
        f"- {name}: {func.__doc__.strip() if func.__doc__ else '无描述'}"
        for name, func in TOOLS.items()
    ])
    prompt = REACT_SYSTEM.format(
        tool_names=", ".join(TOOLS.keys()),
        tool_descriptions=tool_descriptions,
    )
    prompt += f"\n\nQuestion: {question}\nThought:"
    return prompt


# ============ ReAct 解析器 ============

def parse_react_output(text: str) -> dict:
    """解析 LLM 的 ReAct 输出"""
    result = {
        "thought": None,
        "action": None,
        "action_input": None,
        "final_answer": None,
    }

    # 提取 Thought
    thought_match = re.search(r"Thought:\s*(.*?)(?=\n(?:Action|Final Answer):)", text, re.DOTALL)
    if thought_match:
        result["thought"] = thought_match.group(1).strip()

    # 提取 Action
    action_match = re.search(r"Action:\s*(.*?)(?=\nAction Input:)", text, re.DOTALL)
    if action_match:
        result["action"] = action_match.group(1).strip()

    # 提取 Action Input
    input_match = re.search(r"Action Input:\s*(.*?)(?=\n(?:Observation|Thought):)", text, re.DOTALL)
    if input_match:
        result["action_input"] = input_match.group(1).strip()

    # 提取 Final Answer
    final_match = re.search(r"Final Answer:\s*(.*?)$", text, re.DOTALL)
    if final_match:
        result["final_answer"] = final_match.group(1).strip()

    return result


# ============ ReAct 循环 ============

def react_agent(question: str, max_steps: int = 10, verbose: bool = True) -> str:
    """ReAct 推理循环"""
    # 【修复1】之前 build_react_prompt 只构建一次，后续每轮把 Observation 追加到同一个 prompt 里。
    # 但 LLM API 每次调用是无状态的，必须把完整的历史对话（含之前的 Observation）一起传。
    # 改成用 messages 列表维护完整上下文。
    messages = [
        {"role": "system", "content": REACT_SYSTEM.format(
            tool_names=", ".join(TOOLS.keys()),
            tool_descriptions="\n".join([
                f"- {name}: {func.__doc__.strip() if func.__doc__ else '无描述'}"
                for name, func in TOOLS.items()
            ]),
        )},
        {"role": "user", "content": f"Question: {question}\nThought:"},
    ]

    # 【重构】client 只建一次，挪到循环外（原来每轮循环都新建，浪费）
    client = get_client()

    for step in range(max_steps):
        if verbose:
            print(f"\n{'='*50}")
            print(f"Step {step + 1}")
            print(f"{'='*50}")

        # 调用 LLM（用 messages 而不是拼接字符串 prompt）
        response = client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=messages,
        )
        response_text = response.choices[0].message.content
        parsed = parse_react_output(response_text)

        # 把 LLM 的这一轮输出加入消息历史
        messages.append({"role": "assistant", "content": response_text})

        if parsed["thought"]:
            print(f"💭 Thought: {parsed['thought']}")

        # 如果有最终答案，返回
        if parsed["final_answer"]:
            if verbose:
                print(f"✅ Final Answer: {parsed['final_answer']}")
            return parsed["final_answer"]

        # 执行工具
        if parsed["action"] and parsed["action_input"]:
            action = parsed["action"]
            action_input = parsed["action_input"]
            if verbose:
                print(f"🔧 Action: {action}({action_input})")

            if action in TOOLS:
                observation = TOOLS[action](action_input)
            else:
                observation = f"未知工具: {action}。可用工具: {list(TOOLS.keys())}"

            if verbose:
                print(f"👁 Observation: {observation}")

            # 【修复2】把 Observation 作为 user 消息塞回 messages，而不是拼字符串
            messages.append({
                "role": "user",
                "content": f"Observation: {observation}\nThought:"
            })
            continue

        # 如果没有 action 也没有 final answer，说明格式不对
        # 【修复3】之前这里直接 break 了，应该给一次纠正机会而不是直接退出
        messages.append({
            "role": "user",
            "content": "输出格式错误，请严格按照 Thought/Action/Action Input/Observation 格式输出。\nThought:"
        })

    return "达到最大步数限制，未能得出答案"


if __name__ == "__main__":
    # 测试问题
    react_agent("北京天气怎么样，气温多少华氏度？")
    # react_agent("上海人口乘以 2 是多少？")
    # print("TODO: 实现后运行测试")
