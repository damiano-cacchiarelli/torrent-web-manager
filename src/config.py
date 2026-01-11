import os
import re
import yaml
from typing import List, Optional
from pydantic import BaseModel, Field, SecretStr
from dotenv import load_dotenv
from enum import Enum

# 1. Load environment variables from .env file immediately
load_dotenv()


# --- Helper: YAML Environment Variable Resolver ---
def env_var_constructor(loader, node):
    """
    Custom YAML constructor that looks for patterns like ${VAR_NAME}
    and replaces them with the actual environment variable value.
    """
    value = loader.construct_scalar(node)
    # Regex to find ${VARIABLE}
    pattern = re.compile(r"\$\{(\w+)\}")

    match = pattern.fullmatch(value)
    if match:
        var_name = match.group(1)
        # Get from OS env, return None if missing (or raise error)
        return os.environ.get(var_name, None)
    return value


# Register the constructor with PyYAML to handle strings implicitly
# This allows it to scan all string values for the ${} pattern
yaml.add_implicit_resolver(
    "!env_var", re.compile(r"\$\{(\w+)\}"), None, yaml.SafeLoader
)
yaml.add_constructor("!env_var", env_var_constructor, yaml.SafeLoader)


# --- Pydantic Models (The Structure) ---


class TorrentClientType(str, Enum):
    QBITTORRENT = "QBITTORRENT"


class TorrentInstanceConf(BaseModel):
    name: str
    type: TorrentClientType
    host: str
    port: int = 8080  # Default value
    username: str
    password: Optional[SecretStr] = None  # SecretStr hides value in logs
    timeout: int = 30


class Settings(BaseModel):
    app_name: str = "-"
    log_level: str = "-"
    version: str = "-"
    instances: List[TorrentInstanceConf] = []

    @classmethod
    def load(cls, path: str = "config.yaml") -> "Settings":
        if not os.path.exists(path):
            raise FileNotFoundError(f"Config file not found at: {path}")

        with open(path, "r") as f:
            # We use SafeLoader which we patched above to handle env vars
            data = yaml.safe_load(f)

        # Validate and return the Settings object
        return cls(**data)

    def get_client_by_name(self, client_name: str) -> TorrentInstanceConf | None:
        return next((c for c in self.instances if c.name == client_name), None)

    def get_version(self):
        return {"app_name": self.app_name, "version": self.version}


# Create a singleton instance to use everywhere
try:
    config = Settings.load()
except Exception as e:
    print(f"Error loading config: {e}")
    # Fallback or exit
    config = Settings()
