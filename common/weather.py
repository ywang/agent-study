"""和风天气 QWeather 工具

从 p04/p05 抽取的共享模块。要点回顾：
- 新注册账号必须使用专属 API Host（控制台"设置 → API Host"）
- 认证用 X-QW-Api-Key 请求头（query 参数 key 已废弃）
- 响应体始终是 gzip 压缩的，必须解压后再解析 JSON
"""
import gzip
import json
import os
import urllib.parse
import urllib.request

from common import SSL_CTX


def _read_json(resp) -> dict:
    """读取响应并解析 JSON，自动处理 gzip（和风天气专用域名始终返回 gzip 压缩体）"""
    raw = resp.read()
    # 两种判断：响应头声明 gzip，或字节以 gzip 魔数 0x1f 0x8b 开头（双保险）
    if resp.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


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
