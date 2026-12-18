"""
P08: 多 Agent 协作系统
=====================
目标：实现多个专业化 Agent 协作完成复杂任务

场景：一个"市场调研报告 Agent"
- Planner Agent: 拆解任务，制定调研计划
- Searcher Agent: 执行搜索，收集信息
- Analyst Agent: 分析数据，提炼洞察
- Writer Agent: 撰写报告

任务清单：
1. 定义 Agent 间的消息协议
2. 实现 Planner → Searcher → Analyst → Writer 的流水线
3. 实现 Agent 间的上下文传递（共享黑板）
4. 实现人工审核节点（关键决策点）

验收标准：
- [ ] 给定一个调研主题，能自动拆解为子任务
- [ ] 每个 Agent 职责单一，不越界
- [ ] 最终输出是结构化的调研报告
- [ ] 关键步骤（如报告大纲）有人工审核入口
"""

import json
from typing import Any, TypedDict


# ============ 共享状态（黑板） ============

class ResearchState(TypedDict):
    topic: str                  # 调研主题
    plan: list[str]             # 调研计划（子任务列表）
    search_results: list[dict]  # 搜索结果
    analysis: dict              # 分析结论
    report_outline: list[str]    # 报告大纲
    final_report: str           # 最终报告
    human_approved: bool        # 人工审核标记


# ============ Agent 定义 ============

class BaseAgent:
    """Agent 基类"""
    name: str = "base"
    role: str = ""

    def run(self, state: ResearchState) -> ResearchState:
        raise NotImplementedError


class PlannerAgent(BaseAgent):
    """规划 Agent：拆解调研任务"""
    name = "Planner"
    role = "将复杂调研主题拆解为可执行的子任务"

    def run(self, state: ResearchState) -> ResearchState:
        topic = state["topic"]
        # TODO: 用 LLM 生成调研计划
        # prompt = f"请将以下调研主题拆解为 3-5 个具体的调研子任务：{topic}"
        # plan = call_llm(prompt)
        state["plan"] = [
            f"搜索 {topic} 的市场规模数据",
            f"分析 {topic} 的主要竞争对手",
            f"调研 {topic} 的用户需求和痛点",
            f"总结 {topic} 的发展趋势",
        ]
        print(f"📋 Planner: 计划已生成 → {state['plan']}")
        return state


class SearcherAgent(BaseAgent):
    """搜索 Agent：收集信息"""
    name = "Searcher"
    role = "根据计划执行搜索，收集相关信息"

    def run(self, state: ResearchState) -> ResearchState:
        results = []
        for task in state["plan"]:
            # TODO: 调用搜索工具
            print(f"🔍 Searcher: 正在搜索 → {task}")
            results.append({
                "task": task,
                "data": "TODO: 搜索结果",
                "sources": [],
            })
        state["search_results"] = results
        return state


class AnalystAgent(BaseAgent):
    """分析 Agent：提炼洞察"""
    name = "Analyst"
    role = "分析搜索结果，提炼关键洞察"

    def run(self, state: ResearchState) -> ResearchState:
        # TODO: 用 LLM 分析数据
        print(f"📊 Analyst: 正在分析 {len(state['search_results'])} 条数据")
        state["analysis"] = {
            "market_size": "TODO",
            "competitors": [],
            "user_pain_points": [],
            "trends": [],
        }
        return state


class WriterAgent(BaseAgent):
    """写作 Agent：生成报告"""
    name = "Writer"
    role = "根据分析结果撰写结构化报告"

    def run(self, state: ResearchState) -> ResearchState:
        # TODO: 用 LLM 生成报告
        print(f"✍️ Writer: 正在撰写报告...")
        state["final_report"] = f"""
# 市场调研报告：{state['topic']}

## 调研计划
{chr(10).join(f'- {p}' for p in state['plan'])}

## 市场分析
TODO: 基于分析结果生成完整报告
"""
        return state


# ============ 人工审核节点 ============

def human_review(state: ResearchState) -> ResearchState:
    """人工审核：确认报告大纲后再继续"""
    print(f"\n👤 请审核以下报告大纲：")
    for i, item in enumerate(state.get("report_outline", []), 1):
        print(f"  {i}. {item}")

    # TODO: 在实际应用中，可以接入 Web UI 让用户确认
    approved = input("确认通过？(y/n): ").strip().lower() == "y"
    state["human_approved"] = approved
    return state


# ============ 流水线编排 ============

def run_research_pipeline(topic: str, skip_human: bool = False) -> str:
    """
    执行完整的调研流水线：
    Planner → Searcher → Analyst → Human Review → Writer
    """
    state: ResearchState = {
        "topic": topic,
        "plan": [],
        "search_results": [],
        "analysis": {},
        "report_outline": [],
        "final_report": "",
        "human_approved": False,
    }

    # 1. 规划
    state = PlannerAgent().run(state)

    # 2. 搜索
    state = SearcherAgent().run(state)

    # 3. 分析
    state = AnalystAgent().run(state)

    # 4. 人工审核（可选）
    if not skip_human:
        state = human_review(state)
        if not state["human_approved"]:
            print("❌ 人工审核未通过，流程终止")
            return ""

    # 5. 写作
    state = WriterAgent().run(state)

    return state["final_report"]


if __name__ == "__main__":
    report = run_research_pipeline("AI Agent 创业方向分析", skip_human=True)
    print(report)
