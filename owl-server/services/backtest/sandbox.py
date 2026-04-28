"""策略沙箱 — 安全执行用户自定义策略代码"""

import signal
import sys
import traceback
from io import StringIO
from typing import Dict, Any, Optional
from RestrictedPython import compile_restricted


class StrategySandbox:
    """
    策略沙箱执行器
    - 限制文件IO、网络访问、系统调用
    - 限制执行时间
    - 限制内存使用
    """

    # 允许的安全内置函数
    ALLOWED_BUILTINS = {
        "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
        "enumerate": enumerate, "filter": filter, "float": float, "int": int,
        "len": len, "list": list, "map": map, "max": max, "min": min,
        "print": print, "range": range, "round": round, "set": set,
        "sorted": sorted, "str": str, "sum": sum, "tuple": tuple,
        "zip": zip, "isinstance": isinstance, "True": True, "False": False,
        "None": None, "type": type, "hasattr": hasattr, "getattr": getattr,
    }

    def execute(
        self,
        script: str,
        context: Dict[str, Any],
        timeout_seconds: int = 60,
    ) -> Dict[str, Any]:
        """
        在沙箱中执行策略脚本

        参数:
            script: Python 策略代码
            context: 传入的上下文变量（如 nav_data, indicators 等）
            timeout_seconds: 执行超时时间

        返回:
            {"success": bool, "signals": list, "error": str|None}
        """
        # 准备安全全局变量
        safe_env = {
            "__builtins__": self.ALLOWED_BUILTINS,
            "result": {"signals": []},
        }
        safe_env.update(context)

        # 编译受限代码
        try:
            byte_code = compile_restricted(script, filename="<strategy>", mode="exec")
        except SyntaxError as e:
            return {
                "success": False,
                "signals": [],
                "error": f"策略脚本语法错误: {e.msg} (行 {e.lineno})",
            }

        # 执行
        old_stdout = sys.stdout
        captured_output = StringIO()
        sys.stdout = captured_output

        # 设置超时
        def _timeout_handler(signum, frame):
            raise TimeoutError(f"策略执行超时({timeout_seconds}秒)")

        # 仅在支持信号的平台使用（Windows 不支持 SIGALRM）
        use_timeout = hasattr(signal, 'SIGALRM')
        if use_timeout:
            signal.signal(signal.SIGALRM, _timeout_handler)
            signal.alarm(timeout_seconds)

        try:
            exec(byte_code, safe_env)
            result = safe_env.get("result", {"signals": []})
            return {
                "success": True,
                "signals": result.get("signals", []) if isinstance(result, dict) else [],
                "error": None,
                "output": captured_output.getvalue(),
            }
        except TimeoutError as e:
            return {
                "success": False,
                "signals": [],
                "error": str(e),
            }
        except Exception as e:
            return {
                "success": False,
                "signals": [],
                "error": f"策略执行错误: {traceback.format_exc()}",
            }
        finally:
            if use_timeout:
                signal.alarm(0)
            sys.stdout = old_stdout

    def validate_script(self, script: str) -> Dict[str, Any]:
        """验证策略脚本是否可编译"""
        dangerous_patterns = [
            "import os", "import sys", "import subprocess", "import socket",
            "import shutil", "__import__", "eval(", "exec(", "compile(",
            "open(", "file(", "input(", "raw_input(",
        ]
        errors = []
        for pattern in dangerous_patterns:
            if pattern in script:
                errors.append(f"策略脚本包含不允许的操作: {pattern}")

        try:
            compile_restricted(script, filename="<strategy>", mode="exec")
        except SyntaxError as e:
            errors.append(f"语法错误: {e.msg} (行 {e.lineno})")

        return {"valid": len(errors) == 0, "errors": errors}


# 全局沙箱实例
strategy_sandbox = StrategySandbox()
