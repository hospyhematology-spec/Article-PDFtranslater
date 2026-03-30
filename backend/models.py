from enum import Enum
from typing import List, Optional, Tuple, Literal
from pydantic import BaseModel, Field

class BlockType(str, Enum):
    TITLE = "title"
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    FIGURE_CAPTION = "figure_caption"
    TABLE_CAPTION = "table_caption"
    TABLE_CELL = "table_cell"
    HEADER = "header"
    FOOTER = "footer"
    REFERENCE = "reference"
    FOOTNOTE = "footnote"
    AXIS_LABEL = "axis_label"
    LEGEND = "legend"
    NON_TRANSLATABLE = "non_translatable"

class Status(str, Enum):
    UPLOADED = "uploaded"
    PARSING = "parsing"
    CHUNKING = "chunking"
    TRANSLATING = "translating"
    RENDERING = "rendering"
    COMPLETED = "completed"
    ERROR = "error"

class ChunkStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"

class LayoutStatus(str, Enum):
    UNPROCESSED = "unprocessed"
    FIT = "fit"
    RESIZED = "resized"
    OVERFLOW = "overflow"
    SKIPPED = "skipped"

class TranslationStatus(str, Enum):
    PENDING = "pending"
    TRANSLATED = "translated"
    SKIPPED = "skipped"
    ERROR = "error"

class Block(BaseModel):
    block_id: str
    type: BlockType = BlockType.PARAGRAPH
    bbox: Tuple[float, float, float, float]
    source_text: str
    translated_text: str = ""
    font_family: str = ""
    font_size: float = 0
    target_font_family: str = ""
    target_font_size: float = 0
    line_height: float = 0
    alignment: Literal["left", "center", "right", "justified"] = "left"
    is_translatable: bool = True
    layout_status: LayoutStatus = LayoutStatus.UNPROCESSED
    translation_status: TranslationStatus = TranslationStatus.PENDING

class Page(BaseModel):
    page_number: int
    width: float
    height: float
    blocks: List[Block] = []

class Chunk(BaseModel):
    chunk_id: str
    page_start: int
    page_end: int
    status: ChunkStatus = ChunkStatus.PENDING
    retry_count: int = 0
    error_message: Optional[str] = None
    pages: List[Page] = []

class TranslationJobConfig(BaseModel):
    mode: str = "faithful"
    llm_preprocess_model: str = "gemini-1.5-flash"
    llm_translate_model: str = "gemini-1.5-pro"
    translation_memory_enabled: bool = True
    preserve_numbers: bool = True
    preserve_statistics: bool = True
    forbid_supplement: bool = True
    forbid_summary: bool = True

class AppSettings(BaseModel):
    chunk_size_default: int = 5
    chunk_size_min: int = 2
    chunk_size_max: int = 10
    dynamic_chunking: bool = True
    table_dense_chunk_size: int = 2
    max_parallel_chunks: int = 3
    font_family_japanese: str = "Noto Sans CJK JP"
    font_fallbacks: List[str] = ["Noto Serif CJK JP", "IPAexGothic"]
    font_embed_required: bool = True
    encoding: str = "UTF-8"

class Document(BaseModel):
    document_id: str
    file_name: str
    status: Status = Status.UPLOADED
    total_pages: int = 0
    chunks: List[Chunk] = []
    translation_job: TranslationJobConfig = TranslationJobConfig()
    app_settings: AppSettings = AppSettings()
    progress: float = 0.0 # UI 互換性のため追加
