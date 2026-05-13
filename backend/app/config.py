from functools import lru_cache
import json
from optparse import Option
import os
from pathlib import Path
import secrets
# from turtle import st
from typing import Annotated, Any, List, Literal, Optional, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, HttpUrl, PostgresDsn, computed_field, model_validator
from pydantic_core import MultiHostUrl

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic.alias_generators import to_camel


class Base(BaseModel):
    """让Python 模型能够同时“听懂”前端的 camelCase(小驼峰)和后端的 snake_case(蛇形命名)"""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class LLMConfig(Base):
    """使用的 LLM 模型配置"""
    provider: str = 'openai'  # 使用哪个提供商的模型，默认为 custom（即使用 custom 配置）
    model_name: str = 'gpt-3.5-turbo'  # 模型名称，默认为 gpt-3.5-turbo
    temperature: float = 0.1
    max_tokens: int = 8196
    tool_call_limit: int = 40
    trigger_summary_tokens: int = 20480
    keep_summary_tokens: int = 4096
    workspace: str = '~/.smarttr/workspace'


class ProviderConfig(Base):
    """LLM 服务提供商配置"""
    api_key: str = ''
    api_base: Optional[str] = None
    extra_headers: Optional[dict] = None


class ProvidersConfig(Base):
    """Configuration for LLM providers."""

    custom: ProviderConfig = Field(default_factory=ProviderConfig)  # Any OpenAI-compatible endpoint
    anthropic: ProviderConfig = Field(default_factory=ProviderConfig)
    openai: ProviderConfig = Field(default_factory=ProviderConfig)
    openrouter: ProviderConfig = Field(default_factory=ProviderConfig)
    deepseek: ProviderConfig = Field(default_factory=ProviderConfig)
    groq: ProviderConfig = Field(default_factory=ProviderConfig)
    zhipu: ProviderConfig = Field(default_factory=ProviderConfig)
    dashscope: ProviderConfig = Field(default_factory=ProviderConfig)  # 阿里云通义千问
    vllm: ProviderConfig = Field(default_factory=ProviderConfig)
    gemini: ProviderConfig = Field(default_factory=ProviderConfig)
    moonshot: ProviderConfig = Field(default_factory=ProviderConfig)
    minimax: ProviderConfig = Field(default_factory=ProviderConfig)
    aihubmix: ProviderConfig = Field(default_factory=ProviderConfig)  # AiHubMix API gateway
    siliconflow: ProviderConfig = Field(default_factory=ProviderConfig)  # SiliconFlow (硅基流动) API gateway
    volcengine: ProviderConfig = Field(default_factory=ProviderConfig)  # VolcEngine (火山引擎) API gateway
    openai_codex: ProviderConfig = Field(default_factory=ProviderConfig)  # OpenAI Codex (OAuth)
    github_copilot: ProviderConfig = Field(default_factory=ProviderConfig)  # Github Copilot (OAuth)


def parse_cors(v: Any) -> List[str] | str:
    if isinstance(v, str) and not v.startswith("["):
        return [s.strip() for s in v.split(",")]
    if isinstance(v, str | list):
        return v
    raise ValueError(v)


class WebSearchConfig(Base):
    """Web search tool configuration."""
    provider: str = 'tavily'  # 搜索引擎提供商，默认为 tavily
    api_key: Optional[str] = None  # 搜索引擎 API Key
    base_url: Optional[str] = None  # 搜索引擎 API Base URL
    max_results: int = 5  # 搜索结果的最大数量


class ToolsConfig(Base):
    web_search: WebSearchConfig = Field(default_factory=WebSearchConfig)
    extra_env: dict[str, str] = {}  # 额外提供给工具使用的环境变量值


class AgentConfig(Base):
    llm_config: LLMConfig = Field(default_factory=LLMConfig)
    providers: ProvidersConfig = Field(default_factory=ProvidersConfig)
    tools: ToolsConfig = Field(default_factory=ToolsConfig)

