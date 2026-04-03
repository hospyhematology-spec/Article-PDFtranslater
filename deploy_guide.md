# MedTranslate AI：デプロイガイド

このドキュメントでは、GitHub、Vercel、Renderを組み合わせた本番環境への公開手順を解説します。

## 1. 準備：GitHubへのプッシュ

1.  GitHubで新しいリポジトリ（例: `pdf-translator`）を作成します。
2.  ローカル（`pdf-translator` ディレクトリ）で以下を実行します。
    ```bash
    git init
    git add .
    git commit -m "feat: migrate to production architecture"
    git remote add origin https://github.com/ユーザー名/pdf-translator.git
    git push -u origin main
    ```
    ※ `.gitignore` により `.env` ファイルなどはプッシュされません。

## 2. バックエンドのデプロイ (Render)

1.  [Render.com](https://render.com/) にログインし、**New > Web Service** を選択。
2.  GitHubリポジトリを連携（Authorize）し、本リポジトリを選択。
3.  設定項目：
    - **Name**: `medtranslate-api`
    - **Root Directory**: `backend`
    - **Environment**: `Python 3`
    - **Build Command**: `pip install -r requirements.txt && python setup_fonts.py`  # ← フォント自動配置を追加
    - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`

4.  **接続確認 (Health Check)**:
    APIのデプロイが完了したら、ブラウザで以下のURLを開き、`{"status": "ok"}` と表示されることを確認してください：
    - `https://your-api-name.onrender.com/health`
    - `GEMINI_API_KEY`: 取得済みのGemini API Key
    - `ALLOWED_ORIGINS`: `https://your-app.vercel.app` (Vercelデプロイ後に取得するアドレス)
    - `FONT_PATH`: `fonts/NotoSansCJKjp-Regular.otf`
    - `GEMINI_MODEL_PREPROCESS`: (任意) デフォルト `gemini-2.5-flash`
    - `GEMINI_MODEL_TRANSLATE`: (任意) デフォルト `gemini-2.5-pro`

## 3. フロントエンドのデプロイ (Vercel)

1.  [Vercel.com](https://vercel.com/) にログインし、**Add New > Project** を選択。
2.  同じGitHubリポジトリを選択。
3.  設定項目：
    - **Root Directory**: `frontend`
    - **Framework Preset**: `Vite`
4.  **Environment Variables (環境変数)** を追加：
    - `VITE_API_BASE_URL`: `https://medtranslate-api.onrender.com` (Renderで割り当てられたURL)
5.  **Deploy** をクリック。

## 4. 運用のポイントと制限事項

- **Render無料枠の制限**: Renderの「Free Web Service」は一定時間（15分）アクセスがないとスリープします。最初のアクセス時には起動に30秒程度かかる場合があります。アプリ内でも起動待ちのログが表示されることを想定してください。
- **CORSエラー時の対応**: ブラウザのコンソールでCORSエラーが出た場合は、Render側の `ALLOWED_ORIGINS` 環境変数に Vercel のURLが正しく含まれているか確認してください。
- **データ永続化**: Render無料枠では `data/` 下のファイルは非永続的（デプロイごとに消える）ですが、PDFの処理中の一時保存には問題ありません。

## 5. ローカル開発環境の継続

ローカルで動かす場合は、各ディレクトリの `.env.example` をコピーして `.env` を作成し、適切な値を設定してください。
- frontend: `cp .env.example .env`
- backend: `cp .env.example .env`
