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
from typing import Generator

# ============ 工具定义 ============

def search(query: str) -> str:
    """模拟搜索工具（TODO: 接入真实搜索 API）"""
    mock_results = {
        "北京天气": "北京今天晴，气温 12-18°C",
        "上海人口": "上海常住人口约 2487 万（2023年）",
        "美元汇率": "1 美元 ≈ 7.2 人民币",
    }
    for key, val in mock_results.items():
        if key in query:
            return val
    return f"搜索 '{query}'：未找到相关结果"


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


TOOLS = {
    "search": search,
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

def react_agent(question: str, max_steps: int = 5, verbose: bool = True) -> str:
    """ReAct 推理循环"""
    prompt = build_react_prompt(question)

    for step in range(max_steps):
        if verbose:
            print(f"\n{'='*50}")
            print(f"Step {step + 1}")
            print(f"{'='*50}")

        # TODO: 调用 LLM 获取推理
        # response = call_llm(prompt)
        # parsed = parse_react_output(response)

        # TODO: 打印当前推理
        # if parsed["thought"]:
        #     print(f"💭 Thought: {parsed['thought']}")

        # 如果有最终答案，返回
        # if parsed["final_answer"]:
        #     if verbose:
        #         print(f"✅ Final Answer: {parsed['final_answer']}")
        #     return parsed["final_answer"]

        # 执行工具
        # if parsed["action"] and parsed["action_input"]:
        #     action = parsed["action"]
        #     action_input = parsed["action_input"]
        #     if verbose:
        #         print(f"🔧 Action: {action}({action_input})")
        #     if action in TOOLS:
        #         observation = TOOLS[action](action_input)
        #     else:
        #         observation = f"未知工具: {action}"
        #     if verbose:
        #         print(f"👁 Observation: {observation}")
        #     # 将 observation 加入 prompt，继续推理
        #     prompt += f"\nObservation: {observation}\nThought:"
        #     continue

        # 如果没有 action 也没有 final answer，说明格式不对
        # prompt += "\n输出格式错误，请严格按照格式输出。\nThought:"
        break

    return "达到最大步数限制，未能得出答案"


if __name__ == "__main__":
    # 测试问题
    # react_agent("北京今天温度是多少华氏度？")
    # react_agent("上海人口乘以 2 是多少？")
    print("TODO: 实现后运行测试")
