"""LLM 客户端共享模块：统一构造 OpenAI 兼容客户端

从 p01/p03/p04/p05 抽取的重复代码。配置全部来自环境变量（.env）：
- OPENAI_API_KEY
- OPENAI_BASE_URL（默认 https://api.deepseek.com）
- OPENAI_MODEL（默认 deepseek-flash）
"""
import os
from typing import Optional

from openai import OpenAI

# 模块加载时读一次默认模型，作为全局兜底
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "deepseek-flash")


def llm_config() -> dict:
    """集中读取 LLM 配置（单一来源），LangChain 的 ChatOpenAI 也能直接用"""
    return {
        "model": os.getenv("OPENAI_MODEL", DEFAULT_MODEL),
        "api_key": os.getenv("OPENAI_API_KEY"),
        "base_url": os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com"),
    }


def get_client(**overrides) -> OpenAI:
    """构造 OpenAI 兼容客户端，overrides 可临时覆盖客户端级配置

    注意：model 不是 client 级参数（它在每次 create 请求时传），
    所以这里只取 api_key / base_url
    """
    cfg = llm_config()
    return OpenAI(api_key=cfg["api_key"], base_url=cfg["base_url"], **overrides)


def call_llm(prompt: str, system: Optional[str] = None, model: Optional[str] = None, **kwargs) -> str:
    """单轮快捷调用：不需要维护对话历史时用这个

    system: 可选系统提示词
    model:  可选临时换模型
    kwargs: 其他 API 参数（temperature、reasoning_effort 等）
    """
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    cfg = llm_config()
    if model:
        cfg["model"] = model

    response = get_client().chat.completions.create(model=cfg["model"], messages=messages, **kwargs)
    return response.choices[0].message.content
