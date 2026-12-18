"""
P02: Prompt 工程实战
====================
目标：掌握 Prompt 设计技巧，让模型输出稳定结构化的结果

任务清单：
1. 实现一个 JSON 输出解析器（带重试）
2. 实现 few-shot prompt 模板系统
3. 实现 Chain-of-Thought 推理引导
4. 做一个"文章摘要 → 结构化标签提取"的实战

验收标准：
- [ ] 输出严格符合 JSON Schema 定义
- [ ] 解析失败能自动重试（最多3次）
- [ ] few-shot 示例能显著提升准确率
- [ ] 同一个 prompt 对 10 篇不同文章输出格式一致
"""

import json
import os
import re  # 【修复4】用正则替代 strip，精确去掉 markdown 代码块包裹
from typing import Any
from openai import OpenAI


# 【修复1】定义 ValidationError 异常类
# 之前代码里直接 raise ValidationError(...) 但从没定义过，跑到这会 NameError
class ValidationError(Exception):
    """Schema 校验失败时抛出"""
    pass

# ============ Prompt 模板 ============

# 【修复5】加入 Chain-of-Thought 推理引导
# 要求模型先展示"分析过程"再输出 JSON，提升复杂判断（如情感矛盾）的准确率
ARTICLE_TAGGING_SYSTEM = """你是一个专业的内容分析助手。
你的任务是阅读文章，先思考推理，再输出严格的 JSON 格式结果。

请按以下格式输出（先写分析过程，最后一行是 JSON）：

分析过程：
1. 文章核心讲了什么？
2. 有哪些正面/负面/中性的信息？
3. 综合判断情感倾向是什么？

最终输出必须是合法 JSON，格式如下：
{
  "summary": "一句话摘要（不超过50字）",
  "tags": ["标签1", "标签2", "标签3"],
  "sentiment": "positive|negative|neutral",
  "key_points": ["要点1", "要点2", "要点3"]
}
"""

# 【修复】isinstance() 不支持 list[str] 这种参数化泛型，只能用裸类型 list
# 如果需要校验列表内元素类型，得在 isinstance 之后再单独判断
ARTICLE_TAGGING_SCHEMA = {
    "summary": str,
    "tags": list,
    "sentiment": str,
    "key_points": list,
}

# ============ Few-shot 示例 ============

FEW_SHOT_EXAMPLES = [
    {
        "article": "今天股市大涨，上证指数涨幅2.3%，科技板块领涨，半导体、人工智能概念股表现强劲。",
        "output": {
            "summary": "股市大涨，科技板块领涨",
            "tags": ["股市", "科技", "半导体"],
            "sentiment": "positive",
            "key_points": ["上证指数涨2.3%", "科技板块领涨", "半导体AI股表现强劲"]
        }
    },
    # TODO: 补充 2-3 个示例
    {
        "article": "某公司发布财报，营收同比下降15%，股价暴跌...",
        "output": {
            "summary": "营收下滑，股价暴跌",
            "tags": ["股市", "财报","下跌"],
            "sentiment": "negative",
            "key_points": ["上证指数跌15%", "股价暴跌"]
        }
    },
    # 中性
    {
        "article": "某公司发布财报，营收同比下降15%，股价暴跌，但公司业务表现良好。",
        "output": {
            "summary": "营收下滑，业务表现良好",
            "tags": ["股市", "财报","业务"],
            "sentiment": "neutral",
            "key_points": ["上证指数跌15%", "业务表现良好"]
        }
    },

]


# ============ JSON 解析器 ============

def parse_json_response(text: str) -> dict:
    """从模型输出中提取并解析 JSON"""
    try:
        # 【修复4】用正则精确去掉 markdown 代码块包裹
        # 之前 text.replace("```json", "{") 是错的：会把 ```json 变成 {，
        # 如果 JSON 本身以 { 开头，就会变成两个 {。
        # 正确做法：用 re.sub 把 ```json 和 ``` 标记删掉，保留中间内容
        text = re.sub(r"```(?:json)?\s*", "", text)

        # 找到第一个 { 和最后一个 } 之间的内容
        # （因为 CoT 模式下输出前面有"分析过程"文本，要从中定位 JSON）
        start = text.index("{")
        end = text.rindex("}")
        json_str = text[start:end + 1]
        return json.loads(json_str)
    except (ValueError, json.JSONDecodeError) as e:
        raise ValueError(f"JSON 格式错误: {e}")


def call_llm(prompt: str, system: str) -> str:
    """调用 LLM 并返回原始输出"""
    # TODO: 实现 LLM 调用
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    )
    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def call_llm_with_retry(
    prompt: str,
    system: str,
    schema: dict,
    max_retries: int = 3,
) -> dict:
    """调用 LLM 并自动重试直到输出合法 JSON"""
    # TODO: 实现带重试的调用
    for i in range(max_retries):
        response = call_llm(prompt, system)
        print(f"第{i+1}次调用原始输出: {response}")
        try:
            result = parse_json_response(response)
            validate_against_schema(result, schema)
            return result
        except (ValueError, ValidationError) as e:
            prompt = f"上次输出格式错误: {e}\n请严格按照要求输出 JSON。\n原始内容: {prompt}"

    raise ValueError("最大重试次数超过限制")


# ============ Schema 校验 ============

def validate_against_schema(data: dict, schema: dict) -> bool:
    """简单校验数据是否符合 schema 要求"""
    for field, expected_type in schema.items():
        # 检查字段是否存在
        if field not in data:
            raise ValidationError(f"缺少字段: {field}")
        # 检查字段类型
        # 【修复】isinstance() 第二个参数不能是 list[str] 这种泛型，只能用裸类型 list
        # 如需校验列表内元素，可在此处补充：if expected_type is list: all(isinstance(x, str) for x in data[field])
        if not isinstance(data[field], expected_type):
            raise ValidationError(
                f"字段 {field} 类型错误: 期望 {expected_type.__name__}, "
                f"实际 {type(data[field]).__name__}"
            )
    return True


# ============ 实战：文章标签提取 ============

def tag_article(article_text: str) -> dict:
    """对文章进行标签提取"""

    # 【修复3】正确组装 few-shot 示例
    # 之前直接 {FEW_SHOT_EXAMPLES} 会渲染成 Python repr（带单引号、嵌套花括号），
    # 模型读起来很费劲。现在格式化成"输入→输出"的自然语言文本
    few_shot_text = ""
    for i, ex in enumerate(FEW_SHOT_EXAMPLES, 1):
        few_shot_text += f"\n示例{i}：\n"
        few_shot_text += f"文章：{ex['article']}\n"
        few_shot_text += f"分析结果：{json.dumps(ex['output'], ensure_ascii=False)}\n"

    prompt = f"""
请分析以下文章：

---
{article_text}
---

{ARTICLE_TAGGING_SYSTEM}

参考以下示例，学习输出格式和分析思路：
{few_shot_text}

现在请分析上面的文章，先写分析过程，再输出 JSON。
"""

    result = call_llm_with_retry(
        prompt,
        system=ARTICLE_TAGGING_SYSTEM,
        schema=ARTICLE_TAGGING_SCHEMA,
    )
    return result


if __name__ == "__main__":
    test_article = """
    OpenAI 发布了 GPT-5 模型，在多项基准测试中刷新纪录。
    新模型在数学推理、代码生成和多语言理解方面有显著提升。
    API 价格保持不变，预计下月开放给所有开发者使用。
    """
    result = tag_article(test_article)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    # print("TODO: 实现后运行")
