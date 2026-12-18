"""
P01: LLM API 调用基础
====================
目标：掌握 OpenAI 兼容 API 的调用方式，理解 messages 结构、temperature、streaming

任务清单：
1. 实现 chat_completion(messages, model, temperature, stream) 函数
2. 实现 system / user / assistant 三种角色的消息构造
3. 实现 streaming 逐字输出
4. 写一个 REPL 对话循环（多轮对话上下文管理）

验收标准：
- [ ] 能成功调用 API 返回结果
- [ ] 能维持至少 10 轮上下文不丢失
- [ ] streaming 模式逐字输出无卡顿
- [ ] 支持自定义 system prompt

环境变量：
- OPENAI_API_KEY=your_key
- OPENAI_BASE_URL=https://api.openai.com/v1  (或兼容端点)
"""

import os
import json
from typing import Generator

# TODO: 安装 openai 包后取消注释
from openai import OpenAI

def chat_completion(
    messages: list[dict],
    model: str = "deepseek-flash",
    temperature: float = 0.7,
    reasoning_effort: str = "high",
    stream: bool = False,
) -> str | Generator[str, None, None]:
    """调用 LLM API，返回完整响应或逐字生成器"""
    # TODO: 实现 API 调用
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    )
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        reasoning_effort=reasoning_effort,
        stream=stream,
    )
    if stream:
        def generator():
            for chunk in response:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        return generator()
    return response.choices[0].message.content
    # raise NotImplementedError("请实现 API 调用")


def build_messages(system_prompt: str, history: list[dict]) -> list[dict]:
    """构造 messages 列表"""
    # TODO: 返回 [{"role": "system", "content": system_prompt}] + history
    return [{"role": "system", "content": system_prompt}] + history
    # raise NotImplementedError("请实现消息构造")


def repl_loop(system_prompt: str = "你是一个友好的助手。"):
    """REPL 多轮对话循环"""
    history = []
    print("🤖 输入 'quit' 退出，'reset' 重置对话")
    while True:
        user_input = input("你: ").strip()
        if user_input.lower() == "quit":
            break
        if user_input.lower() == "reset":
            history = []
            print("🔄 对话已重置\n")
            continue

        history.append({"role": "user", "content": user_input})
        messages = build_messages(system_prompt, history)

        print("🤖: ", end="", flush=True)
        # streaming 模式下 chat_completion 返回的是 generator，
        # 必须先把所有 chunk 拼成字符串存进 history，否则下一轮会报错
        full_text = ""
        for chunk in chat_completion(messages, stream=True):
            print(chunk, end="", flush=True)
            full_text += chunk
        history.append({"role": "assistant", "content": full_text})
        print()


if __name__ == "__main__":
    repl_loop()
