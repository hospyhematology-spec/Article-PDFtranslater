import os
import asyncio
import json
from google import genai
from google.genai import errors
from typing import List, Dict, Any, Optional
from models import Block, BlockType, TranslationStatus
from config_manager import Config

class LLMEngine:
    def __init__(self):
        self.api_key = Config.GEMINI_API_KEY
        self.is_mock = not self.api_key
        if not self.is_mock:
            self.client = genai.Client(api_key=self.api_key)
        self.preprocess_model_name = Config.LLM_PREPROCESS_MODEL
        self.translate_model_name = Config.LLM_TRANSLATE_MODEL
        
        self.system_prompt_translate = (
            "あなたは医学論文の専門翻訳者です。英語の医学論文テキストを忠実に日本語化してください。\n"
            "【制約事項】\n"
            "1. 原文にない補足説明、要約、解説を一切追加しない。忠実な翻訳のみ行う。\n"
            "2. 数値、単位、記号、統計値（P値、CI等）は厳密に維持する。\n"
            "3. 医学用語は一般的な日本の学術表現を用い、論文内で用語を統一する。\n"
            "4. 余計な挨拶や説明は不要。翻訳後のテキストのみを出力してください。"
        )
        
        self.system_prompt_preprocess = (
            "あなたは医学論文ドキュメント解析の専門家です。提供されるテキストブロックを分類し、翻訳が必要かどうか判定してください。\n"
            "【分類カテゴリ】\n"
            "title, heading, paragraph, figure_caption, table_caption, table_cell, header, footer, reference, footnote, axis_label, legend, non_translatable\n"
            "【判定基準】\n"
            "・画像内の文字、DOI、URL、数値のみ、参考文献リスト（reference）、重複するヘッダー等は non_translatable としてください。\n"
            "・出力はJSON形式のみ: {\"type\": \"category\", \"is_translatable\": boolean}"
        )

    def _handle_api_error(self, e: Exception, model_name: str, context_info: str):
        """
        APIエラー発生時にモデル名、対象、エラー種別（404/429/503など）を明示的に出力する
        """
        print(f"[ERROR] LLM API Failure - Model: {model_name} | Target: {context_info}")
        print(f"[ERROR] Message: {str(e)}")
        error_str = str(e)
        if "404" in error_str:
            print("[ERROR] TYPE: 404 (Model not found or unsupported API version for this model)")
        elif "429" in error_str:
            print("[ERROR] TYPE: 429 (Too Many Requests / Quota Exceeded)")
        elif "503" in error_str:
            print("[ERROR] TYPE: 503 (Service Unavailable)")
        elif "API key not valid" in error_str or "400" in error_str:
            print("[ERROR] TYPE: 400 (Bad Request / API Key invalid)")

    async def preprocess_blocks(self, blocks: List[Block]) -> List[Block]:
        """
        Gemini Flashを使用してブロックの分類と翻訳要否を判定する
        """
        if self.is_mock:
            for b in blocks:
                # 簡易判定
                if any(x in b.source_text.lower() for x in ["doi:", "http", "vol.", "pp."]):
                    b.type = BlockType.NON_TRANSLATABLE
                    b.is_translatable = False
                elif len(b.source_text) < 5 and b.source_text.isdigit():
                    b.type = BlockType.NON_TRANSLATABLE
                    b.is_translatable = False
            return blocks

        # 実機API (一括送信を避けるため少グループで並列)
        async def process_single_block(block: Block):
            try:
                # Flashによる軽量判定 (新しいGenAI SDKを使用)
                prompt = f"{self.system_prompt_preprocess}\n\n判定対象テキスト: {block.source_text[:500]}"
                response = await asyncio.to_thread(
                    self.client.models.generate_content,
                    model=self.preprocess_model_name,
                    contents=prompt
                )
                content = response.text.strip()
                # JSONパース
                # (念のため簡単なクリーニングを実施)
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                result = json.loads(content)
                block.type = BlockType(result.get("type", "paragraph"))
                block.is_translatable = result.get("is_translatable", True)
                
                # Figure内部は初期版では除外
                if block.type in [BlockType.AXIS_LABEL, BlockType.LEGEND]:
                    block.is_translatable = False
                    
            except Exception as e:
                self._handle_api_error(e, self.preprocess_model_name, f"Block {block.block_id}")
                # Fallback: 全てparagraph、必要あり、として扱う
                block.type = BlockType.PARAGRAPH
                block.is_translatable = True
            return block

        tasks = [process_single_block(b) for b in blocks]
        return await asyncio.gather(*tasks)

    async def translate_block(self, block: Block) -> Block:
        """
        Gemini Proを使用して高精度な翻訳を行う（翻訳のみに専念）
        """
        if not block.is_translatable or block.translation_status == TranslationStatus.TRANSLATED:
            block.translation_status = TranslationStatus.SKIPPED
            return block

        if self.is_mock:
            # 擬似的な日本語化
            block.translated_text = f"【JP訳】 {block.source_text[:30]}..."
            block.translation_status = TranslationStatus.TRANSLATED
            return block

        try:
            prompt = f"{self.system_prompt_translate}\n\n原文:\n{block.source_text}"
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.translate_model_name,
                contents=prompt
            )
            block.translated_text = response.text.strip()
            block.translation_status = TranslationStatus.TRANSLATED
        except Exception as e:
            self._handle_api_error(e, self.translate_model_name, f"Block {block.block_id}")
            block.translation_status = TranslationStatus.ERROR
        
        return block
