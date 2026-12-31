from pydantic import SecretStr
from pydantic_settings import BaseSettings, DotEnvSettingsSource, PydanticBaseSettingsSource, SettingsConfigDict

from app.core.dependencies import PROJECT_DIR


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", hide_input_in_errors=True)
    service_api_key: SecretStr = SecretStr("")
    manager_password: SecretStr = SecretStr("")
    upstage_api_key: SecretStr | None = None

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        env_file = next(
            (directory / ".env" for directory in (PROJECT_DIR, *PROJECT_DIR.parents) if (directory / ".env").is_file()),
            None,
        )
        dotenv = DotEnvSettingsSource(settings_cls, env_file=env_file, env_file_encoding="utf-8")
        return init_settings, env_settings, dotenv, file_secret_settings


def load_settings() -> Settings:
    settings = Settings()
    if (
        not settings.service_api_key.get_secret_value().strip()
        or not settings.manager_password.get_secret_value().strip()
    ):
        raise ValueError("SERVICE_API_KEY와 MANAGER_PASSWORD가 필요합니다.")
    return settings
