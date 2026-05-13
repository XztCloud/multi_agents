"""
ShellToolkit 异步版本
使用 asyncio.subprocess 实现跨平台异步 Shell 命令调用
支持 Windows 和 Linux 环境
"""
import os
import sys
import asyncio
import shlex
import subprocess
from pathlib import Path
import traceback
from typing import List, Optional, Literal, Union, Dict, Any
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import BaseToolkit, StructuredTool

from app.config import load_config


class ExecuteShellInput(BaseModel):
    """执行 Shell 命令"""
    command: str = Field(..., description="要执行的 Shell 命令字符串")
    cwd: Optional[str] = Field(None, description="命令执行的工作目录，None 表示在workspace 或 当前目录")
    timeout: Optional[int] = Field(60, ge=1, le=600, description="命令超时时间（秒），None 表示不限制，默认60秒")


class RunScriptInput(BaseModel):
    """执行脚本文件"""
    script_path: str = Field(..., description="脚本文件路径")
    args: Optional[str] = Field("", description="脚本参数字符串")
    cwd: Optional[str] = Field(None, description="命令执行的工作目录")
    timeout: Optional[int] = Field(60, description="命令超时时间（秒），默认60秒")


class ListProcessesInput(BaseModel):
    """列出进程"""
    pattern: Optional[str] = Field(None, description="进程名匹配模式（如 python、node），None 表示列出所有进程")


class KillProcessInput(BaseModel):
    """终止进程"""
    pid: Optional[int] = Field(None, description="进程ID")
    name: Optional[str] = Field(None, description="进程名，与pid二选一")
    force: bool = Field(False, description="是否强制终止，默认False")


class GetSystemInfoInput(BaseModel):
    """获取系统信息"""
    info_type: Literal["os", "cpu", "memory", "disk", "network", "all"] = Field(
        "all", description="信息类型：os(操作系统)、cpu(处理器)、memory(内存)、disk(磁盘)、network(网络)、all(全部)"
    )