class Config(BaseSettings):
    agent_config: AgentConfig = Field(default_factory=AgentConfig)

    @property
    def workspace_path(self) -> Path:
        """expanduser 将~展开为系统路径，跨系统使用."""
        return Path(self.agent.workspace).expanduser()
    
    def _get_provider_config(self, provider_name: str) -> Optional[ProviderConfig]:
        """根据提供商名称获取对应的配置"""
        return getattr(self.providers, provider_name.lower(), None)
    
    def get_api_key(self, provider_name: str) -> Optional[str]:
        """获取指定提供商的 API Key"""
        provider_config = self._get_provider_config(provider_name)
        return provider_config.api_key if provider_config else None
    
    def get_api_base(self, provider_name: str) -> Optional[str]:
        """获取指定提供商的 API Base URL"""
        provider_config = self._get_provider_config(provider_name)
        return provider_config.api_base if provider_config else None

    model_config = SettingsConfigDict(
        # env_file=".env", 
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # 忽略环境变量中个空值
        extra="ignore",  # 忽略在环境变量（如：.env）中存在但未在 Settings 类中定义的字段
        )
    
    def __init__(self, _env_file: str = ".env", **values: Any):
        # 在初始化前，动态修改类配置中的 env_file
        self.__class__.model_config["env_file"] = _env_file
        super().__init__(**values)

    
    API_V1_STR: str = '/api/v1'
    FRONTEND_HOST: str = ''
    ENVIRONMENT: Literal["dev", "production"] = "dev"

    # 在 .env 中字段向 Settings 类中赋值前，进行 parse_cors 转换操作
    BACKEND_CORS_ORIGINS: Annotated[str | list, BeforeValidator(parse_cors)] = []

    @computed_field
    @property
    def all_cors(self) -> list[str]:
        return [str(s).rstrip('/') for s in self.BACKEND_CORS_ORIGINS] + [self.FRONTEND_HOST]

    PROJECT_NAME: str
    SENTRY_DSN: HttpUrl | None = None
    POSTGRES_SERVER: str
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = ""

    LOG_DIR: str
    DEBUG_ENABLED: bool = False
    LOG_ENABLED: bool = True
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = 'INFO'
    LLM_TIMEOUT: int

    HOST: str
    PORT: int

    #langsmith的标志是小写 true/false 字符串格式
    LANGCHAIN_TRACING_V2: str   
    LANGCHAIN_ENDPOINT: str
    LANGCHAIN_API_KEY: str
    LANGCHAIN_PROJECT: str

    @computed_field
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> PostgresDsn:
        sql_uri = MultiHostUrl.build(
            scheme="postgresql+psycopg",  # 使用 PostgreSQL 数据库，并通过 psycopg 驱动连接
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        )
        print(f'sql_uri: {sql_uri}')
        return sql_uri
    

    @computed_field
    @property
    def SQLALCHEMY_DATABASE_ASYNC_URI(self) -> PostgresDsn:
        sql_uri = MultiHostUrl.build(
            scheme="postgresql+asyncpg",  # 使用 PostgreSQL 数据库，并通过 psycopg 驱动连接
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        )
        print(f'async sql_uri: {sql_uri}')
        return sql_uri

    # 60 minutes * 24 hours * 8 days = 8 days
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8
    SECRET_KEY: str = secrets.token_urlsafe(32)
    
    REDIS_SERVER: str
    REDIS_PORT: int
    REDIS_MAX_CONN: int
    REDIS_MIN_CONN: int

    AGENT_CONFIG_PATH: Path = Path.home() / ".smarttr" / "agent_config.json"
    @model_validator(mode='after')
    def check_secret(self):
        # 创建配置文件
        return create_agent_config_file(self, self.AGENT_CONFIG_PATH)


def create_agent_config_file(self, config_path: Path) -> Self:
    config_path = config_path.expanduser()
    """如果配置文件不存在，则创建一个默认的配置文件"""
    if not config_path.exists():
        default_config = AgentConfig()
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(default_config.model_dump_json(indent=4), encoding='utf-8')
        print(f"Created default agent config file at {config_path}")
    else:
        try:
            data = ''
            with open(config_path, encoding="utf-8") as f:
                data = json.load(f)
                self.agent_config = AgentConfig.model_validate(data)
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Warning: Failed to load config from {config_path}: {e}")
            print("Using default configuration.")
            raise f'Failed to load config from {config_path}: {e}'
    return self


def _apply_langchain_env(config: Config):
    os.environ.update({
        "LANGCHAIN_TRACING_V2": config.LANGCHAIN_TRACING_V2,
        "LANGCHAIN_ENDPOINT": config.LANGCHAIN_ENDPOINT,
        "LANGCHAIN_API_KEY": config.LANGCHAIN_API_KEY,
        "LANGCHAIN_PROJECT": config.LANGCHAIN_PROJECT
    })

    print(f'get env: {os.environ.get('LANGCHAIN_TRACING_V2')}, \
          {os.environ.get('LANGCHAIN_ENDPOINT')}, \
          {os.environ.get('LANGCHAIN_API_KEY')}, \
          {os.environ.get('LANGCHAIN_PROJECT')}')


def _apply_to_environ(config: ToolsConfig) -> None:
    """将 extra_env 中的所有键值对注入到系统环境变量中"""
    if not config.extra_env:
        return
        
    for key, value in config.extra_env.items():
        # 环境变量强制要求是字符串，所以这里做一个转换
        os.environ[key] = str(value)
        
    print(f"✅ 已成功注入 {len(config.extra_env)} 个环境变量。")


@lru_cache(maxsize=1)
def load_config(reload: bool=False, _env_file: str = ".env") -> Config:
    config = Config(_env_file=_env_file)
    _apply_langchain_env(config)
    
    if reload:
        absolute_path = config.AGENT_CONFIG_PATH.expanduser().resolve()
        print(f'Initializing agent config at: {absolute_path}')
        if absolute_path.exists():
            try:
                old_agent_config = config.agent_config
                absolute_path.unlink()  # 删除现有配置文件
                print(f"Deleted existing agent config file at {absolute_path}")
                new_agent_config = AgentConfig.model_validate(old_agent_config.model_dump())  # 重新验证并恢复配置
                config.agent_config = new_agent_config
                absolute_path.write_text(new_agent_config.model_dump_json(indent=4), encoding='utf-8')
                print(f"Created default agent config file at {absolute_path}")
            except Exception as e:
                print(f"Error reloading agent config: {e}")
        else:
            print("No existing agent config file found. A new one will be created on first load.")
    
    _apply_to_environ(config.agent_config.tools)

    return config