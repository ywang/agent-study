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
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
import os
import ssl
import gzip
import json
import urllib.parse
import urllib.request
from openai import OpenAI
# 【修复】LangChain 1.x 移除了 AgentExecutor / create_tool_calling_agent（0.x 旧 API），
# 新 API 是基于 LangGraph 的 create_agent
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI


def _read_json(resp) -> dict:
    """读取响应并解析 JSON，自动处理 gzip（和风天气专用域名始终返回 gzip 压缩体）"""
    raw = resp.read()
    if resp.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


# 【修复】macOS 上 Python 默认拿不到系统 SSL 证书，会报
# CERTIFICATE_VERIFY_FAILED。用 certifi 的证书包解决（openai 包已自带该依赖）
try:
    import certifi
    SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL_CTX = None  # 没装 certifi 时用默认行为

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


def get_weather(city: str) -> str:
    """查询城市实时天气（和风天气 QWeather，需配置 QWEATHER_API_KEY 和 QWEATHER_API_HOST）"""
    api_key = os.getenv("QWEATHER_API_KEY")
    # 新注册账号必须使用专属 API Host（控制台"设置 → API Host"查看，形如 xxx.re.qweatherapi.com）
    host = os.getenv("QWEATHER_API_HOST")
    if not api_key or not host:
        return "未配置 QWEATHER_API_KEY / QWEATHER_API_HOST 环境变量，无法查询实时天气"

    try:
        # 新账号用 X-QW-Api-Key 请求头认证（query 参数 key 已废弃）
        headers = {"User-Agent": "agent-learning/1.0", "X-QW-Api-Key": api_key}

        # 第一步：城市名 → LocationID（专属域名下 GeoAPI 路径带 /geo 前缀）
        params = urllib.parse.urlencode({"location": city, "lang": "zh", "number": 1})
        geo_url = f"https://{host}/geo/v2/city/lookup?{params}"
        req = urllib.request.Request(geo_url, headers=headers)
        with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
            geo = _read_json(resp)

        if geo.get("code") != "200" or not geo.get("location"):
            return f"找不到城市 '{city}'（GeoAPI code: {geo.get('code')}）"
        loc = geo["location"][0]

        # 第二步：用 LocationID 查实时天气
        params = urllib.parse.urlencode({"location": loc["id"], "lang": "zh"})
        weather_url = f"https://{host}/v7/weather/now?{params}"
        req = urllib.request.Request(weather_url, headers=headers)
        with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
            data = _read_json(resp)

        if data.get("code") != "200":
            return f"天气查询失败（code: {data.get('code')}）"

        now = data["now"]
        return (
            f"{loc['name']}当前天气：{now['text']}，气温 {now['temp']}°C，"
            f"体感 {now['feelsLike']}°C，湿度 {now['humidity']}%，"
            f"{now['windDir']} {now['windScale']} 级"
        )

    except Exception as e:
        return f"天气查询失败: {e}"


def weather(state: AgentState) -> dict:
    """处理天气"""
    # TODO: 调用天气工具
    print(f"🔍 天气节点处理: {state['question']}")
    return {"result": get_weather(state["question"])}


def call_llm(prompt: str) -> str:
    """调用 LLM 并返回原始输出"""
    # TODO: 实现 LLM 调用
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    )
    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def general_node(state: AgentState) -> dict:
    """通用问答"""
    # TODO: 调用 LLM 直接回答
    # 这里简单返回一个固定回答，实际应用中应调用 LLM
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
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "deepseek-flash"),
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    )
    return create_agent(
        llm,
        tools=[calculator_tool, weather_tool],
        system_prompt="你是一个能使用工具的助手。需要实时信息时调用工具，回答保持简洁。",
    )


# ============ 构建工作流 ============

def build_workflow():
    """构建 LangGraph 工作流"""
    # TODO: 取消注释并实现
    workflow = StateGraph(AgentState)
    
    workflow.add_node("router", router_node)
    workflow.add_node("math", math_node)
    workflow.add_node("weather", weather)
    workflow.add_node("general", general_node)
    
    workflow.set_entry_point("router")
    
    # 条件边：根据 category 路由
    def route_by_category(state: AgentState) -> str:
        return state["category"]
    
    workflow.add_conditional_edges(
        "router",
        route_by_category,
        {
            "math": "math",
            "weather": "weather",
            "general": "general",
        }
    )
    
    # 各节点结束
    workflow.add_edge("math", END)
    workflow.add_edge("weather", END)
    workflow.add_edge("general", END)
    
    return workflow.compile()
    # raise NotImplementedError("请实现工作流构建")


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
