"""
P05: LangChain + LangGraph 快速入门
===================================
目标：从手写 Agent 过渡到框架开发，理解 LangGraph 的状态机模型

任务清单：
1. 用 LangChain 实现一个简单的 Agent（对比 P04 的手写版本）
2. 用 LangGraph 实现一个带状态的多步工作流
3. 理解 State、Node、Edge 的概念
4. 实现一个条件分支：根据问题类型走不同处理路径

验收标准：
- [ ] 用 LangChain 创建的 Agent 能完成 P04 相同的任务
- [ ] LangGraph 工作流有可视化（打印节点执行顺序）
- [ ] 条件分支能正确路由（如：数学问题→计算器，搜索问题→搜索工具）
- [ ] 能在工作流中加入人工审核节点（human-in-the-loop）

参考代码结构：
from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END

# 1. LangChain 版本
llm = ChatOpenAI(model="gpt-4o-mini")
tools = [calculator, search]
prompt = ChatPromptTemplate.from_messages([...])
agent = create_tool_calling_agent(llm, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools)

# 2. LangGraph 版本
from typing import TypedDict, Annotated
import operator

class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    next_step: str

def router_node(state):
    # 根据输入路由到不同节点
    ...

def search_node(state):
    ...

def calculator_node(state):
    ...

workflow = StateGraph(AgentState)
workflow.add_node("router", router_node)
workflow.add_node("search", search_node)
workflow.add_node("calculator", calculator_node)
workflow.set_entry_point("router")
# 条件边
workflow.add_conditional_edges("router", lambda state: state["next_step"])
app = workflow.compile()
"""

# TODO: 安装依赖
# pip install langchain langchain-openai langgraph

import operator
import sys
import os
from typing import Annotated, TypedDict
from pathlib import Path
from langgraph.graph import StateGraph, END
# 【重构】LLM 调用统一走 common.llm，p05 里不再直接构造 OpenAI 客户端
# 【修复】LangChain 1.x 移除了 AgentExecutor / create_tool_calling_agent（0.x 旧 API），
# 新 API 是基于 LangGraph 的 create_agent
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

# 把工作台根目录加入 sys.path，才能引用 common 共享模块
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# 【重构】天气工具和 LLM 客户端抽到 common 共享模块，p04/p05 共用一份
from common.weather import get_weather
from common.llm import call_llm, llm_config

# ============ LangGraph 状态定义 ============

class AgentState(TypedDict):
    messages: Annotated[list, operator.add]  # 消息列表（自动追加）
    question: str
    category: str  # math / weather / general
    result: str


# ============ 节点实现 ============

CLASSIFY_PROMPT = """将用户问题分类为以下三类之一，只输出类别名本身：
- math: 数学计算类（求值、算式、单位换算等）
- weather: 天气查询类（天气、气温、下雨、下雪、风力）
- general: 其他所有问题

只输出 math、weather、general 三个词之一，不要输出任何其他内容。

问题：{question}
类别："""


def router_node(state: AgentState) -> dict:
    """分类问题类型

    【Bug2/Bug3 修复】两层路由策略（生产级 Agent 标准做法）：
    1. 快路径：高置信关键词直接命中，省一次 LLM 调用（省延迟省费用）
    2. 慢路径：其余情况用 LLM 意图分类，兜住关键词覆盖不了的表达
       （如 "1+2= ?" 没有中文关键词、'上海人口' 曾被误路由到天气节点）
    """
    question = state["question"]

    # 快路径：只有天气类词够高置信（之前把"搜索/人口/是谁"也放这，全被误路由）
    if any(kw in question for kw in ["天气", "气温", "下雨", "下雪"]):
        category = "weather"
    else:
        # 慢路径：LLM 分类，解析失败时兜底到 general
        resp = call_llm(CLASSIFY_PROMPT.format(question=question)).strip().lower()
        category = resp if resp in ("math", "weather", "general") else "general"

    print(f"🔀 路由: {question} → {category}")
    return {"category": category}



def calculator(expression: str) -> str:
    """计算器"""
    try:
        # 安全实现（TODO: 用 ast 限制可用节点）
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as e:
        return f"计算错误: {e}"


EXTRACT_EXPR_PROMPT = """从下面的问题中提取纯数学表达式，只输出表达式本身，不要输出其他任何内容。
示例：
问题："1加2等于多少" → 1+2
问题："15乘9除以5加32" → 15*9/5+32
问题："北京气温12摄氏度转华氏度" → 12*9/5+32

问题：{question}
表达式："""


def math_node(state: AgentState) -> dict:
    """处理数学计算

    【Bug1 修复】之前直接 calculator(state['question'])，中文问题塞给 eval 必炸
    （"1加2等于多少" → SyntaxError）。正确链路分两步：
    1. LLM 把自然语言问题翻译成纯数学表达式
    2. calculator 只负责计算表达式
    """
    question = state["question"]
    print(f"🧮 数学节点处理: {question}")

    # 第一步：LLM 提取算式
    expression = call_llm(EXTRACT_EXPR_PROMPT.format(question=question)).strip()
    print(f"   提取算式: {expression}")

    # 第二步：计算器执行
    calc_result = calculator(expression)
    print(f"   计算结果: {calc_result}")

    return {"result": f"{expression} = {calc_result}"}


def weather(state: AgentState) -> dict:
    """处理天气"""
    # TODO: 调用天气工具
    print(f"🔍 天气节点处理: {state['question']}")
    return {"result": get_weather(state["question"])}


def general_node(state: AgentState) -> dict:
    """通用问答"""
    prompt = f"请回答问题：{state['question']}"
    response = call_llm(prompt)
    print(f"💬 通用节点处理: {state['question']}")
    return {"result": response}


