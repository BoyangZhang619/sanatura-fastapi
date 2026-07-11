"""
应用配置 — 所有环境变量集中管理
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # DeepSeek API
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
    deepseek_base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

    # MySQL（与 Node.js 共用）
    mysql_host: str = os.getenv("MYSQL_HOST", "127.0.0.1")
    mysql_port: int = int(os.getenv("MYSQL_PORT", "3306"))
    mysql_user: str = os.getenv("MYSQL_USER", "root")
    mysql_password: str = os.getenv("MYSQL_PASSWORD", "")
    mysql_database: str = os.getenv("MYSQL_DATABASE", "cdesign_db")

    # 服务
    port: int = int(os.getenv("PORT", "8000"))

    # 默认模型
    default_model: str = "deepseek-chat"

    @property
    def is_configured(self) -> bool:
        return bool(self.deepseek_api_key)


settings = Settings()
