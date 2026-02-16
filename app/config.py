from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_base_url: str | None = Field(None, alias="OPENAI_BASE_URL")

    openai_api_key: str = Field(..., alias="OPENAI_API_KEY")
    openai_model: str = Field("gpt-5.2", alias="OPENAI_MODEL")
    openai_temperature: float = Field(0.2, alias="OPENAI_TEMPERATURE")
    openai_max_output_tokens: int = Field(400, alias="OPENAI_MAX_OUTPUT_TOKENS")

    enable_llm_judge: bool = Field(False, alias="ENABLE_LLM_JUDGE")
    judge_model: str = Field("gpt-5.2", alias="JUDGE_MODEL")

    rate_limit_per_minute: int = Field(30, alias="RATE_LIMIT_PER_MINUTE")

    audit_log_path: str = Field("./audit.jsonl", alias="AUDIT_LOG_PATH")

settings = Settings()
