"""
FileToolkit 异步版本
使用 aiofiles 实现异步文件操作
"""
import os
import shutil
from pathlib import Path
from typing import List, Optional, Literal
import asyncio
import aiofiles
from pydantic import BaseModel, Field, field_validator
from langchain_core.tools import BaseToolkit, StructuredTool


class ReadFileInput(BaseModel):
    """读取文件内容"""
    file_path: str = Field(..., description="要读取的文件路径，支持相对路径和绝对路径")
    encoding: str = Field("utf-8", description="文件编码格式，默认utf-8")
    start_line: int = Field(1, ge=1, description="起始行号，从1开始，默认1")
    end_line: int = Field(-1, description="结束行号，-1表示读到文件末尾，默认-1")
    
    @field_validator('end_line')
    @classmethod
    def validate_end_line(cls, v, info):
        """验证结束行号必须大于等于起始行号"""
        if v != -1 and info.data.get('start_line', 1) > v:
            raise ValueError("end_line必须大于或等于start_line")
        return v


class WriteFileInput(BaseModel):
    """写入文件内容"""
    file_path: str = Field(..., description="要写入的文件路径，支持相对路径和绝对路径")
    content: str = Field(..., description="要写入的内容")
    mode: str = Field("w", description="写入模式：'w'覆盖写入，'a'追加写入，'x'独占创建")
    encoding: str = Field("utf-8", description="文件编码格式，默认utf-8")
    
    @field_validator('mode')
    @classmethod
    def validate_mode(cls, v):
        """验证写入模式是否合法"""
        if v not in ['w', 'a', 'x']:
            raise ValueError("mode必须是'w'、'a'或'x'")
        return v


class ModifyFileInput(BaseModel):
    """修改文件内容"""
    file_path: str = Field(..., description="要修改的文件路径")
    old_text: str = Field(..., min_length=1, description="要被替换的旧文本")
    new_text: str = Field("", description="新文本，如果为空则表示删除旧文本")
    encoding: str = Field("utf-8", description="文件编码格式")
    occurrence: int = Field(0, ge=0, description="替换次数：0表示替换所有，正整数表示替换前n次")


class ListFilesInput(BaseModel):
    """列出目录文件"""
    directory: str = Field(..., description="要列出的目录路径")
    recursive: bool = Field(False, description="是否递归列出子目录中的文件")
    pattern: Optional[str] = Field(None, description="文件名匹配模式，如'*.txt'、'*.py'")
    show_hidden: bool = Field(False, description="是否显示隐藏文件（以.开头的文件）")
    file_type: Literal["all", "file", "dir"] = Field("all", description="文件类型过滤")


