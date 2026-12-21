from pydantic_settings import BaseSettings, SettingsConfigDict


class OracleSettings(BaseSettings):
    oracle_user: str = "AIPWMS"
    oracle_password: str = ""
    oracle_host: str = "localhost"
    oracle_port: int = 1521
    oracle_service_name: str = "freepdb1"
    oracle_pool_min: int = 1
    oracle_pool_max: int = 5
    oracle_pool_increment: int = 1

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def dsn(self) -> str:
        return (
            f"(DESCRIPTION=(ADDRESS=(PROTOCOL=TCP)"
            f"(HOST={self.oracle_host})(PORT={self.oracle_port}))"
            f"(CONNECT_DATA=(SERVICE_NAME={self.oracle_service_name})))"
        )


class LlmSettings(BaseSettings):
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    llm_provider: str = "mock"
    llm_timeout_seconds: float = 20.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
