"""
P06: RAG 知识库问答系统
======================
目标：实现检索增强生成（RAG），让 Agent 能基于私有知识库回答问题

任务清单：
1. 文档加载与切分（PDF / Markdown / 网页）
2. 向量化（Embedding）与存储（FAISS / Chroma）
3. 检索：相似度搜索 + 关键词搜索混合
4. 生成：检索到的上下文 + 问题 → LLM 生成回答
5. 引用溯源：回答中标注信息来源

验收标准：
- [ ] 能加载至少 3 种格式的文档
- [ ] 切分策略合理（按段落 / 按语义）
- [ ] 检索结果相关度 > 80%（人工评估）
- [ ] 回答包含引用来源
- [ ] 无答案时诚实说"不知道"，不编造

推荐技术栈：
- 向量数据库：ChromaDB（轻量）或 FAISS
- Embedding：text-embedding-3-small 或 bge-small-zh
- 文档加载：PyPDF、BeautifulSoup
"""

import os
from typing import Optional

# TODO: 安装依赖
# pip install chromadb pypdf beautifulsoup4 langchain-text-splitters

# ============ 文档切分 ============

def split_document(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """
    将长文档切分成小块
    - chunk_size: 每块最大字符数
    - overlap: 相邻块重叠字符数（避免语义断裂）
    """
    # TODO: 实现智能切分
    # 1. 优先按段落切分
    # 2. 段落过长再按句子切分
    # 3. 保证 overlap
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
    return chunks


# ============ 向量存储 ============

class VectorStore:
    """简单的向量存储（TODO: 用 ChromaDB 替代）"""

    def __init__(self):
        self.documents: list[str] = []
        self.embeddings: list[list[float]] = []

    def add_documents(self, documents: list[str], embeddings: list[list[float]]):
        """添加文档及其向量"""
        self.documents.extend(documents)
        self.embeddings.extend(embeddings)

    def search(self, query_embedding: list[float], top_k: int = 3) -> list[tuple[str, float]]:
        """相似度搜索，返回 (文档, 相似度) 列表"""
        # TODO: 计算余弦相似度，返回 top_k
        raise NotImplementedError("请实现向量搜索")


# ============ RAG 管道 ============

class RAGPipeline:
    """完整的 RAG 管道"""

    def __init__(self):
        self.vector_store = VectorStore()

    def ingest(self, file_path: str):
        """摄入文档：加载 → 切分 → 向量化 → 存储"""
        # TODO:
        # 1. 根据文件后缀加载文档（.pdf / .md / .html / .txt）
        # 2. split_document()
        # 3. 调用 embedding API 获取向量
        # 4. vector_store.add_documents()
        raise NotImplementedError("请实现文档摄入")

    def query(self, question: str) -> dict:
        """查询：问题向量化 → 检索 → 生成回答"""
        # TODO:
        # 1. 将问题向量化
        # 2. vector_store.search() 获取 top_k 相关文档
        # 3. 构造 prompt: context + question
        # 4. 调用 LLM 生成回答
        # 5. 返回 {answer, sources, confidence}
        return {
            "answer": "TODO",
            "sources": [],
            "confidence": 0.0,
        }


# ============ Prompt 模板 ============

RAG_SYSTEM_PROMPT = """你是一个基于知识库的问答助手。请根据以下检索到的上下文回答用户问题。

规则：
1. 只根据提供的上下文回答，不要编造
2. 如果上下文中没有答案，直接说"根据现有资料无法回答这个问题"
3. 回答要简洁准确，引用来源编号（如 [1], [2]）

上下文：
{context}

问题：{question}
"""


if __name__ == "__main__":
    # rag = RAGPipeline()
    # rag.ingest("docs/product_manual.pdf")
    # result = rag.query("产品的退款政策是什么？")
    # print(result["answer"])
    print("TODO: 实现后运行")
