from pydantic_settings import BaseSettings
from pydantic import field_validator, model_validator, Field
from typing import List, Optional, Union, Any
import os
from pathlib import Path


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "Seele"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = "your-super-secret-key-change-this-in-production"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: Optional[str] = None
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "seele"
    DATABASE_USER: str = "seele_user"
    DATABASE_PASSWORD: str = "seele_password"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    
    # LDAP Configuration
    LDAP_SERVER: str = "ldap://localhost:389"
    LDAP_PORT: int = 389
    LDAP_USE_SSL: bool = False
    LDAP_BASE_DN: str = "dc=example,dc=com"
    LDAP_BIND_DN: str = "cn=admin,dc=example,dc=com"
    LDAP_BIND_PASSWORD: str = "admin_password"
    LDAP_USER_SEARCH_BASE: str = "ou=users,dc=example,dc=com"
    LDAP_USER_SEARCH_FILTER: str = "(uid={username})"
    LDAP_GROUP_SEARCH_BASE: str = "ou=groups,dc=example,dc=com"
    LDAP_GROUP_SEARCH_FILTER: str = "(member={user_dn})"
    LDAP_TIMEOUT: int = 30
    LDAP_ENABLED: bool = True
    
    # JWT Configuration
    JWT_SECRET_KEY: str = "jwt-secret-key-change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS Configuration
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]
    ALLOWED_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    ALLOWED_HEADERS: List[str] = ["*"]
    ALLOWED_HOSTS: List[str] = ["*"]
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60  # seconds
    
    # File Upload
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: List[str] = [".jpg", ".jpeg", ".png", ".gif", ".pdf", ".doc", ".docx"]
    UPLOAD_DIR: str = "uploads"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_FILE: Optional[str] = None
    
    # Monitoring
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090
    
    # Security
    BCRYPT_ROUNDS: int = 12
    SESSION_TIMEOUT: int = 3600  # seconds
    
    # Database Connection Pool
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    @model_validator(mode='before')
    @classmethod
    def assemble_db_connection(cls, values: Any) -> Any:
        """Assemble database URL from components if not provided"""
        if isinstance(values, dict):
            db_url = values.get('DATABASE_URL')
            if db_url and db_url != "None":
                return values
            
            # Get values with defaults
            user = values.get('DATABASE_USER', 'seele_user')
            password = values.get('DATABASE_PASSWORD', 'seele_password')
            host = values.get('DATABASE_HOST', 'localhost')
            port = values.get('DATABASE_PORT', 5432)
            name = values.get('DATABASE_NAME', 'seele')
            
            values['DATABASE_URL'] = (
                f"postgresql+asyncpg://"
                f"{user}:"
                f"{password}@"
                f"{host}:"
                f"{port}/"
                f"{name}"
            )
        return values
    
    @model_validator(mode='before')
    @classmethod
    def assemble_redis_connection(cls, values: Any) -> Any:
        """Assemble Redis URL from components if not provided"""
        if isinstance(values, dict):
            redis_url = values.get('REDIS_URL')
            if redis_url and redis_url != "None":
                return values
            
            password_part = f":{values.get('REDIS_PASSWORD')}@" if values.get('REDIS_PASSWORD') else ""
            
            values['REDIS_URL'] = (
                f"redis://{password_part}"
                f"{values.get('REDIS_HOST', 'localhost')}:"
                f"{values.get('REDIS_PORT', 6379)}/"
                f"{values.get('REDIS_DB', 0)}"
            )
        return values
    
    @field_validator("ALLOWED_ORIGINS", mode='before')
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse CORS origins from string or list"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @field_validator("ALLOWED_METHODS", mode='before')
    @classmethod
    def parse_cors_methods(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse CORS methods from string or list"""
        if isinstance(v, str):
            return [method.strip().upper() for method in v.split(",")]
        return v
    
    @field_validator("ALLOWED_HEADERS", mode='before')
    @classmethod
    def parse_cors_headers(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse CORS headers from string or list"""
        if isinstance(v, str):
            return [header.strip() for header in v.split(",")]
        return v
    
    @field_validator("ALLOWED_HOSTS", mode='before')
    @classmethod
    def parse_allowed_hosts(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse allowed hosts from string or list"""
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    @field_validator("ALLOWED_FILE_TYPES", mode='before')
    @classmethod
    def parse_file_types(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse allowed file types from string or list"""
        if isinstance(v, str):
            return [ext.strip().lower() for ext in v.split(",")]
        return v
    
    @field_validator("DEBUG", mode='before')
    @classmethod
    def parse_debug(cls, v: Union[str, bool]) -> bool:
        """Parse debug flag from string or bool"""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return v
    
    @field_validator("ENABLE_METRICS", mode='before')
    @classmethod
    def parse_enable_metrics(cls, v: Union[str, bool]) -> bool:
        """Parse enable metrics flag from string or bool"""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return v
    
    @field_validator("LDAP_USE_SSL", mode='before')
    @classmethod
    def parse_ldap_ssl(cls, v: Union[str, bool]) -> bool:
        """Parse LDAP SSL flag from string or bool"""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return v
    
    @field_validator("LDAP_ENABLED", mode='before')
    @classmethod
    def parse_ldap_enabled(cls, v: Union[str, bool]) -> bool:
        """Parse LDAP enabled flag from string or bool"""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return v
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Create settings instance
settings = Settings()

# Create upload directory if it doesn't exist
upload_path = Path(settings.UPLOAD_DIR)
upload_path.mkdir(exist_ok=True)