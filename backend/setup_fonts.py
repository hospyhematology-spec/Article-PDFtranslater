import os
import requests
import zipfile
import io

def download_noto_sans_jp():
    # Render 等の環境で Noto Sans JP を自動的に配置するスクリプト
    font_dir = "fonts"
    if not os.path.exists(font_dir):
        os.makedirs(font_dir)
    
    font_path = os.path.join(font_dir, "NotoSansCJKjp-Regular.otf")
    if os.path.exists(font_path):
        print(f"Font already exists: {font_path}")
        return

    print("Downloading Noto Sans CJK JP (Regular)...")
    # Google Fonts からダウンロード可能なサブセット（または配布先 URL）
    # ここでは公式配布サイトから Regular を取得する例（Noto Sans CJK JP の配布先から直接リンク）
    # NOTE: 本来は完全な Noto を DL するが、Render 無料枠ビルド時間を考慮し、
    # Noto Sans JP の Google Fonts 版 (OTF/TTF) を優先
    url = "https://github.com/googlefonts/noto-cjk/raw/main/Sans/OTF/Japanese/NotoSansCJKjp-Regular.otf"
    
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        with open(font_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"Successfully downloaded to {font_path}")
    except Exception as e:
        print(f"Failed to download font: {e}")
        # フォールバック (エラーによりビルドを停止するかどうかは運用によるが、ここでは警告に留める)

if __name__ == "__main__":
    download_noto_sans_jp()