class AsyncFileToolkit(BaseToolkit):
    """异步文件操作工具包，提供读取、写入、修改和列出文件的功能"""
    
    name: str = "异步文件操作工具包"
    description: str = "提供异步文件读取、写入、修改和目录列表功能，支持异常处理和详细反馈"
    
    def _validate_path(self, path: str, must_exist: bool = False, is_file: Optional[bool] = None) -> dict:
        """
        验证路径的有效性（同步方法，因为 Path 操作不需要异步）
        
        Args:
            path: 路径字符串
            must_exist: 路径是否必须存在
            is_file: 是否必须为文件（None表示不限制）
        
        Returns:
            dict: 成功时返回 {"success": True, "path": Path对象}
                  失败时返回 {"success": False, "error_type": "...", "message": "..."}
        """
        try:
            path_obj = Path(path).resolve()
        except Exception as e:
            return {
                "success": False,
                "error_type": "PATH_RESOLUTION_ERROR",
                "message": f"路径解析失败: {path}",
                "original_error": str(e)
            }
        
        # 安全检查：防止路径遍历攻击
        # 检查原始路径是否包含 ".." 或相对路径遍历
        original_path = Path(path)
        if ".." in original_path.parts or (not original_path.is_absolute() and ".." in str(path)):
            return {
                "success": False,
                "error_type": "PATH_TRAVERSAL_ERROR",
                "message": f"非法路径: 包含上级目录引用（../），存在安全风险"
            }
        
        if must_exist and not path_obj.exists():
            return {
                "success": False,
                "error_type": "PATH_NOT_FOUND_ERROR",
                "message": f"路径不存在: {path_obj}"
            }
        
        if is_file is not None and path_obj.exists():
            if is_file and not path_obj.is_file():
                return {
                    "success": False,
                    "error_type": "NOT_A_FILE_ERROR",
                    "message": f"路径不是文件: {path_obj}"
                }
            elif not is_file and not path_obj.is_dir():
                return {
                    "success": False,
                    "error_type": "NOT_A_DIRECTORY_ERROR",
                    "message": f"路径不是目录: {path_obj}"
                }
        
        return {"success": True, "path": path_obj}
    
    async def _ensure_directory_exists(self, file_path: Path) -> dict:
        """
        异步确保文件所在目录存在
        
        Returns:
            dict: 成功时返回 {"success": True}
                  失败时返回 {"success": False, "error_type": "...", "message": "..."}
        """
        parent_dir = file_path.parent
        if not parent_dir.exists():
            try:
                # 在事件循环中运行同步的 mkdir 操作
                await asyncio.to_thread(parent_dir.mkdir, parents=True, exist_ok=True)
            except Exception as e:
                return {
                    "success": False,
                    "error_type": "DIRECTORY_CREATION_ERROR",
                    "message": f"无法创建目录: {parent_dir}",
                    "original_error": str(e)
                }
        return {"success": True}
    
    async def read_file(self, file_path: str, encoding: str = "utf-8", 
                        start_line: int = 1, end_line: int = -1) -> dict:
        """
        异步读取文件内容，支持按行范围读取
        
        Args:
            file_path: 文件路径
            encoding: 文件编码
            start_line: 起始行号（从1开始）
            end_line: 结束行号（-1表示到末尾）
        
        Returns:
            dict: 包含文件内容、行数和状态信息的字典，失败时返回错误信息
        """
        # 验证路径
        validation_result = self._validate_path(file_path, must_exist=True, is_file=True)
        if not validation_result["success"]:
            return validation_result
        
        path_obj = validation_result["path"]
        
        result = {
            "file_path": str(path_obj),
            "encoding": encoding,
            "start_line": start_line,
            "end_line": end_line,
            "success": False
        }
        
        try:
            # 异步获取文件状态
            stat = await asyncio.to_thread(path_obj.stat)
            result["file_size"] = stat.st_size
            
            # 尝试异步读取文件
            try:
                async with aiofiles.open(path_obj, 'r', encoding=encoding) as f:
                    lines = []
                    async for line in f:
                        lines.append(line)
                    total_lines = len(lines)
                    
                    # 处理行号范围
                    actual_start = max(1, start_line) - 1
                    actual_end = min(total_lines, end_line) if end_line != -1 else total_lines
                    
                    if actual_start >= total_lines:
                        result.update({
                            "error_type": "INVALID_LINE_RANGE_ERROR",
                            "message": f"起始行号超出文件行数: 文件共{total_lines}行，请求从第{start_line}行开始"
                        })
                        return result
                    
                    selected_lines = lines[actual_start:actual_end]
                    content = ''.join(selected_lines)
                    
                    result.update({
                        "content": content,
                        "total_lines": total_lines,
                        "read_lines": len(selected_lines),
                        "line_range": (start_line, end_line if end_line != -1 else total_lines),
                        "success": True
                    })
                    return result
                    
            except UnicodeDecodeError as e:
                # UTF-8 解码失败，尝试其他编码
                # 1. utf-8-sig 最优先：带 BOM 的 UTF-8 是最常见的"UTF-8 解码失败"原因
                # 2. chardet 自动检测（仅读前 8KB，避免大文件 OOM）
                # 3. 常见中文编码兜底
                # 注意：latin-1 不加入候选，因为它永远不会解码失败，会导致乱码
                
                # chardet 自动检测编码（仅读取前 8KB）
                detected_encoding = None
                try:
                    import chardet
                    raw_bytes = await asyncio.to_thread(lambda: path_obj.read_bytes()[:8192])
                    detect_result = chardet.detect(raw_bytes)
                    if detect_result and detect_result.get('confidence', 0) > 0.7:
                        detected_encoding = detect_result['encoding']
                except ImportError:
                    pass  # chardet 未安装，跳过自动检测
                
                # 构建候选编码列表
                common_encodings = ['utf-8-sig']  # BOM-UTF8 最优先
                # chardet 检测结果：排除已失败的 utf-8 和不可靠的 latin-1/ascii
                if detected_encoding and detected_encoding.lower() not in ('utf-8', 'ascii', 'latin-1', 'iso-8859-1'):
                    common_encodings.append(detected_encoding)
                # 常见中文编码兜底
                common_encodings.extend(['gbk', 'gb2312', 'gb18030', 'big5'])
                
                for enc in common_encodings:
                    try:
                        async with aiofiles.open(path_obj, 'r', encoding=enc) as f:
                            content = await f.read()
                        result.update({
                            "content": content,
                            "encoding_detected": enc,
                            "encoding_warning": f"使用检测到的编码{enc}替代指定编码{encoding}",
                            "success": True
                        })
                        return result
                    except (UnicodeDecodeError, UnicodeError):
                        continue
                
                # 所有编码都失败
                result.update({
                    "error_type": "ENCODING_ERROR",
                    "message": f"无法用指定编码或常见编码读取文件: {encoding}",
                    "suggested_encodings": common_encodings
                })
                return result
                
        except FileNotFoundError:
            result.update({
                "error_type": "FILE_NOT_FOUND_ERROR",
                "message": f"文件不存在: {path_obj}"
            })
        except PermissionError:
            result.update({
                "error_type": "PERMISSION_ERROR",
                "message": f"无权限读取文件: {path_obj}"
            })
        except Exception as e:
            result.update({
                "error_type": "UNKNOWN_READ_ERROR",
                "message": f"读取文件时发生未知错误: {path_obj}",
                "original_error": str(e)
            })
        
        return result
    
    async def write_file(self, file_path: str, content: str, mode: str = "w", 
                         encoding: str = "utf-8") -> dict:
        """
        异步写入文件内容
        
        Args:
            file_path: 文件路径
            content: 要写入的内容
            mode: 写入模式（'w'覆盖、'a'追加、'x'独占创建）
            encoding: 文件编码
        
        Returns:
            dict: 写入结果的详细信息，失败时返回错误信息
        """
        # 验证路径
        validation_result = self._validate_path(file_path, must_exist=False)
        if not validation_result["success"]:
            return validation_result
        
        path_obj = validation_result["path"]
        
        result = {
            "file_path": str(path_obj),
            "mode": mode,
            "encoding": encoding,
            "content_length": len(content),
            "success": False
        }
        
        # 对于'x'模式，文件必须不存在
        if mode == 'x' and path_obj.exists():
            result.update({
                "error_type": "FILE_EXISTS_ERROR",
                "message": f"文件已存在，无法使用独占创建模式: {path_obj}"
            })
            return result
        
        # 确保父目录存在
        dir_result = await self._ensure_directory_exists(path_obj)
        if not dir_result["success"]:
            result.update(dir_result)
            return result
        
        try:
            # 使用 aiofiles 异步写入
            async with aiofiles.open(path_obj, mode, encoding=encoding) as f:
                bytes_written = await f.write(content)
            
            # 异步获取文件状态
            stat = await asyncio.to_thread(path_obj.stat)
            
            result.update({
                "bytes_written": bytes_written,
                "chars_written": len(content),
                "file_size": stat.st_size,
                "success": True
            })
            return result
            
        except PermissionError:
            result.update({
                "error_type": "PERMISSION_ERROR",
                "message": f"无权限写入文件: {path_obj}"
            })
        except IsADirectoryError:
            result.update({
                "error_type": "IS_DIRECTORY_ERROR",
                "message": f"指定路径是目录而非文件: {path_obj}"
            })
        except OSError as e:
            result.update({
                "error_type": "OS_ERROR",
                "message": f"操作系统错误: {str(e)}",
                "hint": "可能是磁盘空间不足或文件系统限制"
            })
        except Exception as e:
            result.update({
                "error_type": "UNKNOWN_WRITE_ERROR",
                "message": f"写入文件时发生未知错误: {path_obj}",
                "original_error": str(e)
            })
        
        return result
    
    async def modify_file(self, file_path: str, old_text: str, new_text: str = "",
                          encoding: str = "utf-8", occurrence: int = 0) -> dict:
        """
        异步修改文件内容，用新文本替换旧文本
        
        Args:
            file_path: 文件路径
            old_text: 要被替换的文本
            new_text: 新文本（空字符串表示删除）
            encoding: 文件编码
            occurrence: 替换次数（0表示全部替换）
        
        Returns:
            dict: 修改结果的详细信息，失败时返回错误信息
        """
        # 验证路径
        validation_result = self._validate_path(file_path, must_exist=True, is_file=True)
        if not validation_result["success"]:
            return validation_result
        
        path_obj = validation_result["path"]
        
        result = {
            "file_path": str(path_obj),
            "old_text_preview": old_text[:100] + "..." if len(old_text) > 100 else old_text,
            "new_text_preview": new_text[:100] + "..." if len(new_text) > 100 else new_text,
            "occurrence": occurrence,
            "encoding": encoding,
            "success": False
        }
        
        try:
            # 异步读取文件内容
            async with aiofiles.open(path_obj, 'r', encoding=encoding) as f:
                content = await f.read()
            
            # 执行替换
            original_count = content.count(old_text)
            if original_count == 0:
                result.update({
                    "error_type": "TEXT_NOT_FOUND_ERROR",
                    "message": f"文件中未找到要替换的文本: '{old_text[:50]}{'...' if len(old_text) > 50 else ''}'"
                })
                return result
            
            if occurrence == 0:
                # 替换所有
                modified_content = content.replace(old_text, new_text)
                replaced_count = original_count
            else:
                # 替换前n次
                if occurrence > original_count:
                    result.update({
                        "error_type": "OCCURRENCE_EXCEEDS_MATCHES_ERROR",
                        "message": f"请求替换{occurrence}次，但文件中只找到{original_count}处匹配"
                    })
                    return result
                modified_content = content.replace(old_text, new_text, occurrence)
                replaced_count = occurrence
            
            # 异步写回文件
            async with aiofiles.open(path_obj, 'w', encoding=encoding) as f:
                await f.write(modified_content)
            
            result.update({
                "original_matches": original_count,
                "replaced_count": replaced_count,
                "operation": "DELETE" if new_text == "" else "REPLACE",
                "success": True
            })
            return result
            
        except UnicodeDecodeError:
            result.update({
                "error_type": "ENCODING_ERROR",
                "message": f"无法用指定编码读取文件: {encoding}",
                "hint": "尝试使用常见编码如'gbk'、'gb2312'"
            })
        except PermissionError:
            result.update({
                "error_type": "PERMISSION_ERROR",
                "message": f"无权限修改文件: {path_obj}"
            })
        except Exception as e:
            result.update({
                "error_type": "UNKNOWN_MODIFY_ERROR",
                "message": f"修改文件时发生未知错误: {path_obj}",
                "original_error": str(e)
            })
        
        return result
    
    async def aread_file(self, file_path: str, encoding: str = "utf-8", 
                        start_line: int = 1, end_line: int = -1) -> dict:
        """异步读取文件的包装方法，供外部调用"""
        return await self.read_file(file_path, encoding, start_line, end_line)
    
    async def awrite_file(self, file_path: str, content: str, mode: str = "w", 
                          encoding: str = "utf-8") -> dict:
        """异步写入文件的包装方法，供外部调用"""
        return await self.write_file(file_path, content, mode, encoding)
    
    async def amodify_file(self, file_path: str, old_text: str, new_text: str = "",
                           encoding: str = "utf-8", occurrence: int = 0) -> dict:
        """异步修改文件的包装方法，供外部调用"""
        return await self.modify_file(file_path, old_text, new_text, encoding, occurrence)
    
    def get_tools(self) -> List[StructuredTool]:
        """返回异步工具列表，使用 LangChain 的 coroutine 参数直接支持异步函数"""
        return [
            StructuredTool.from_function(
                name="read_file",
                description="异步读取文件内容，支持按行范围读取。可指定文件编码，自动检测编码失败时会尝试常见编码。返回文件内容、行数、大小等详细信息。",
                args_schema=ReadFileInput,
                validate_input=True,
                coroutine=self.aread_file  # 直接指定异步函数
            ),
            StructuredTool.from_function(
                name="write_file",
                description="异步写入内容到文件。支持覆盖模式('w')、追加模式('a')和独占创建模式('x')。会自动创建不存在的父目录。返回写入字节数、字符数等统计信息。",
                args_schema=WriteFileInput,
                validate_input=True,
                coroutine=self.awrite_file  # 直接指定异步函数
            ),
            StructuredTool.from_function(
                name="modify_file",
                description="异步修改文件内容，用新文本替换旧文本。如果new_text为空字符串则删除old_text。支持指定替换次数（0表示全部替换）。返回替换次数和操作详情。",
                args_schema=ModifyFileInput,
                validate_input=True,
                coroutine=self.amodify_file  # 直接指定异步函数
            ),

        ]
