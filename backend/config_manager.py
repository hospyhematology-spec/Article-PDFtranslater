import os
from models import AppSettings, TranslationJobConfig

# ローカル開発時に .env を読み込めるように
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

class Config:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    FONT_PATH = os.getenv("FONT_PATH", "fonts/NotoSansCJKjp-Regular.otf") # Renderでの配置パス
    
    # 公開設定 (CORS)
    ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    
    # チャンク設定
    CHUNK_SIZE_DEFAULT = int(os.getenv("CHUNK_SIZE_DEFAULT", "5"))
    CHUNK_SIZE_MIN = int(os.getenv("CHUNK_SIZE_MIN", "2"))
    CHUNK_SIZE_MAX = int(os.getenv("CHUNK_SIZE_MAX", "10"))
    DYNAMIC_CHUNKING = os.getenv("DYNAMIC_CHUNKING", "true").lower() == "true"
    
    # モデル
    # デフォルトを gemini-2.5 シリーズへ移行
    LLM_PREPROCESS_MODEL = os.getenv("GEMINI_MODEL_PREPROCESS", "gemini-2.5-flash")
    LLM_TRANSLATE_MODEL = os.getenv("GEMINI_MODEL_TRANSLATE", "gemini-2.5-pro")
    
    @classmethod
    def get_default_settings(cls):
        return AppSettings(
            chunk_size_default=cls.CHUNK_SIZE_DEFAULT,
            chunk_size_min=cls.CHUNK_SIZE_MIN,
            chunk_size_max=cls.CHUNK_SIZE_MAX,
            dynamic_chunking=cls.DYNAMIC_CHUNKING
        )

    @classmethod
    def get_default_job_config(cls):
        return TranslationJobConfig(
            llm_preprocess_model=cls.LLM_PREPROCESS_MODEL,
            llm_translate_model=cls.LLM_TRANSLATE_MODEL
        )
