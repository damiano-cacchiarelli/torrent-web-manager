import os
import re
from enum import Enum
from pathlib import Path
from urllib.parse import urlsplit

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator, model_validator

load_dotenv()


class TorrentClientType(str, Enum):
    QBITTORRENT = "QBITTORRENT"


class TorrentInstanceConf(BaseModel):
    name: str = Field(min_length=1)
    type: TorrentClientType
    host: str
    port: int = Field(default=8080, ge=1, le=65535)
    username: str = Field(min_length=1)
    password: SecretStr
    timeout: int = Field(default=30, ge=1, le=300)

    @field_validator("name", "username")
    @classmethod
    def trim_name(cls, value):
        if not value.strip():
            raise ValueError("Required value")
        return value.strip()

    @field_validator("host")
    @classmethod
    def validate_host(cls, value):
        value = value.strip().rstrip("/")
        if "://" not in value:
            value = "http://" + value
        parts = urlsplit(value)
        if (parts.scheme not in {"http", "https"} or not parts.hostname or parts.username is not None
                or parts.password is not None or parts.path or parts.query or parts.fragment
                or parts.port is not None or any(c.isspace() for c in value)):
            raise ValueError("Use an HTTP(S) host and configure the port separately")
        return value

    @field_validator("password")
    @classmethod
    def nonempty_secret(cls, value):
        if not value.get_secret_value():
            raise ValueError("Password required")
        return value


class ConfigurationError(ValueError):
    pass


def resolve_reference(value):
    if isinstance(value, dict):
        return {key: resolve_reference(item) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve_reference(item) for item in value]
    match = re.fullmatch(r"\$\{(\w+)\}", value) if isinstance(value, str) else None
    if match:
        result = os.getenv(match[1])
        if not result:
            raise ConfigurationError(f"Set the environment variable {match[1]} and restart the service.")
        return result
    return value


class Settings(BaseModel):
    app_name: str = "Torrent Web Manager"
    log_level: str = "INFO"
    instances: list[TorrentInstanceConf] = Field(default_factory=list)

    @model_validator(mode="after")
    def distinct_instances(self):
        names = [instance.name for instance in self.instances]
        if len(names) != len(set(names)):
            raise ConfigurationError("Instance names must be unique.")
        return self

    @classmethod
    def load(cls, path="config.yaml"):
        try:
            raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
            settings = cls.model_validate(resolve_reference(raw))
        except (OSError, UnicodeError):
            raise ConfigurationError("Cannot read configuration. Copy config.yaml.example to config.yaml and restart.") from None
        except yaml.YAMLError:
            raise ConfigurationError("Invalid YAML in the configuration file.") from None
        except ValidationError as exc:
            error = exc.errors(include_input=False)[0]
            field = ".".join(map(str, error["loc"])) or "instances"
            raise ConfigurationError(f"Invalid configuration. Check {field} and the example configuration.") from None
        if not settings.instances:
            raise ConfigurationError("Configure at least one qBittorrent instance and restart.")
        return settings

    def get_client_by_name(self, client_name):
        return next((client for client in self.instances if client.name == client_name), None)

    def get_version(self):
        version_file = Path(__file__).with_name("VERSION")
        version = version_file.read_text(encoding="utf-8").strip() if version_file.exists() else "dev"
        return {"app_name": self.app_name, "version": version}


configuration_error = None
try:
    config = Settings.load(os.getenv("TWM_CONFIG", "config.yaml"))
except ConfigurationError as exc:
    config = Settings()
    configuration_error = str(exc)
