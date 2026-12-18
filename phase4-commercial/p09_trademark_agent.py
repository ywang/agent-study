"""
P09: 垂直领域 Agent —— 商标核验助手（商业级）
==============================================
参考文章中的真实案例："产品同学做商标核验 Agent，稳定接单"

目标：完成一个可以直接接单的垂直领域 Agent

功能定义：
1. 用户输入一个商标名称
2. Agent 自动查询商标注册数据库（模拟）
3. 分析近似商标、注册类别、风险等级
4. 生成结构化的核验报告（可导出 PDF）
5. Web 界面让用户交互

技术要点（综合前 8 个项目）：
- 任务边界锁死：只做商标核验，不做其他（文章核心观点）
- 工具双层防护：商标查询 API 入参/出参校验
- 决策链路可调试：每一步都有日志
- RAG：接入商标法规知识库
- 多 Agent：查询 Agent + 分析 Agent + 报告 Agent

任务清单：
1. 定义商标数据模型（商标名、类别、状态、近似度）
2. 实现商标查询工具（带防护）
3. 实现近似度分析算法（字符串相似度 + LLM 判断）
4. 实现报告生成（Markdown → PDF）
5. 实现 FastAPI Web 界面

验收标准：
- [ ] 输入一个商标名，30秒内返回完整核验报告
- [ ] 报告包含：注册状态、近似风险、建议类别、法律依据
- [ ] 错误输入（空、过长、特殊字符）有友好提示
- [ ] Web 界面可交互，报告可下载
- [ ] 整个系统能稳定运行 100 次调用不出错（压测）
"""

from dataclasses import dataclass, field
from typing import Optional
import json


# ============ 数据模型 ============

@dataclass
class Trademark:
    name: str
    category: str  # 国际分类，如 "第9类-软件"
    status: str     # 已注册 / 申请中 / 已驳回 / 未注册
    applicant: str
    application_date: str
    similarity_score: float = 0.0  # 与查询词的相似度


@dataclass
class TrademarkReport:
    query_name: str
    exact_match: Optional[Trademark] = None
    similar_marks: list[Trademark] = field(default_factory=list)
    risk_level: str = "low"  # low / medium / high
    recommendation: str = ""
    legal_basis: list[str] = field(default_factory=list)


# ============ 商标查询工具（带防护） ============

# TODO: 复用 P07 的防护装饰器
# @log_call
# @retry(max_attempts=3)
# @validate_input({"name": {"type": str, "required": True, "min_len": 1, "max_len": 50}})
def search_trademark(name: str) -> list[Trademark]:
    """
    查询商标数据库
    TODO: 接入真实商标局 API 或第三方数据服务
    """
    # 模拟数据库
    mock_db = [
        Trademark("智能助手", "第9类-软件", "已注册", "XX科技有限公司", "2023-01-15", 0.95),
        Trademark("智助", "第9类-软件", "申请中", "YY公司", "2024-03-20", 0.65),
        Trademark("助手通", "第35类-广告", "已注册", "ZZ传媒", "2022-11-08", 0.45),
    ]
    # 按相似度过滤
    results = [t for t in mock_db if t.similarity_score > 0.3]
    return results


# ============ 分析 Agent ============

def analyze_risk(
    query_name: str,
    results: list[Trademark],
) -> TrademarkReport:
    """
    分析商标注册风险
    TODO: 用 LLM 增强分析，结合商标法知识库（RAG）
    """
    report = TrademarkReport(query_name=query_name)

    # 精确匹配检查
    for t in results:
        if t.similarity_score > 0.9:
            report.exact_match = t
            report.risk_level = "high"
            report.recommendation = f"该名称已被 {t.applicant} 在 {t.category} 注册，不建议使用"
            break

    # 近似商标
    if not report.exact_match:
        report.similar_marks = [t for t in results if 0.5 < t.similarity_score <= 0.9]
        if report.similar_marks:
            report.risk_level = "medium"
            report.recommendation = f"存在 {len(report.similar_marks)} 个近似商标，建议修改后再申请"
        else:
            report.risk_level = "low"
            report.recommendation = "未发现冲突商标，可以尝试申请"

    # 法律依据（RAG: 从知识库检索相关法条）
    report.legal_basis = [
        "《商标法》第三十条：申请注册的商标与他人在先注册的商标不相类似",
        # TODO: 接入 RAG 知识库，根据具体情况引用对应法条
    ]

    return report


# ============ 报告生成 ============

def generate_report_markdown(report: TrademarkReport) -> str:
    """生成 Markdown 格式报告"""
    md = f"""# 商标核验报告

**查询商标**: {report.query_name}
**风险等级**: {'🔴 高' if report.risk_level == 'high' else '🟡 中' if report.risk_level == 'medium' else '🟢 低'}

## 核验结论
{report.recommendation}

## 精确匹配
"""
    if report.exact_match:
        md += f"""
| 项目 | 内容 |
|------|------|
| 商标名 | {report.exact_match.name} |
| 分类 | {report.exact_match.category} |
| 状态 | {report.exact_match.status} |
| 申请人 | {report.exact_match.applicant} |
| 申请日期 | {report.exact_match.application_date} |
"""
    else:
        md += "\n未发现精确匹配。\n"

    if report.similar_marks:
        md += "\n## 近似商标\n\n"
        for t in report.similar_marks:
            md += f"- **{t.name}** ({t.category}) - 相似度 {t.similarity_score:.0%}\n"

    md += "\n## 法律依据\n"
    for basis in report.legal_basis:
        md += f"- {basis}\n"

    md += "\n---\n*本报告由 AI Agent 自动生成，仅供参考，不构成法律建议。*\n"
    return md


# ============ Web 界面（TODO: FastAPI） ============

def run_web_ui():
    """启动 Web 界面"""
    # TODO: 用 FastAPI + 简单 HTML 实现
    # from fastapi import FastAPI, Form
    # from fastapi.responses import HTMLResponse
    # app = FastAPI()
    #
    # @app.get("/", response_class=HTMLResponse)
    # async def home():
    #     return """<form action="/check" method="post">
    #     商标名: <input name="name">
    #     <button type="submit">核验</button>
    #     </form>"""
    #
    # @app.post("/check")
    # async def check(name: str = Form(...)):
    #     results = search_trademark(name)
    #     report = analyze_risk(name, results)
    #     md = generate_report_markdown(report)
    #     return HTMLResponse(content=f"<pre>{md}</pre>")
    #
    # import uvicorn
    # uvicorn.run(app, host="0.0.0.0", port=8000)
    print("TODO: 实现 Web UI")


# ============ 主流程 ============

def verify_trademark(name: str) -> str:
    """一键核验：查询 → 分析 → 生成报告"""
    results = search_trademark(name)
    report = analyze_risk(name, results)
    return generate_report_markdown(report)


if __name__ == "__main__":
    # 命令行测试
    print(verify_trademark("智能助手"))
    # 启动 Web
    # run_web_ui()
