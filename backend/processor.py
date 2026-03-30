import fitz
import os
import uuid
from typing import List, Dict, Any, Tuple, Optional
import asyncio
from models import (
    Document, Chunk, Page, Block, BlockType, Status, 
    ChunkStatus, LayoutStatus, TranslationStatus, AppSettings, TranslationJobConfig
)
from config_manager import Config
from llm_engine import LLMEngine

class PDFProcessor:
    def __init__(self, font_path: Optional[str] = None):
        self.font_path = font_path or Config.FONT_PATH
        self.llm = LLMEngine()
        
        # フォントの存在チェック (品質保証)
        if not os.path.exists(self.font_path):
            print(f"CRITICAL: Font not found at {self.font_path}")
            raise FileNotFoundError(f"日本語フォントが見つかりません: {self.font_path}")
        
    async def initialize_document(self, file_path: str, file_name: str) -> Document:
        """
        PDFを開き、メタデータを初期化する
        """
        doc = fitz.open(file_path)
        total_pages = len(doc)
        
        document = Document(
            document_id=str(uuid.uuid4()),
            file_name=file_name,
            status=Status.PARSING,
            total_pages=total_pages,
            app_settings=Config.get_default_settings(),
            translation_job=Config.get_default_job_config()
        )
        doc.close()
        return document

    async def extract_page_data(self, doc_path: str, page_num: int) -> Page:
        """
        1ページ分のテキストブロックを抽出し、モデル化する
        """
        doc = fitz.open(doc_path)
        page = doc[page_num - 1]
        text_dict = page.get_text("dict")
        
        page_model = Page(
            page_number=page_num,
            width=page.rect.width,
            height=page.rect.height,
            blocks=[]
        )
        
        for i, b in enumerate(text_dict["blocks"]):
            if b["type"] == 0:  # text block
                text = ""
                for line in b["lines"]:
                    for span in line["spans"]:
                        text += span["text"] + " "
                
                text = text.strip()
                if not text: continue
                
                # スパンから基本情報を取得
                first_span = b["lines"][0]["spans"][0]
                
                block = Block(
                    block_id=f"p{page_num}_b{i:03d}",
                    bbox=b["bbox"],
                    source_text=text,
                    font_family=first_span["font"],
                    font_size=first_span["size"],
                    line_height=b["lines"][0]["bbox"][3] - b["lines"][0]["bbox"][1], # 簡易版
                    alignment="left" # デフォルト
                )
                page_model.blocks.append(block)
        
        doc.close()
        return page_model

    def calculate_chunks(self, document: Document, pages: List[Page]) -> List[Chunk]:
        """
        動的なチャンク分割を実行する
        """
        chunks = []
        settings = document.app_settings
        
        current_pages = []
        page_start = 1
        current_weight = 0
        
        for page in pages:
            # ページ負荷の計算
            # ブロック数、文字数、テーブル候補などを考慮
            block_count = len(page.blocks)
            table_cell_count = sum(1 for b in page.blocks if "cell" in b.source_text.lower()) # 簡易
            
            # 重みの決定
            page_weight = block_count + (table_cell_count * 2)
            
            # チャンクサイズの動的調整
            # 負荷が高い場合は小規模（例：2〜3ページ）
            # 負荷が低い場合は大規模（例：最大10ページ）
            chunk_capacity = settings.chunk_size_default
            if page_weight > 50: # 非常に高密度
                chunk_capacity = settings.chunk_size_min
            elif page_weight < 10: # 非常に低密度
                chunk_capacity = settings.chunk_size_max

            current_pages.append(page)
            
            if len(current_pages) >= chunk_capacity:
                chunk_id = f"chunk_{len(chunks) + 1:03d}"
                chunks.append(Chunk(
                    chunk_id=chunk_id,
                    page_start=page_start,
                    page_end=page.page_number,
                    pages=current_pages
                ))
                page_start = page.page_number + 1
                current_pages = []
        
        # 残りのページを最終チャンクへ
        if current_pages:
            chunk_id = f"chunk_{len(chunks) + 1:03d}"
            chunks.append(Chunk(
                chunk_id=chunk_id,
                page_start=page_start,
                page_end=current_pages[-1].page_number,
                pages=current_pages
            ))
            
        return chunks

    async def translate_chunk(self, chunk: Chunk, mode: str = "real", scope: str = "all"):
        """
        チャンク内の全テキストを翻訳・検証する (スコープ考慮)
        """
        chunk.status = ChunkStatus.PROCESSING
        print(f"[LOG][CHUNK:{chunk.chunk_id}] 開始 (モード:{mode}, スコープ:{scope})")
        
        try:
            for page in chunk.pages:
                # 1. 前処理 (Gemini Flash)
                page.blocks = await self.llm.preprocess_blocks(page.blocks)
                
                # 2. 翻訳スコープに基づくフィルタリング
                for block in page.blocks:
                    # 翻訳対象外(non_translatable)以外でも、ユーザー設定によりスキップ
                    if scope == "body_only":
                        if block.type not in [BlockType.TITLE, BlockType.HEADING, BlockType.PARAGRAPH]:
                            block.is_translatable = False
                    elif scope == "captions_only":
                        if block.type not in [BlockType.FIGURE_CAPTION, BlockType.TABLE_CAPTION]:
                            block.is_translatable = False
                    # Figure内部文字は現バージョンでは常にスキップ
                    if block.type in [BlockType.AXIS_LABEL, BlockType.LEGEND]:
                        block.is_translatable = False

                # 3. 翻訳 (Gemini Pro)
                to_translate = [b for b in page.blocks if b.is_translatable]
                if to_translate:
                    print(f"[LOG][PAGE:{page.page_number}] {len(to_translate)} 個のブロックを翻訳中...")
                    tasks = [self.llm.translate_block(b) for b in to_translate]
                    await asyncio.gather(*tasks)
            
            chunk.status = ChunkStatus.COMPLETED
        except Exception as e:
            chunk.status = ChunkStatus.ERROR
            chunk.error_message = str(e)
            chunk.retry_count += 1
            print(f"[LOG][CHUNK:{chunk.chunk_id}] 致命的エラー: {e}")

    def render_page(self, doc_page: fitz.Page, page_model: Page):
        """
        翻訳後データのPDFレンダリング + レイアウト検証機構
        """
        font_name = "noto-jp"
        # フォント登録 (強制)
        doc_page.insert_font(font_name=font_name, font_file=self.font_path)

        for block in page_model.blocks:
            # 翻訳対象外または翻訳失敗のチェック
            if not block.is_translatable or block.translation_status == TranslationStatus.SKIPPED:
                block.layout_status = LayoutStatus.SKIPPED
                continue
                
            if block.translation_status == TranslationStatus.ERROR:
                block.layout_status = LayoutStatus.SKIPPED
                continue

            if not block.translated_text:
                block.layout_status = LayoutStatus.SKIPPED
                continue

            # 元のテキストを隠す
            doc_page.draw_rect(block.bbox, color=(1, 1, 1), fill=(1, 1, 1), overlay=True)
            
            target_size = block.font_size
            text = block.translated_text
            bbox = block.bbox
            
            # 1回目の描画試行
            rc = doc_page.insert_textbox(
                bbox, text, 
                fontsize=target_size, fontname=font_name, 
                align=0, color=(0, 0, 0)
            )
            
            # 収まらない場合の再試行機構 (0.5pt単位で調整)
            if rc < 0:
                min_size = max(5.0, target_size * 0.7) # 最大30%縮小まで
                while target_size > min_size:
                    target_size -= 0.5
                    # 判定のため再描画
                    rc = doc_page.insert_textbox(bbox, text, fontsize=target_size, fontname=font_name, align=0, color=(0, 0, 0))
                    if rc >= 0:
                        block.layout_status = LayoutStatus.RESIZED
                        break
                
                if rc < 0:
                    block.layout_status = LayoutStatus.OVERFLOW
            else:
                block.layout_status = LayoutStatus.FIT
            
            block.target_font_size = target_size

    async def build_final_pdf(self, doc_path: str, output_path: str, document: Document):
        """
        全てのチャンクを結合し最終成果物を生成する
        """
        final_doc = fitz.open()
        original_doc = fitz.open(doc_path)
        
        for chunk in document.chunks:
            # チャンク単位の作業用
            chunk_doc = fitz.open()
            # 範囲外エラー防止
            from_p = chunk.page_start - 1
            to_p = chunk.page_end - 1
            chunk_doc.insert_pdf(original_doc, from_page=from_p, to_page=to_p)
            
            # 翻訳済みデータで上書き
            for i, page_model in enumerate(chunk.pages):
                self.render_page(chunk_doc[i], page_model)
            
            final_doc.insert_pdf(chunk_doc)
            chunk_doc.close()
            
        final_doc.save(output_path)
        final_doc.close()
        original_doc.close()
