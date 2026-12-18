"""
P03: Function Calling 工具调用
==============================
目标：理解并实现 Function Calling，让模型能调用外部函数

任务清单：
1. 定义一个 calculator 工具（加减乘除）
2. 定义一个 weather 查询工具（模拟）
3. 实现 function calling 的完整循环：
   - LLM 决定调用哪个工具
   - 执行工具获取结果
   - 将结果返回给 LLM 生成最终回答
4. 处理工具调用异常

验收标准：
- [ ] 模型能正确选择工具
- [ ] 参数提取正确
- [ ] 工具执行异常能被捕获并反馈给模型
- [ ] 多步工具调用能正常工作（先查天气，再决定穿什么）
"""

import json
from typing import Any, Callable
from openai import OpenAI
import os
import ast ============ 工具定义 ============

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "进行数学计算，支持加减乘除",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，例如 '1 + 2 * 3'",
                    }
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的天气",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如 '北京'",
                    }
                },
                "required": ["city"],
            },
        },
    },
]

# ============ 工具实现 ============

def calculator(expression: str) -> str:
    """安全的计算器（TODO: 限制 eval 使用范围）"""
    # TODO: 实现安全计算，禁止任意代码执行
    # 例如，使用 ast.literal_eval 或自己实现表达式解析
    # return str(ast.literal_eval(expression))
    return str(eval(expression))
    # 可以用 ast.literal_eval 或自己实现表达式解析
    # return eval(expression)  # 危险！请改为安全实现


def get_weather(city: str) -> str:
    """模拟天气查询"""
    mock_data = {
        "北京": "晴，15°C，西北风3级",
        "上海": "多云，18°C，东南风2级",
        "广州": "小雨，22°C，南风3级",
    }
    return mock_data.get(city, f"{city}：暂无天气数据")


TOOL_REGISTRY: dict[str, Callable] = {
    "calculator": calculator,
    "get_weather": get_weather,
}


# ============ Function Calling 循环 ============

def function_calling_loop(user_message: str, max_steps: int = 5) -> str:
    """
    完整的 function calling 循环：
    1. 用户消息 → LLM（带 tools）
    2. LLM 返回 tool_calls 或最终回答
    3. 如果有 tool_calls → 执行 → 结果加入 messages → 再次调用 LLM
    4. 直到 LLM 返回最终文本或达到 max_steps
    """
    messages = [
        {"role": "user", "content": user_message},
    ]

    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    )

    for step in range(max_steps):
        # TODO: 调用 LLM，传入 tools 参数
        response = client.chat.completions.create(
            model="deepseek-flash",
            messages=messages,
            tools=TOOLS,
        )

        choice = response.choices[0]
        
        # 如果模型决定不调用工具，直接返回回答
        if choice.finish_reason == "stop":
            return choice.message.content
        
        # 处理工具调用
        if choice.finish_reason == "tool_calls":
            messages.append(choice.message)  # 把 assistant 的 tool_call请求加入历史
            for tool_call in choice.message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
        
                print(f"🔧 调用工具: {func_name}({func_args})")
        
                # 执行工具（带异常处理）
                try:
                    result = TOOL_REGISTRY[func_name](**func_args)
                except Exception as e:
                    result = f"工具执行错误: {str(e)}"
        
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result),
                })
        pass  # 继续循环，把工具结果发给 LLM

    return "达到最大步数限制"


if __name__ == "__main__":
    # 测试用例
    # print(function_calling_loop("北京今天天气怎么样？适合穿什么衣服？"))
    print(function_calling_loop("计算 (123 + 456) * 2 等于多少？"))
    # print("TODO: 实现后运行测试")
