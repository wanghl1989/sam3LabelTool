"""Configuration settings for SAM3 Label Tool Backend."""

from pathlib import Path
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _parse_list(value: str | list[Any]) -> list[Any]:
    """Parse a comma-separated string into a list."""
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return [item.strip() for item in value.split(",")]
    return []


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_prefix="SAM3_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    # Model settings
    sam3_model_path: Path | None = Field(default=None, description="SAM3 model checkpoint path")
    bpe_path: str | None = None
    device: str = Field(default="cuda", alias="DEVICE", description="Device to use: 'cuda' or 'cpu'")
    device_list: list[int] = Field(default_factory=list, alias="DEVICE_LIST", description="List of GPU device IDs to use")

    # Session settings (default TTL: 600 seconds = 10 minutes)
    session_ttl: int = 600  # seconds
    max_sessions: int = 10

    # API settings
    api_host: str = "127.0.0.1"
    port: int = Field(default=8000, description="FastAPI server port")
    cors_origins: list[str] = Field(default=["http://localhost:5173", "http://localhost:3000"], description="CORS allowed origins")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """Parse CORS origins from comma-separated string or list."""
        return _parse_list(v)

    # Inference settings
    apply_temporal_disambiguation: bool = True
    async_loading_frames: bool = False
    video_loader_type: str = "cv2"

    # Legacy support (deprecated)
    checkpoint_path: Path | None = Field(default=None, deprecated=True)
    api_port: int | None = Field(default=None, deprecated=True)


# Global settings instance
settings = Settings()


def get_checkpoint_path() -> Path:
    """Get the SAM3 model checkpoint path."""
    # Try new environment variable first
    if settings.sam3_model_path is not None:
        return settings.sam3_model_path

    # Fallback to legacy checkpoint_path for backwards compatibility
    if settings.checkpoint_path is not None:
        return settings.checkpoint_path

    # Default to backend/weights/sam3.pt (new structure)
    backend_root = Path(__file__).parent.parent
    default_path = backend_root / "weights" / "sam3.pt"

    if default_path.exists():
        return default_path

    # Fallback to downloading from Hugging Face
    return None


def get_bpe_path() -> str | None:
    """Get the BPE tokenizer path."""
    if settings.bpe_path is not None:
        return settings.bpe_path

    # Use default SAM3 BPE path
    import pkg_resources
    try:
        return pkg_resources.resource_filename("sam3", "assets/bpe_simple_vocab_16e6.txt.gz")
    except FileNotFoundError:
        return None
