"""共享工具模块：跨 phase 复用的基础设施和工具函数

当前内容：
- SSL_CTX: 带 certifi 证书的 SSL 上下文（macOS Python 缺系统证书的通用解法）
- weather.get_weather: 和风天气实时天气查询
"""
import ssl

# 【修复】macOS 上 Python 默认拿不到系统 SSL 证书，会报
# CERTIFICATE_VERIFY_FAILED。用 certifi 的证书包解决（openai 包已自带该依赖）
try:
    import certifi
    SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL_CTX = None  # 没装 certifi 时用默认行为