# class ShellToolkit(BaseToolkit):
class ShellToolkit():
    """
    异步 Shell 工具包
    支持跨平台（Windows/Linux/macOS）的异步 Shell 命令执行
    """

    name: str = "Async Shell Toolkit"
    description: str = "跨平台异步 Shell 命令执行工具包"
    _MAX_OUTPUT = 600
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._platform = sys.platform
        self._is_windows = self._platform.startswith("win")
        self._is_linux = self._platform.startswith("linux")
        self._is_macos = self._platform.startswith("darwin")

    async def aexecute_shell(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout: Optional[int] = 60,
    ) -> str:
        """
        异步执行 Shell 命令

        Args:
            command: 要执行的命令字符串
            cwd: 工作目录
            timeout: 超时时间（秒）

        Returns:
            执行结果
        """
        # result = {
        #     "command": command,
        #     "success": False,
        #     "returncode": None,
        #     "stdout": "",
        #     "stderr": "",
        #     "error": None,
        #     "cwd": cwd or os.getcwd(),
        #     "platform": self._platform
        # }
        print(f'ori cwd is {cwd}')
        cwd = cwd or os.path.expanduser(load_config().agent_config.llm_config.workspace)
        print(f'step 0 cwd is {cwd}, command: {command}, timeout: {timeout}')
        env = os.environ.copy()


        try:
            # 验证工作目录
            if cwd and not os.path.isdir(cwd):
                print(f'工作目录不存在: {cwd}')
                return f"工作目录不存在: {cwd}"

            # 准备环境变量
            process_env = os.environ.copy()
            if env:
                process_env.update(env)

            # 执行命令
            print(f'process_env is {process_env}')
            safe_env = {str(k): str(v) for k, v in process_env.items()} if process_env else None
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
                env=safe_env
            )

            # 等待命令完成（带超时）
            try:
                if timeout:
                    print(f'step 1 ')
                    stdout, stderr = await asyncio.wait_for(
                        proc.communicate(),
                        timeout=timeout
                    )
                    print(f'step2 stdout:{stdout}, stderr:{stderr}')
                else:
                    print(f'step 1-1 ')
                    stdout, stderr = await proc.communicate()
                    print(f'step 2-2  stdout:{stdout}, stderr:{stderr}')

                # 解码输出
                # if stdout:
                #     result["stdout"] = stdout.decode("utf-8", errors="replace")
                # if stderr:
                #     result["stderr"] = stderr.decode("utf-8", errors="replace")

                # result["returncode"] = proc.returncode
                # result["success"] = proc.returncode == 0

            except asyncio.TimeoutError:
                # 超时终止进程
                try:
                    print(f'step 3 will kill proc ')
                    proc.kill()
                    await proc.wait(proc.wait(), timeout=5.0)
                except Exception:
                    print(f'step 3 kill proc failed')
                    pass
                print(f'step 3 will kill proc ')
                return f"命令执行超时（{timeout}秒）: {command}"

            output_parts = []

            if stdout:
                output_parts.append(stdout.decode("utf-8", errors="replace"))

            if stderr:
                stderr_text = stderr.decode("utf-8", errors="replace")
                if stderr_text.strip():
                    output_parts.append(f"STDERR:\n{stderr_text}")

            output_parts.append(f"\nExit code: {proc.returncode}")
            print(f'step 4 output_parts: {output_parts} ')
            result = "\n".join(output_parts) if output_parts else "(no output)"

            # Head + tail truncation to preserve both start and end of output
            max_len = self._MAX_OUTPUT
            print(f'step 5  max_len:{max_len}')
            if len(result) > max_len:
                half = max_len // 2
                result = (
                    result[:half]
                    + f"\n\n... ({len(result) - max_len:,} chars truncated) ...\n\n"
                    + result[-half:]
                )
                print(f'step 6  len result:{len(result)} max_len:{max_len}')
            print(f'step 7 result: {result}')
            return result

        except Exception as e:
            # result["error"] = str(e)
            # result["error_type"] = type(e).__name__
            print(f'Error executing command: {e}')
            traceback.print_exc()
            return f"Error executing command: {str(e)}"

    async def arun_script(
        self,
        script_path: str,
        args: str = "",
        cwd: Optional[str] = None,
        timeout: Optional[int] = 60
    ) -> Dict[str, Any]:
        """
        异步执行脚本文件

        Args:
            script_path: 脚本文件路径
            args: 脚本参数
            cwd: 工作目录
            timeout: 超时时间

        Returns:
            执行结果字典
        """
        result = {
            "script_path": script_path,
            "args": args,
            "success": False,
            "error": None
        }

        try:
            # 检查脚本文件是否存在
            if not os.path.isfile(script_path):
                raise FileNotFoundError(f"脚本文件不存在: {script_path}")

            # 获取脚本扩展名
            ext = Path(script_path).suffix.lower()

            # 根据扩展名确定解释器
            interpreter_map = {
                ".sh": ("bash", None) if not self._is_windows else ("bash", None),
                ".bash": ("bash", None),
                ".py": (sys.executable, None),  # 直接使用 sys.executable，不需要额外参数
                ".ps1": ("powershell", "-File") if self._is_windows else ("pwsh", "-File"),
                ".bat": ("cmd", "/c") if self._is_windows else ("wine", "cmd"),
                ".cmd": ("cmd", "/c") if self._is_windows else ("wine", "cmd"),
                ".vbs": ("cscript", "//Nologo") if self._is_windows else ("wine", "cscript"),
            }

            if ext not in interpreter_map:
                # 没有扩展名或未知扩展名，尝试直接执行
                # 添加执行权限（非 Windows）
                if not self._is_windows:
                    try:
                        os.chmod(script_path, 0o755)
                    except Exception:
                        pass

                # 检查是否有 shebang
                with open(script_path, "r", encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    if first_line.startswith("#!"):
                        interpreter_line = first_line[2:].strip()
                        parts = interpreter_line.split()
                        if len(parts) > 1:
                            interpreter = parts[0]
                            arg = " ".join(parts[1:])
                        else:
                            interpreter = parts[0]
                            arg = None
                    else:
                        # 无 shebang，根据平台猜测
                        if self._is_windows:
                            raise ValueError(f"无法确定脚本解释器，请使用已知扩展名或添加 shebang: {script_path}")
                        else:
                            interpreter = "/bin/bash"
                            arg = None
            else:
                interpreter, arg = interpreter_map[ext]

                # Windows 下检查 bash 是否可用
                if ext in [".sh", ".bash"] and self._is_windows:
                    if not self._has_bash():
                        raise RuntimeError("Windows 下执行 .sh 脚本需要安装 Git Bash 或 WSL")

            # 构建命令参数列表
            cmd_parts = [interpreter]
            if arg:
                cmd_parts.extend(arg.split())
            cmd_parts.append(script_path)

            # 处理脚本参数
            if args:
                if self._is_windows:
                    # Windows 下用 shell 模式执行，参数可以拼在命令字符串中
                    base_cmd = f'"{interpreter}"'
                    if arg:
                        base_cmd += f' {arg}'
                    base_cmd += f' "{script_path}" {args}'
                    exec_result = await self.aexecute_shell(
                        command=base_cmd,
                        cwd=cwd,
                        timeout=timeout,
                        capture_output=True,
                        shell=True
                    )
                else:
                    # Linux/macOS 下，使用 shlex 解析参数字符串
                    import shlex
                    parsed_args = shlex.split(args)
                    cmd_parts.extend(parsed_args)

                    # 构建完整命令字符串
                    command = ' '.join(shlex.quote(p) for p in cmd_parts)
                    exec_result = await self.aexecute_shell(
                        command=command,
                        cwd=cwd,
                        timeout=timeout,
                        capture_output=True,
                        shell=False
                    )
            else:
                # 无脚本参数
                if self._is_windows:
                    base_cmd = f'"{interpreter}"'
                    if arg:
                        base_cmd += f' {arg}'
                    base_cmd += f' "{script_path}"'
                    exec_result = await self.aexecute_shell(
                        command=base_cmd,
                        cwd=cwd,
                        timeout=timeout,
                        capture_output=True,
                        shell=True
                    )
                else:
                    import shlex
                    command = ' '.join(shlex.quote(p) for p in cmd_parts)
                    exec_result = await self.aexecute_shell(
                        command=command,
                        cwd=cwd,
                        timeout=timeout,
                        capture_output=True,
                        shell=False
                    )

            result.update(exec_result)
            result["interpreter"] = interpreter

        except Exception as e:
            result["error"] = str(e)
            result["error_type"] = type(e).__name__

        return result

    async def alist_processes(self, pattern: Optional[str] = None) -> Dict[str, Any]:
        """
        异步列出进程

        Args:
            pattern: 进程名匹配模式

        Returns:
            进程列表字典
        """
        result = {
            "pattern": pattern,
            "platform": self._platform,
            "processes": [],
            "total_count": 0,
            "filtered_count": 0,
            "error": None
        }

        try:
            if self._is_windows:
                # Windows 使用 tasklist
                if pattern:
                    cmd = f'tasklist /FI "IMAGENAME eq {pattern}*" /FO CSV /NH'
                else:
                    cmd = 'tasklist /FO CSV /NH'

                exec_result = await self.aexecute_shell(cmd, shell=True)

                if exec_result["success"]:
                    # 解析 Windows tasklist 输出
                    for line in exec_result["stdout"].strip().split("\n"):
                        if line:
                            try:
                                parts = [p.strip('"') for p in line.split(",")]
                                if len(parts) >= 5:
                                    process = {
                                        "name": parts[0],
                                        "pid": int(parts[1].strip()),
                                        "session_name": parts[2],
                                        "session_num": parts[3],
                                        "mem_usage": parts[4]
                                    }
                                    result["processes"].append(process)
                            except (ValueError, IndexError):
                                pass
            else:
                # Linux/macOS 使用 ps
                if pattern:
                    cmd = f'ps aux | grep -i "{pattern}" | grep -v grep'
                else:
                    cmd = "ps aux"

                exec_result = await self.aexecute_shell(cmd, shell=True)

                if exec_result["success"]:
                    # 解析 ps aux 输出
                    lines = exec_result["stdout"].strip().split("\n")
                    for line in lines[1:]:  # 跳过标题行
                        if line:
                            parts = line.split(None, 10)
                            if len(parts) >= 11:
                                process = {
                                    "user": parts[0],
                                    "pid": int(parts[1]),
                                    "cpu": parts[2],
                                    "mem": parts[3],
                                    "vsz": parts[4],
                                    "rss": parts[5],
                                    "tty": parts[6],
                                    "stat": parts[7],
                                    "start": parts[8],
                                    "time": parts[9],
                                    "command": parts[10][:100]  # 截断长命令
                                }
                                result["processes"].append(process)

            result["total_count"] = len(result["processes"])
            result["filtered_count"] = len(result["processes"])

        except Exception as e:
            result["error"] = str(e)
            result["error_type"] = type(e).__name__

        return result

    async def akill_process(self, pid: Optional[int] = None, name: Optional[str] = None, force: bool = False) -> Dict[str, Any]:
        """
        异步终止进程

        Args:
            pid: 进程ID
            name: 进程名
            force: 是否强制终止

        Returns:
            操作结果字典
        """
        result = {
            "pid": pid,
            "name": name,
            "force": force,
            "killed": False,
            "error": None
        }

        try:
            if pid is None and name is None:
                raise ValueError("必须提供 pid 或 name 参数")

            if pid is not None and name is not None:
                raise ValueError("pid 和 name 参数只能提供一个")

            if pid is not None:
                # 按 PID 终止
                if self._is_windows:
                    cmd = f"taskkill /PID {pid} {'/F' if force else ''}"
                else:
                    cmd = f"kill {'-9' if force else ''} {pid}"

                exec_result = await self.aexecute_shell(cmd, shell=True)
                result["success"] = exec_result["success"]
                result["killed"] = exec_result["success"]

            else:
                # 按名称终止
                exec_result = await self.alist_processes(name)

                if exec_result["error"]:
                    raise Exception(exec_result["error"])

                if not exec_result["processes"]:
                    raise FileNotFoundError(f"未找到匹配的进程: {name}")

                # 终止所有匹配的进程
                killed_count = 0
                for process in exec_result["processes"]:
                    proc_pid = process["pid"]
                    if self._is_windows:
                        cmd = f"taskkill /PID {proc_pid} {'/F' if force else ''}"
                    else:
                        cmd = f"kill {'-9' if force else ''} {proc_pid}"

                    kill_result = await self.aexecute_shell(cmd, shell=True)
                    if kill_result["success"]:
                        killed_count += 1

                result["success"] = killed_count > 0
                result["killed"] = killed_count
                result["total_found"] = len(exec_result["processes"])

        except Exception as e:
            result["error"] = str(e)
            result["error_type"] = type(e).__name__

        return result

    async def aget_system_info(self, info_type: Literal["os", "cpu", "memory", "disk", "network", "all"] = "all") -> Dict[str, Any]:
        """
        异步获取系统信息

        Args:
            info_type: 信息类型

        Returns:
            系统信息字典
        """
        result = {
            "info_type": info_type,
            "platform": self._platform,
            "data": {},
            "error": None
        }

        try:
            # 操作系统信息
            if info_type in ["os", "all"]:
                import platform
                result["data"]["os"] = {
                    "system": platform.system(),
                    "release": platform.release(),
                    "version": platform.version(),
                    "machine": platform.machine(),
                    "processor": platform.processor(),
                    "python_version": platform.python_version()
                }

            # CPU 信息
            if info_type in ["cpu", "all"]:
                import multiprocessing
                cpu_count = multiprocessing.cpu_count()

                if self._is_windows:
                    cmd = 'wmic cpu get Name,NumberOfCores,NumberOfLogicalProcessors /format:list'
                    exec_result = await self.aexecute_shell(cmd, shell=True)
                    cpu_info = {}
                    if exec_result["success"]:
                        for line in exec_result["stdout"].split("\n"):
                            if "=" in line:
                                key, value = line.split("=", 1)
                                cpu_info[key.strip()] = value.strip()
                else:
                    cpu_info = {}
                    if self._is_linux:
                        cmd = "cat /proc/cpuinfo | grep 'model name' | head -1"
                        exec_result = await self.aexecute_shell(cmd, shell=True)
                        if exec_result["success"] and exec_result["stdout"]:
                            cpu_info["model_name"] = exec_result["stdout"].split(":")[1].strip()
                    elif self._is_macos:
                        cmd = "sysctl -n machdep.cpu.brand_string"
                        exec_result = await self.aexecute_shell(cmd, shell=True)
                        if exec_result["success"]:
                            cpu_info["model_name"] = exec_result["stdout"].strip()

                result["data"]["cpu"] = {
                    "count": cpu_count,
                    "details": cpu_info
                }

            # 内存信息
            if info_type in ["memory", "all"]:
                if self._is_windows:
                    cmd = 'wmic OS get TotalVisibleMemorySize,FreePhysicalMemory /format:list'
                    exec_result = await self.aexecute_shell(cmd, shell=True)
                    mem_info = {}
                    if exec_result["success"]:
                        for line in exec_result["stdout"].split("\n"):
                            if "=" in line:
                                key, value = line.split("=", 1)
                                if value.strip().isdigit():
                                    mem_info[key.strip()] = int(value.strip())
                    total = mem_info.get("TotalVisibleMemorySize", 0) * 1024  # KB to Bytes
                    free = mem_info.get("FreePhysicalMemory", 0) * 1024
                else:
                    # Linux/macOS
                    if self._is_linux:
                        cmd = "free -b | grep Mem"
                        exec_result = await self.aexecute_shell(cmd, shell=True)
                        if exec_result["success"]:
                            parts = exec_result["stdout"].split()
                            total = int(parts[1])
                            free = int(parts[3])
                        else:
                            total, free = 0, 0
                    else:  # macOS
                        cmd = "vm_stat | grep 'Pages free'"
                        exec_result = await self.aexecute_shell(cmd, shell=True)
                        if exec_result["success"]:
                            free_pages = int(exec_result["stdout"].split(":")[1].strip().rstrip("."))
                            free = free_pages * 4096
                            total = 16 * 1024 * 1024 * 1024  # macOS 内存信息较复杂，给默认值
                        else:
                            total, free = 0, 0

                result["data"]["memory"] = {
                    "total_bytes": total,
                    "free_bytes": free,
                    "used_bytes": total - free,
                    "total_gb": round(total / (1024**3), 2),
                    "free_gb": round(free / (1024**3), 2),
                    "used_gb": round((total - free) / (1024**3), 2)
                }

            # 磁盘信息
            if info_type in ["disk", "all"]:
                import shutil
                disk_usage = shutil.disk_usage(os.getcwd())
                result["data"]["disk"] = {
                    "total_bytes": disk_usage.total,
                    "used_bytes": disk_usage.used,
                    "free_bytes": disk_usage.free,
                    "total_gb": round(disk_usage.total / (1024**3), 2),
                    "used_gb": round(disk_usage.used / (1024**3), 2),
                    "free_gb": round(disk_usage.free / (1024**3), 2),
                    "path": os.getcwd()
                }

            # 网络信息
            if info_type in ["network", "all"]:
                if self._is_windows:
                    cmd = 'ipconfig /all'
                    exec_result = await self.aexecute_shell(cmd, shell=True)
                    network_info = exec_result["stdout"] if exec_result["success"] else ""
                else:
                    if self._is_linux:
                        cmd = "ip addr show"
                    else:
                        cmd = "ifconfig"
                    exec_result = await self.aexecute_shell(cmd, shell=True)
                    network_info = exec_result["stdout"] if exec_result["success"] else ""

                result["data"]["network"] = {
                    "info": network_info[:1000] if network_info else "无法获取",
                    "truncated": len(network_info) > 1000 if network_info else False
                }

        except Exception as e:
            result["error"] = str(e)
            result["error_type"] = type(e).__name__

        return result

    def _has_bash(self) -> bool:
        """检查系统是否安装了 bash（主要用于 Windows）"""
        try:
            if self._is_windows:
                # Windows 下尝试查找 bash
                # 常见位置：Git Bash, WSL, Cygwin
                bash_paths = [
                    r"C:\Program Files\Git\bin\bash.exe",
                    r"C:\Program Files\Git\usr\bin\bash.exe",
                    os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\bash.exe"),
                ]

                for path in bash_paths:
                    if os.path.isfile(path):
                        return True

                # 尝试直接运行 bash 命令
                proc = subprocess.run(
                    ["bash", "--version"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    shell=True
                )
                return proc.returncode == 0
            else:
                return True  # Linux/macOS 默认有 bash

        except Exception:
            return False

    def get_tools(self) -> List[StructuredTool]:
        """返回异步工具列表，使用 LangChain 的 coroutine 参数直接支持异步函数"""
        return [
            StructuredTool.from_function(
                name="execute_shell",
                description="异步执行 Shell 命令。支持跨平台（Windows/Linux/macOS），可选择工作目录、超时时间、环境变量等参数。返回命令的退出码、标准输出、标准错误等信息。",
                args_schema=ExecuteShellInput,
                coroutine=self.aexecute_shell
            ),
            # StructuredTool.from_function(
            #     name="run_script",
            #     description="异步执行脚本文件。自动识别脚本类型（.sh/.bash/.py/.ps1/.bat/.cmd/.vbs）并调用相应的解释器。Windows 下执行 shell 脚本需要 Git Bash 或 WSL。支持传递参数和设置工作目录。",
            #     args_schema=RunScriptInput,
            #     coroutine=self.arun_script
            # ),
            # StructuredTool.from_function(
            #     name="list_processes",
            #     description="异步列出系统进程。支持按进程名模式过滤。Windows 使用 tasklist，Linux/macOS 使用 ps。返回进程列表，包含进程ID、名称、内存使用等信息。",
            #     args_schema=ListProcessesInput,
            #     coroutine=self.alist_processes
            # ),
            # StructuredTool.from_function(
            #     name="kill_process",
            #     description="异步终止进程。支持按进程ID或进程名终止。可设置强制终止标志。返回操作结果和终止的进程数量。",
            #     args_schema=KillProcessInput,
            #     coroutine=self.akill_process
            # ),
            StructuredTool.from_function(
                name="get_system_info",
                description="异步获取系统信息。支持获取操作系统、CPU、内存、磁盘、网络等信息。可指定获取特定类型或全部信息。返回详细的系统配置和状态。",
                args_schema=GetSystemInfoInput,
                coroutine=self.aget_system_info
            )
        ]
