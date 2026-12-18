"""
P07: 工具双层防护（生产级）
==========================
目标：实现文章中强调的"入参强校验 + 出参可信度校验"防护机制

文章核心观点：
- 接口能通不代表稳，空值、报错直接喂给大模型，错误会连锁传导
- 入参强校验，出参可信度校验
- 异常直接拦截，走重试或兜底

任务清单：
1. 实现 @validate_input 装饰器（入参校验）
2. 实现 @validate_output 装饰器（出参校验）
3. 实现异常重试机制（指数退避）
4. 实现兜底机制（fallback 返回默认值）
5. 实现工具调用日志记录（调试用）

验收标准：
- [ ] 入参类型错误能被拦截并给出清晰提示
- [ ] 出参格式异常能被识别并触发重试
- [ ] 网络超时能自动重试（最多3次）
- [ ] 工具完全挂掉时有兜底返回
- [ ] 所有调用有结构化日志（时间、参数、耗时、结果）
"""

import time
import functools
import logging
from typing import Any, Callable

# ============ 日志配置 ============

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("agent.tools")


# ============ 入参校验装饰器 ============

def validate_input(schema: dict) -> Callable:
    """
    入参校验装饰器
    schema 示例:
    {
        "city": {"type": str, "required": True, "min_len": 2, "max_len": 20},
        "days": {"type": int, "required": False, "min": 1, "max": 30},
    }
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(**kwargs) -> Any:
            # TODO: 实现入参校验
            # 1. 检查必填字段
            # 2. 检查类型
            # 3. 检查长度/范围
            # 4. 校验失败抛出 ValueError，附带清晰的错误信息
            for key, rules in schema.items():
                if rules.get("required") and key not in kwargs:
                    raise ValueError(f"缺少必填参数: {key}")
                if key in kwargs:
                    val = kwargs[key]
                    expected_type = rules.get("type")
                    if expected_type and not isinstance(val, expected_type):
                        raise ValueError(
                            f"参数 {key} 类型错误: 期望 {expected_type.__name__}, "
                            f"实际 {type(val).__name__}"
                        )
                    if "min_len" in kwargs[key] and len(kwargs[key]) < rules["min_len"]:
                        raise ValueError(f"参数 {key} 长度过短")
            return func(**kwargs)
        return wrapper
    return decorator


# ============ 出参校验装饰器 ============

def validate_output(expected_type: type, validator: Callable = None) -> Callable:
    """
    出参校验装饰器
    - expected_type: 期望的返回类型
    - validator: 自定义校验函数 (result) -> bool
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            result = func(*args, **kwargs)

            # 类型检查
            if not isinstance(result, expected_type):
                raise TypeError(
                    f"工具 {func.__name__} 返回类型错误: "
                    f"期望 {expected_type.__name__}, 实际 {type(result).__name__}"
                )

            # 空值检查
            if result is None or result == "":
                raise ValueError(f"工具 {func.__name__} 返回空值")

            # 自定义校验
            if validator and not validator(result):
                raise ValueError(f"工具 {func.__name__} 输出校验失败")

            return result
        return wrapper
    return decorator


# ============ 重试装饰器 ============

def retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0) -> Callable:
    """
    指数退避重试
    - max_attempts: 最大尝试次数
    - delay: 初始延迟（秒）
    - backoff: 退避倍数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            current_delay = delay

            for attempt in range(1, max_attempts + 1):
                try:
                    logger.info(f"🔄 第 {attempt} 次调用 {func.__name__}")
                    result = func(*args, **kwargs)
                    logger.info(f"✅ {func.__name__} 调用成功")
                    return result
                except Exception as e:
                    last_exception = e
                    logger.warning(
                        f"❌ {func.__name__} 第 {attempt} 次失败: {e}"
                    )
                    if attempt < max_attempts:
                        time.sleep(current_delay)
                        current_delay *= backoff

            logger.error(f"💥 {func.__name__} 重试 {max_attempts} 次后仍失败")
            raise last_exception
        return wrapper
    return decorator


# ============ 兜底装饰器 ============

def fallback(default: Any) -> Callable:
    """失败时返回默认值"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.error(f"⚠️ {func.__name__} 失败，使用兜底值: {e}")
                return default
        return wrapper
    return decorator


# ============ 日志装饰器 ============

def log_call(func: Callable) -> Callable:
    """记录工具调用日志"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start = time.time()
        logger.info(f"📞 调用 {func.__name__} args={args} kwargs={kwargs}")
        try:
            result = func(*args, **kwargs)
            elapsed = time.time() - start
            logger.info(f"📤 {func.__name__} 返回 ({elapsed:.2f}s): {str(result)[:200]}")
            return result
        except Exception as e:
            elapsed = time.time() - start
            logger.error(f"💥 {func.__name__} 异常 ({elapsed:.2f}s): {e}")
            raise
    return wrapper


# ============ 实战示例：带防护的天气工具 ============

@log_call
@fallback(default="暂无天气数据")
@retry(max_attempts=3, delay=1.0, backoff=2.0)
@validate_output(expected_type=str, validator=lambda x: len(x) > 0)
@validate_input({
    "city": {"type": str, "required": True, "min_len": 2, "max_len": 20},
})
def get_weather(city: str) -> str:
    """查询天气（带完整防护）"""
    # TODO: 接入真实天气 API
    weather_db = {
        "北京": "晴，15°C",
        "上海": "多云，18°C",
    }
    if city not in weather_db:
        raise ValueError(f"未知城市: {city}")
    return weather_db[city]


if __name__ == "__main__":
    # 测试防护机制
    # print(get_weather(city="北京"))    # 正常
    # print(get_weather(city=""))         # 触发入参校验
    # print(get_weather(city="深圳"))      # 触发重试 → 兜底
    print("TODO: 运行测试")
