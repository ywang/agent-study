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
    """根据输入路由到不同节点"""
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
from typing import Annotated, TypedDict

# ============ LangGraph 状态定义 ============

class AgentState(TypedDict):
    messages: Annotated[list, operator.add]  # 消息列表（自动追加）
    question: str
    category: str  # math / search / general
    result: str


# ============ 节点实现 ============

def router_node(state: AgentState) -> dict:
    """分类问题类型"""
    question = state["question"]
    # TODO: 可以用 LLM 来分类，这里先用关键词匹配
    if any(kw in question for kw in ["多少", "计算", "加", "减", "乘", "除", "等于"]):
        category = "math"
    elif any(kw in question for kw in ["天气", "搜索", "新闻", "是谁", "人口"]):
        category = "search"
    else:
        category = "general"
    print(f"🔀 路由: {question} → {category}")
    return {"category": category}


def math_node(state: AgentState) -> dict:
    """处理数学计算"""
    # TODO: 调用 LLM + 计算器工具
    print(f"🧮 数学节点处理: {state['question']}")
    return {"result": "数学计算结果（TODO）"}


def search_node(state: AgentState) -> dict:
    """处理搜索"""
    # TODO: 调用搜索工具
    print(f"🔍 搜索节点处理: {state['question']}")
    return {"result": "搜索结果（TODO）"}


def general_node(state: AgentState) -> dict:
    """通用问答"""
    # TODO: 调用 LLM 直接回答
    print(f"💬 通用节点处理: {state['question']}")
    return {"result": "通用回答（TODO）"}


# ============ 构建工作流 ============

def build_workflow():
    """构建 LangGraph 工作流"""
    # TODO: 取消注释并实现
    # workflow = StateGraph(AgentState)
    #
    # workflow.add_node("router", router_node)
    # workflow.add_node("math", math_node)
    # workflow.add_node("search", search_node)
    # workflow.add_node("general", general_node)
    #
    # workflow.set_entry_point("router")
    #
    # # 条件边：根据 category 路由
    # def route_by_category(state: AgentState) -> str:
    #     return state["category"]
    #
    # workflow.add_conditional_edges(
    #     "router",
    #     route_by_category,
    #     {
    #         "math": "math",
    #         "search": "search",
    #         "general": "general",
    #     }
    # )
    #
    # # 各节点结束
    # workflow.add_edge("math", END)
    # workflow.add_edge("search", END)
    # workflow.add_edge("general", END)
    #
    # return workflow.compile()
    raise NotImplementedError("请实现工作流构建")


if __name__ == "__main__":
    # app = build_workflow()
    # result = app.invoke({"question": "北京天气怎么样？"})
    # print(result)
    print("TODO: 实现后运行")
