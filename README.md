# MedTranslate AI (v1.0.0-prod)

医学論文のレイアウト（図表、二段組、フォント）を完全に維持したまま、英語テキストのみを日本語へ翻訳・置換するWebアプリケーションです。

## 技術スタック
- **Frontend**: React + Vite + TypeScript (Vercel)
- **Backend**: FastAPI + PyMuPDF (Render)
- **AI Engine**: Google Gemini 2.5 Flash (前処理/分類) & Pro (高精度翻訳)
- **Storage**: Ephemeral (Render)

## 主な機能
- **高精度レイアウト保持**: PyMuPDFによるbbox解析と自動フォントサイズ調整。
- **医学用語の整合性**: 論文全体をチャンク分割（2〜10ページ単位）しつつ、文脈を維持した翻訳。
- **品質レポート**: 翻訳成功率、サイズ調整箇所、はみ出し警告を可視化。

## デプロイ設定 (URL公開用)
本プロジェクトは、GitHubにプッシュすることで以下の構成で自動デプロイ可能です。
- [Deploy Guide (デプロイ・運用)](./deploy_guide.md)

### 🔒 GitHub プッシュ前の安全確認
GitHubへプッシュする前に、機密情報の漏洩や必須ファイルの欠落がないかを確認してください。
```bash
# プロジェクトルートで実行
python scripts/pre_deploy_check.py
```
`Ready for GitHub push` と表示されれば、安全にプッシュ可能です。

### 🚀 接続確認 (Health Check)
バックエンドの正常稼働は以下のURLで確認可能です。
`https://[Render-URL]/health`
- `status`: "ok" なら正常
- `mode`: "production" ならRender上で稼働中
- `llm_engine`: 使用中の各モデルを確認可能

### ⚙️ 必須環境変数
| 変数名 | 環境 | 用途 | 
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | Backend (Render) | AI翻訳に必須 |
| `ALLOWED_ORIGINS` | Backend (Render) | VercelのURLを許可 |
| `VITE_API_BASE_URL` | Frontend (Vercel) | Backend APIのエンドポイント |
| `GEMINI_MODEL_PREPROCESS` | Backend (Render) | (任意) 前処理モデル。デフォ: gemini-2.5-flash |
| `GEMINI_MODEL_TRANSLATE`  | Backend (Render) | (任意) 翻訳モデル。デフォ: gemini-2.5-pro |

## ローカル開発手順
1.  リポジトリをクローン
2.  各ディレクトリで `.env` を作成（`.env.example` 参照）
3.  依存関係をインストール
    - Backend: `pip install -r requirements.txt`
    - Frontend: `npm install`
4.  サーバーを起動
    - Backend: `python main.py`
    - Frontend: `npm run dev`

## ライセンス・免責事項
本ツールは研究・学習目的の翻訳補助ツールです。翻訳結果の最終的な正確性は専門家による確認を推奨します。
