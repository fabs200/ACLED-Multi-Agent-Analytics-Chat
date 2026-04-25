from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
    )

    # ACLED credentials
    acled_email: str = ""
    acled_password: str = ""
    acled_token_url: str = "https://acleddata.com/oauth/token"
    acled_base_url: str = "https://acleddata.com/api/acled/read"

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Logging
    log_level: str = "INFO"


settings = Settings()
