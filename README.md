# 🚀 Agent 开发学习工作台（15天以练代学）

> 基于实战文章《现在入局 Agent 开发，就是 2016 年的淘宝》核心理念
> 目标：15天后独立完成可商用 Agent 开发，具备接单能力

---

## 📋 学习理念（来自原文）

1. **不追求全能 Agent，优先锁死任务边界** — 范围越宽，线上风险越高
2. **调试不看最终回答，看整条决策链路** — 计划、参数、接口返回
3. **工具必须加两层防护** — 入参强校验 + 出参可信度校验
4. **不迷信自动规划，长链路人工控流程** — 主干固定编排，Agent 只处理分支

---

## 🗓️ 15天学习计划

### Phase 1: 基础筑基（Day 1-3）

| 天数 | 项目 | 核心任务 | 预计耗时 |
|------|------|----------|----------|
| Day 1 | [P01: LLM API 调用基础](phase1-foundation/p01_llm_api_basics.py) | messages 结构、streaming、多轮对话 | 3h |
| Day 2 | [P02: Prompt 工程实战](phase1-foundation/p02_prompt_engineering.py) | 结构化 JSON 输出、few-shot、自动重试 | 4h |
| Day 3 | [P03: Function Calling](phase1-foundation/p03_function_calling.py) | 工具调用循环、多步调用、异常处理 | 4h |

**Phase 1 产出**：能独立调用 LLM API，让模型稳定输出结构化结果，能调用外部工具

---

### Phase 2: Agent 核心（Day 4-7）

| 天数 | 项目 | 核心任务 | 预计耗时 |
|------|------|----------|----------|
| Day 4 | [P04: 手写 ReAct Agent](phase2-agent-core/p04_react_agent.py) | 纯手写推理循环，理解 Agent 本质 | 5h |
| Day 5 | ReAct 进阶：多工具 + 记忆 | 增加工具数量，添加短期记忆 | 3h |
| Day 6 | [P05: LangChain + LangGraph](phase2-agent-core/p05_langchain_langgraph.py) | 框架入门，状态机工作流 | 5h |
| Day 7 | 对比实验 | 手写版 vs 框架版，理解框架解决了什么问题 | 3h |

**Phase 2 产出**：理解 Agent 的本质是"推理 + 行动"循环，能用框架快速搭建工作流

---

### Phase 3: 生产化（Day 8-11）

| 天数 | 项目 | 核心任务 | 预计耗时 |
|------|------|----------|----------|
| Day 8 | [P06: RAG 知识库问答](phase3-production/p06_rag_knowledge_base.py) | 文档切分、向量检索、引用溯源 | 6h |
| Day 9 | [P07: 工具双层防护](phase3-production/p07_tool_protection.py) | 入参校验、出参校验、重试、兜底 | 4h |
| Day 10 | [P08: 多 Agent 协作](phase3-production/p08_multi_agent_collaboration.py) | Planner/Searcher/Analyst/Writer 流水线 | 6h |
| Day 11 | 集成实战 | 将 P06+P07+P08 组合成完整系统 | 4h |

**Phase 3 产出**：能生产级 Agent，具备知识库、防护、多角色协作能力

---

### Phase 4: 商业级（Day 12-15）

| 天数 | 项目 | 核心任务 | 预计耗时 |
|------|------|----------|----------|
| Day 12 | [P09: 商标核验 Agent](phase4-commercial/p09_trademark_agent.py) | 垂直领域完整应用（参考文章真实案例） | 6h |
| Day 13 | Web 界面 + 部署 | FastAPI + 前端页面 + 云部署 | 5h |
| Day 14 | [P10: 终极项目](phase4-commercial/p10_final_project.py) | 选择一个方向，独立完成可商用 Agent | 8h |
| Day 15 | 打磨 + 上线 | 用户测试、修复 bug、写文档、定价 | 5h |

**Phase 4 产出**：一个可以直接展示给客户的可商用 Agent

---

## 🛠️ 环境准备

```bash
# Python 3.10+
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install openai langchain langchain-openai langgraph chromadb pypdf fastapi uvicorn

# 设置 API Key
export OPENAI_API_KEY="your_key"
export OPENAI_BASE_URL="https://api.openai.com/v1"  # 或兼容端点
```

---

## 📊 学习进度追踪

打开 [仪表盘](dashboard/index.html) 查看：
- 15天打卡日历
- 项目完成状态
- 能力雷达图
- 成就系统

---

## 💰 接单方向参考（来自原文）

1. **商标核验 Agent** — 产品同学已稳定接单
2. **垂直 Agent 小程序** — 一周破千用户
3. **企业客服 Agent** — 自主解决率大幅提升
4. **招投标监控 Agent** — 企业刚需
5. **内容生成 Agent** — 小红书/公众号批量产出

---

## 📚 推荐学习资源

- **框架**：LangChain、LangGraph、LlamaIndex、ModelScope
- **博主**：李沐（理论）、王树义（实战）、阿泽的 AI 笔记（工程踩坑）