# ============ 方式一：LangChain Agent（对比 P04 手写循环）============

@tool
def calculator_tool(expression: str) -> str:
    """计算数学表达式，输入示例: '15*9/5+32'"""
    try:
        return str(eval(expression, {"__builtins__": {}}, {}))
    except Exception as e:
        return f"计算错误: {e}"


@tool
def weather_tool(city: str) -> str:
    """查询城市当前天气，输入城市名，示例: '北京'"""
    return get_weather(city)


def build_langchain_agent():
    """LangChain 1.x create_agent：模型自主决定调哪个工具、调几次"""
    # 【重构】配置统一来自 common.llm.llm_config()，与 p04 共享同一份 .env 配置
    llm = ChatOpenAI(**llm_config())
    return create_agent(
        llm,
        tools=[calculator_tool, weather_tool],
        system_prompt="你是一个能使用工具的助手。需要实时信息时调用工具，回答保持简洁。",
    )


# ============ 构建工作流 ============

def build_workflow():
    """构建 LangGraph 工作流

    最终生成的图长这样：

                      ┌─→ math ────→ END
                      │
    START → router ───┼─→ weather ──→ END   （三个叶子节点互不相连）
                      │
                      └─→ general ─→ END
    """
    # ---- 第 1 步：创建图 ----
    # StateGraph(AgentState) 告诉 LangGraph：这张图上流转的数据结构是 AgentState
    # （那个 TypedDict）。之后每个节点函数收到的都是这个 State，返回的 dict 会被
    # 合并回同一个 State。可以把 workflow 理解成"一张空白的流程图，等待定义"
    workflow = StateGraph(AgentState)

    # ---- 第 2 步：注册节点 ----
    # add_node(节点名, 函数)：把函数挂到图上。节点名是图内的唯一 ID，
    # 后面连线时用的就是这些名字。
    # 注意：注册 ≠ 执行。节点函数只有在 app.invoke() 被路由到时才会真正运行
    workflow.add_node("router", router_node)    # 意图分类：写入 state["category"]
    workflow.add_node("math", math_node)        # 数学计算：写入 state["result"]
    workflow.add_node("weather", weather)       # 天气查询：写入 state["result"]
    workflow.add_node("general", general_node)  # 通用问答：写入 state["result"]

    # ---- 第 3 步：指定入口 ----
    # set_entry_point 相当于图的 START 标记：所有 invoke 都从 router 开始。
    # 没有 START 标记的图无法运行（引擎不知道从哪走起）
    workflow.set_entry_point("router")

    # ---- 第 4 步：条件边（这是整张图的"岔路口"）----
    # add_conditional_edges 三要素：
    #   1. 源节点："router" —— 从哪个节点出发
    #   2. 路由函数 route_by_category —— 每次走完 router 后被调用，
    #      返回值决定走哪条边。这里直接读 state["category"]（router 写入的）
    #   3. 映射表 {"math": "math", ...} —— 把路由函数的返回值翻译成目标节点名。
    #      key 是路由函数可能返回的值，value 是要去的节点名。
    #      返回值不在映射表里会直接报错（这是好事：错误路由立刻暴露，不会静默跑偏）
    def route_by_category(state: AgentState) -> str:
        """路由函数：只负责'读 State、返回目标'，不执行任何业务逻辑"""
        return state["category"]

    workflow.add_conditional_edges(
        "router",          # 源节点
        route_by_category, # 路由函数：返回 "math" / "weather" / "general"
        {                  # 映射表：返回值 → 目标节点名
            "math": "math",
            "weather": "weather",
            "general": "general",
        }
    )

    # ---- 第 5 步：普通边 + 终点 ----
    # add_edge(A, B) 是无条件边：走完 A 必然去 B。三个叶子节点处理完都到 END。
    # END 是 LangGraph 内置哨兵：到达即停止，返回最终 State。
    # 如果不连 END，图跑完最后一个节点会报错（引擎不知道该不该停）
    workflow.add_edge("math", END)
    workflow.add_edge("weather", END)
    workflow.add_edge("general", END)

    # ---- 第 6 步：编译 ----
    # compile() 做三件事：
    #   1. 校验图的完整性（每个节点可达、入口存在、没有断头边）
    #   2. 把"声明式的图定义"编译成可执行的运行时引擎
    #   3. 返回的 app 就像普通函数一样可以 .invoke(state) 调用
    # 注意：compile() 时不会执行任何节点，只是"检查图纸 + 装配引擎"
    return workflow.compile()


if __name__ == "__main__":
    # ---- LangGraph 状态机：关键词路由，流程显式声明 ----
    app = build_workflow()
    result = app.invoke({"question": "北京天气怎么样？"})
    print("LangGraph 结果:", result["result"])
    print("\n" + "=" * 60)

    result = app.invoke({"question": "1加2等于多少"})   # → math
    print("LangGraph 结果:", result["result"])
    print("\n" + "=" * 60)
    
    result = app.invoke({"question": "1+2= ?"})   # → general
    print("LangGraph 结果:", result["result"])
    print("\n" + "=" * 60)
    
    result = app.invoke({"question": "用一句话解释什么是机器学习"})  # → general
    print("LangGraph 结果:", result["result"])
    print("\n" + "=" * 60)

    # ---- LangChain create_agent：模型自主决定调哪个工具、调几次 ----
    agent = build_langchain_agent()
    agent_result = agent.invoke({
        "messages": [{"role": "user", "content": "北京天气怎么样？气温转成华氏度是多少？"}]
    })
    print("LangChain 结果:", agent_result["messages"][-1].content)
