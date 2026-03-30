# MedTranslate AI セットアップガイド

このプロジェクトは、医学論文のレイアウトを維持したまま日本語へ翻訳するWebアプリケーションです。

## 1. ディレクトリ構成
```text
pdf-translator/
├── backend/            # FastAPI (Python)
├── frontend/           # React + TypeScript (Vite)
├── fonts/              # 日本語フォントを配置（Noto Sans CJK JP等）
└── data/               # アップロードおよび生成PDFの保存先
```

## 2. バックエンドの起動

Python 3.9以上が必要です。

1. **依存ライブラリのインストール:**
   ```bash
   cd pdf-translator/backend
   pip install -r requirements.txt
   ```

2. **環境変数の設定 (オプション):**
   実際の翻訳（Gemini API）を使用する場合は、環境変数を設定してください。未設定の場合はモックモードで動作します。
   ```bash
   # Windows (PowerShell)
   $env:GEMINI_API_KEY = "あなたのAPIキー"
   ```

3. **サーバー起動:**
   ```bash
   python main.py
   ```
   デフォルトで `http://localhost:8000` で待機します。

## 3. フロントエンドの起動

Node.js が必要です。

1. **依存ライブラリのインストール:**
   ```bash
   cd pdf-translator/frontend
   npm install
   ```

2. **開発サーバー起動:**
   ```bash
   npm run dev
   ```
   `http://localhost:5173` でブラウザを開いてください。

## 4. フォントの準備 (重要)

PDFに日本語を正しく埋め込むため、以下の手順を推奨します：

1. `NotoSansCJKjp-Regular.otf`（または他形式）を `fonts/` ディレクトリにダウンロードします。
2. `backend/processor.py` の `__init__` 内で `self.font_path` をそのファイル名に書き換えます。
   - 例: `self.font_path = "../fonts/NotoSansCJKjp-Regular.otf"`

## 5. 推奨される医学論文のサンプル

- arXiv 等から取得した英語の医学論文PDFでテストしてください。
- 50ページ以上の大規模なPDFもチャンク処理によりメモリを抑えて処理可能です。

---
> [!TIP]
> **レイアウト調整について**
> 翻訳後のテキストが枠からはみ出す場合、システムは自動的にフォントサイズを 0.5pt 刻みで縮小し、bbox内に収める調整を試行します。
