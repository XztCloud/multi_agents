#!/usr/bin/env python3
"""
SkillLoader - 技能信息加载器

支持渐进式披露技能信息，生成系统提示词友好的结构化输出
支持 SKILL.md 的 YAML frontmatter 元信息解析
"""

import os
import json
import shutil
import re
from pathlib import Path
from typing import Dict, List, Optional, Any, Literal
from dataclasses import dataclass


@dataclass
class SkillInfo:
    """技能信息数据类"""
    name: str
    description: str
    path: str
    available: bool = False
    version: str = "1.0.0"
    author: str = ""
    tags: List[str] = None
    dependencies: List[str] = None
    capabilities: List[str] = None
    examples: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.dependencies is None:
            self.dependencies = []
        if self.capabilities is None:
            self.capabilities = []
        if self.examples is None:
            self.examples = []
        if self.metadata is None:
            self.metadata = {}


class SkillLoader:
    """技能加载器 - 支持渐进式披露和多格式输出"""
    
    def __init__(self, base_path: str = "./skills"):
        """
        初始化技能加载器
        
        Args:
            base_path: 技能目录的基准路径
        """
        self.base_path = Path(base_path).resolve()
        self.skills: Dict[str, SkillInfo] = {}
        self._skills_loaded = False
    
    def discover_skills(self) -> List[str]:
        """
        发现指定路径下的所有技能
        
        Returns:
            技能名称列表
        """
        if not self.base_path.exists():
            return []
        
        skill_names = []
        for item in self.base_path.iterdir():
            if item.is_dir() and not item.name.startswith('.'):
                skill_names.append(item.name)
        
        return sorted(skill_names)
    
    def check_availability(self, requires: Dict[str, Any]) -> bool:
        """
        检查技能的可用性
        
        Args:
            requires: requires 字典，包含 env 和 bins
        
        Returns:
            bool: 技能是否可用
        """
        if not requires:
            return True
        
        # 检查环境变量
        for env_var in requires.get("env", []):
            if not os.environ.get(env_var):
                return False
        
        # 检查可执行文件
        for bin_name in requires.get("bins", []):
            if not shutil.which(bin_name):
                return False
        
        return True
    
    def parse_yaml_frontmatter(self, content: str) -> Dict[str, Any]:
        """
        解析 SKILL.md 的 YAML frontmatter
        
        Args:
            content: SKILL.md 文件内容
        
        Returns:
            解析后的元数据字典，包含 name, description, metadata
        """
        metadata = {
            "name": "",
            "description": "",
            "metadata": {}
        }
        
        # 查找所有的 ---
        lines = content.split('\n')
        frontmatter_start = -1
        frontmatter_end = -1
        
        # 查找第一对 ---
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped == '---':
                if frontmatter_start == -1:
                    frontmatter_start = i
                else:
                    frontmatter_end = i
                    break
        
        # 如果没有找到有效的 frontmatter
        if frontmatter_start == -1 or frontmatter_end == -1:
            return metadata
        
        # 提取 frontmatter 内容
        frontmatter_lines = lines[frontmatter_start+1:frontmatter_end]
        frontmatter_content = '\n'.join(frontmatter_lines)
        
        # 如果 frontmatter 为空，返回默认值
        if not frontmatter_content.strip():
            return metadata
        
        # 逐行解析 key: value
        in_metadata_section = False
        metadata_lines = []
        
        for line in frontmatter_content.split('\n'):
            stripped = line.strip()
            
            # 检测到 metadata: 开始
            if stripped.startswith('metadata:'):
                in_metadata_section = True
                # 提取 metadata: 后面的内容
                if len(stripped) > len('metadata:'):
                    metadata_lines.append(stripped[len('metadata:'):].strip())
                continue
            
            # 在 metadata 段落内
            if in_metadata_section:
                metadata_lines.append(line)
                continue
            
            # 解析普通 key: value
            if ':' in line:
                # 找到第一个冒号
                colon_idx = line.index(':')
                key = line[:colon_idx].strip()
                value = line[colon_idx+1:].strip()
                
                if key == 'name':
                    metadata['name'] = value
                elif key == 'description':
                    metadata['description'] = value
        
        # 解析 metadata 字段（多行 JSON）
        if metadata_lines:
            metadata_content = '\n'.join(metadata_lines).strip()
            if metadata_content:
                try:
                    metadata['metadata'] = json.loads(metadata_content)
                except:
                    # 如果 JSON 解析失败，尝试清理后重新解析
                    cleaned = re.sub(r'\s+', ' ', metadata_content)
                    try:
                        metadata['metadata'] = json.loads(cleaned)
                    except:
                        # JSON 解析完全失败，保持空字典
                        pass
        
        return metadata
    
    def extract_fallback_info(self, content: str) -> Dict[str, str]:
        """
        从 SKILL.md 内容中提取 fallback 信息
        
        当 YAML frontmatter 缺失或解析失败时，尝试从文档内容中提取信息
        
        Args:
            content: SKILL.md 文件内容
        
        Returns:
            包含 name 和 description 的字典
        """
        info = {"name": "", "description": ""}
        
        lines = content.split('\n')
        
        # 第一行可能是标题
        if lines:
            first_line = lines[0].strip()
            # 移除 # 标记
            if first_line.startswith('#'):
                info["name"] = first_line.lstrip('#').strip()
            else:
                # 如果不是标题，第一行可能是描述
                info["description"] = first_line
        
        # 查找第一个段落作为描述
        paragraph_started = False
        description_parts = []
        
        for line in lines[1:]:
            stripped = line.strip()
            
            # 跳过空行
            if not stripped:
                if paragraph_started:
                    break  # 段落结束
                continue
            
            # 遇到标题（##），停止提取描述
            if stripped.startswith('##'):
                if paragraph_started:
                    break
                continue
            
            # 跳过列表项
            if stripped.startswith('-') or stripped.startswith('*'):
                if paragraph_started:
                    break
                continue
            
            # 提取普通段落文本
            paragraph_started = True
            description_parts.append(stripped)
        
        if description_parts:
            info["description"] = ' '.join(description_parts)
        
        return info
    
    def load_skill(self, skill_name: str, lazy: bool = True) -> Optional[SkillInfo]:
        """
        加载单个技能信息
        
        Args:
            skill_name: 技能名称
            lazy: 是否延迟加载（仅加载元数据）
        
        Returns:
            SkillInfo 对象，加载失败返回 None
        """
        skill_path = self.base_path / skill_name
        
        if not skill_path.exists():
            return None
        
        # 优先加载 SKILL.md（支持 YAML frontmatter）
        skill_md = skill_path / "SKILL.md"
        if skill_md.exists():
            return self._load_from_skill_md(skill_name, skill_path, skill_md)
        
        # 其次加载 metadata.json
        metadata_json = skill_path / "metadata.json"
        if metadata_json.exists():
            return self._load_from_metadata_json(skill_name, skill_path, metadata_json)
        
        # 最后生成基础信息
        return SkillInfo(
            name=skill_name,
            description=f"技能目录: {skill_name}",
            path=str(skill_path),
            available=True
        )
    
    def _load_from_skill_md(self, skill_name: str, skill_path: Path, md_file: Path) -> SkillInfo:
        """从 SKILL.md 加载技能信息（支持 YAML frontmatter）"""
        content = md_file.read_text(encoding='utf-8')
        
        # 解析 YAML frontmatter
        frontmatter = self.parse_yaml_frontmatter(content)
        
        # 提取基本信息
        name = frontmatter.get('name', '')
        description = frontmatter.get('description', '')
        metadata_dict = frontmatter.get('metadata', {})
        
        # 如果 YAML frontmatter 中没有 name 或 description，使用 fallback
        if not name or not description:
            fallback_info = self.extract_fallback_info(content)
            if not name:
                name = fallback_info.get('name', '')
                # 如果仍然为空，使用目录名
                if not name:
                    name = skill_name
            if not description:
                description = fallback_info.get('description', '')
                # 如果仍然为空，使用默认描述
                if not description:
                    description = f"技能: {name}"
        
        # 检查可用性
        requires = metadata_dict.get('requires', {})
        available = self.check_availability(requires)
        
        # 提取其他元数据
        version = "1.0.0"
        author = ""
        tags = []
        capabilities = []
        examples = []
        
        # 从 openclaw 或其他嵌套字段提取信息
        if 'openclaw' in metadata_dict:
            openclaw_meta = metadata_dict['openclaw']
            if 'install' in openclaw_meta:
                # 可以从 install 字段提取依赖信息
                pass
        
        # 从文档内容提取示例（Usage/Example 部分）
        lines = content.split('\n')
        in_example_section = False
        for line in lines:
            lower_line = line.lower()
            if 'usage' in lower_line or 'example' in lower_line or '示例' in lower_line:
                in_example_section = True
                continue
            if in_example_section and line.strip().startswith('```'):
                break
            if in_example_section and line.strip().startswith('-'):
                examples.append(line.strip().lstrip('-').strip())
            elif in_example_section and line.strip().startswith('*'):
                examples.append(line.strip().lstrip('*').strip())
        
        return SkillInfo(
            name=name,
            description=description,
            path=str(md_file),
            available=available,
            version=version,
            author=author,
            tags=tags,
            dependencies=[],
            capabilities=capabilities,
            examples=examples,
            metadata=metadata_dict
        )
    
    def _load_from_metadata_json(self, skill_name: str, skill_path: Path, json_file: Path) -> SkillInfo:
        """从 metadata.json 加载技能信息"""
        data = json.loads(json_file.read_text(encoding='utf-8'))
        
        # 检查可用性
        requires = data.get('requires', {})
        available = self.check_availability(requires)
        
        return SkillInfo(
            name=skill_name,
            description=data.get("description", ""),
            path=str(json_file),
            available=available,
            version=data.get("version", "1.0.0"),
            author=data.get("author", ""),
            tags=data.get("tags", []),
            dependencies=data.get("dependencies", []),
            capabilities=data.get("capabilities", []),
            examples=data.get("examples", []),
            metadata=data
        )
    
    def load_all_skills(self, lazy: bool = True) -> Dict[str, SkillInfo]:
        """
        加载所有技能
        
        Args:
            lazy: 是否延迟加载
        
        Returns:
            技能名称到 SkillInfo 的映射
        """
        if self._skills_loaded and lazy:
            return self.skills
        
        skill_names = self.discover_skills()
        
        for name in skill_names:
            skill_info = self.load_skill(name, lazy=lazy)
            if skill_info:
                self.skills[name] = skill_info
        
        self._skills_loaded = True
        return self.skills
    
    def get_skill_info(self, skill_name: str) -> Optional[SkillInfo]:
        """
        获取指定技能的信息
        
        Args:
            skill_name: 技能名称
        
        Returns:
            SkillInfo 对象，不存在返回 None
        """
        if not self._skills_loaded:
            self.load_all_skills()
        
        return self.skills.get(skill_name)
    
    def search_skills(self, keyword: str, field: str = "all") -> List[SkillInfo]:
        """
        搜索技能
        
        Args:
            keyword: 搜索关键词
            field: 搜索字段 (name/description/tags/capabilities/all)
        
        Returns:
            匹配的技能列表
        """
        if not self._skills_loaded:
            self.load_all_skills()
        
        results = []
        keyword = keyword.lower()
        
        for skill_info in self.skills.values():
            if field == "all" or field == "name":
                if keyword in skill_info.name.lower():
                    results.append(skill_info)
                    continue
            
            if field == "all" or field == "description":
                if keyword in skill_info.description.lower():
                    results.append(skill_info)
                    continue
            
            if field == "all" or field == "tags":
                if any(keyword in tag.lower() for tag in skill_info.tags):
                    results.append(skill_info)
                    continue
            
            if field == "all" or field == "capabilities":
                if any(keyword in cap.lower() for cap in skill_info.capabilities):
                    results.append(skill_info)
                    continue
        
        return results
    
    def get_available_skills(self) -> List[SkillInfo]:
        """
        获取所有可用的技能
        
        Returns:
            可用技能列表
        """
        if not self._skills_loaded:
            self.load_all_skills()
        
        return [skill for skill in self.skills.values() if skill.available]
    
    def get_unavailable_skills(self) -> List[SkillInfo]:
        """
        获取所有不可用的技能
        
        Returns:
            不可用技能列表
        """
        if not self._skills_loaded:
            self.load_all_skills()
        
        return [skill for skill in self.skills.values() if not skill.available]
    
    # ===== 渐进式披露 =====
    
    def get_basic_info(self, skill_name: str) -> Optional[Dict[str, Any]]:
        """
        获取基础信息（第一层披露）
        仅包含 name、description、path、available
        
        Args:
            skill_name: 技能名称
        
        Returns:
            基础信息字典
        """
        skill_info = self.get_skill_info(skill_name)
        if not skill_info:
            return None
        
        return {
            "name": skill_info.name,
            "description": skill_info.description,
            "path": skill_info.path,
            "available": skill_info.available
        }
    
    def get_detailed_info(self, skill_name: str) -> Optional[Dict[str, Any]]:
        """
        获取详细信息（第二层披露）
        包含基础信息 + version、author、tags
        
        Args:
            skill_name: 技能名称
        
        Returns:
            详细信息字典
        """
        skill_info = self.get_skill_info(skill_name)
        if not skill_info:
            return None
        
        basic = self.get_basic_info(skill_name)
        basic.update({
            "version": skill_info.version,
            "author": skill_info.author,
            "tags": skill_info.tags
        })
        
        return basic
    
    def get_full_info(self, skill_name: str) -> Optional[Dict[str, Any]]:
        """
        获取完整信息（第三层披露）
        包含所有信息
        
        Args:
            skill_name: 技能名称
        
        Returns:
            完整信息字典
        """
        skill_info = self.get_skill_info(skill_name)
        if not skill_info:
            return None
        
        detailed = self.get_detailed_info(skill_name)
        detailed.update({
            "dependencies": skill_info.dependencies,
            "capabilities": skill_info.capabilities,
            "examples": skill_info.examples,
            "metadata": skill_info.metadata
        })
        
        return detailed
    
    # ===== 系统提示词生成 =====
    
    def to_system_prompt(
        self,
        skills: Optional[List[str]] = None,
        format: Literal["markdown", "json", "xml"] = "markdown",
        disclosure_level: Literal["basic", "detailed", "full"] = "basic",
        filter_available: bool = True
    ) -> str:
        """
        生成系统提示词
        
        Args:
            skills: 要包含的技能列表，None 表示所有技能
            format: 输出格式 (markdown/json/xml)
            disclosure_level: 披露级别 (basic/detailed/full)
            filter_available: 是否仅包含可用技能
        
        Returns:
            系统提示词字符串
        """
        if skills is None:
            skills = list(self.skills.keys()) if self._skills_loaded else self.discover_skills()
        
        # 获取技能信息
        skill_infos = []
        for skill_name in skills:
            skill_info = self.get_skill_info(skill_name)
            
            # 过滤不可用技能
            if filter_available and not skill_info.available:
                continue
            
            if disclosure_level == "basic":
                info = self.get_basic_info(skill_name)
            elif disclosure_level == "detailed":
                info = self.get_detailed_info(skill_name)
            else:
                info = self.get_full_info(skill_name)
            
            if info:
                skill_infos.append(info)
        
        # 根据格式生成
        if format == "markdown":
            return self._to_markdown(skill_infos, disclosure_level)
        elif format == "json":
            return self._to_json(skill_infos, disclosure_level)
        elif format == "xml":
            return self._to_xml(skill_infos, disclosure_level)
        else:
            raise ValueError(f"不支持的格式: {format}")
    
    def _to_markdown(self, skills: List[Dict[str, Any]], level: str) -> str:
        """生成 Markdown 格式的系统提示词"""
        lines = [""]
        
        for skill in skills:
            available_status = "✓ 可用" if skill['available'] else "✗ 不可用"
            lines.append(f"## {skill['name']}")
            lines.append(f"**描述**: {skill['description']}")
            lines.append(f"**路径**: {skill['path']}")
            lines.append(f"**状态**: {available_status}")
            
            if level != "basic":
                lines.append(f"**版本**: {skill['version']}")
                if skill.get('tags'):
                    lines.append(f"**标签**: {', '.join(skill['tags'])}")
            
            if level == "full":
                if skill.get('capabilities'):
                    lines.append(f"**能力**: {', '.join(skill['capabilities'])}")
                if skill.get('examples'):
                    lines.append("**示例**:")
                    for ex in skill['examples'][:3]:  # 最多显示3个示例
                        lines.append(f"  - {ex}")
                if skill.get('metadata'):
                    lines.append("**元数据**:")
                    lines.append(f"  ```json")
                    lines.append(f"  {json.dumps(skill['metadata'], ensure_ascii=False, indent=2)}")
                    lines.append(f"  ```")
            
            lines.append("")  # 空行
        
        return "\n".join(lines)
    
    def _to_json(self, skills: List[Dict[str, Any]], level: str) -> str:
        """生成 JSON 格式的系统提示词"""
        return json.dumps({
            "disclosure_level": level,
            "filter_available": True,
            "total_skills": len(skills),
            "skills": skills
        }, ensure_ascii=False, indent=2)
    
    def _to_xml(self, skills: List[Dict[str, Any]], level: str) -> str:
        """生成 XML 格式的系统提示词"""
        lines = ['<?xml version="1.0" encoding="UTF-8"?>']
        lines.append(f'<skills disclosure_level="{level}" total="{len(skills)}">')
        
        for skill in skills:
            available_str = "true" if skill['available'] else "false"
            lines.append(f'  <skill name="{skill["name"]}" available="{available_str}">')
            lines.append(f'    <description>{skill["description"]}</description>')
            lines.append(f'    <path>{skill["path"]}</path>')
            
            if level != "basic":
                lines.append(f'    <version>{skill["version"]}</version>')
                if skill.get('tags'):
                    tags_str = ' '.join(skill['tags'])
                    lines.append(f'    <tags>{tags_str}</tags>')
            
            if level == "full":
                if skill.get('capabilities'):
                    caps_str = ' '.join(skill['capabilities'])
                    lines.append(f'    <capabilities>{caps_str}</capabilities>')
                if skill.get('examples'):
                    lines.append('    <examples>')
                    for ex in skill['examples'][:3]:
                        lines.append(f'      <example>{ex}</example>')
                    lines.append('    </examples>')
                if skill.get('metadata'):
                    lines.append('    <metadata>')
                    lines.append(f'      {json.dumps(skill["metadata"], ensure_ascii=False)}')
                    lines.append('    </metadata>')
            
            lines.append('  </skill>')
        
        lines.append('</skills>')
        
        return "\n".join(lines)
    
    # ===== 统计信息 =====
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取技能统计信息
        
        Returns:
            统计信息字典
        """
        if not self._skills_loaded:
            self.load_all_skills()
        
        total = len(self.skills)
        available_count = len(self.get_available_skills())
        unavailable_count = len(self.get_unavailable_skills())
        
        # 按标签统计
        tag_counts = {}
        for skill in self.skills.values():
            for tag in skill.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        # 按能力统计
        capability_counts = {}
        for skill in self.skills.values():
            for cap in skill.capabilities:
                capability_counts[cap] = capability_counts.get(cap, 0) + 1
        
        return {
            "total_skills": total,
            "available_skills": available_count,
            "unavailable_skills": unavailable_count,
            "tags_distribution": tag_counts,
            "capabilities_distribution": capability_counts,
            "base_path": str(self.base_path)
        }


# ===== 便捷函数 =====

def create_skill_loader(base_path: str = "./skills") -> SkillLoader:
    """
    创建技能加载器实例
    
    Args:
        base_path: 技能目录路径
    
    Returns:
        SkillLoader 实例
    """
    return SkillLoader(base_path)


def load_skills_to_system_prompt(
    base_path: str = "./skills",
    skills: Optional[List[str]] = None,
    format: Literal["markdown", "json", "xml"] = "markdown",
    disclosure_level: Literal["basic", "detailed", "full"] = "basic",
    filter_available: bool = False
) -> str:
    """
    一键加载技能并生成系统提示词
    
    Args:
        base_path: 技能目录路径
        skills: 要包含的技能列表
        format: 输出格式
        disclosure_level: 披露级别
        filter_available: 是否仅包含可用技能
    
    Returns:
        系统提示词字符串
    """
    loader = SkillLoader(base_path)
    return loader.to_system_prompt(skills, format, disclosure_level, filter_available)
