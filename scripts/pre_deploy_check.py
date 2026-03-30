import os
import sys

def check_pre_deploy():
    """
    GitHub プッシュ前の最終確認スクリプト
    """
    errors = []
    print("--- MedTranslate AI: Pre-Deploy Quality Check ---")

    # 1. セキュリティチェック
    print("\n[Security Check]")
    if os.path.exists(".gitignore"):
        with open(".gitignore", "r", encoding="utf-8") as f:
            content = f.read()
            if ".env" not in content:
                errors.append("CRITICAL: '.env' is NOT found in .gitignore.")
            else:
                print("✓ .env is correctly listed in .gitignore")
    else:
        errors.append("CRITICAL: .gitignore file is missing.")

    # .env ファイルそのものがGitにインデックスされていないか (簡易的に存在確認)
    # 実際には `git check-ignore` などを使うのがベストだが、ここでは存在可能性を警告
    if os.path.exists(".env"):
        print("! Warning: Local '.env' exists. Ensure it is NOT tracked by Git.")

    # 2. 必須ファイルチェック
    print("\n[Required Files Check]")
    required_files = [
        "README.md",
        "deploy_guide.md",
        "backend/.env.example",
        "frontend/.env.example",
        "backend/setup_fonts.py",
        "backend/requirements.txt"
    ]

    for rf in required_files:
        if os.path.exists(rf):
            print(f"✓ Found: {rf}")
        else:
            errors.append(f"ERROR: Missing required file: {rf}")

    # 3. 依存関係チェック
    print("\n[Dependencies Check]")
    req_path = "backend/requirements.txt"
    if os.path.exists(req_path):
        with open(req_path, "r", encoding="utf-8") as f:
            content = f.read()
            if "requests" not in content:
                errors.append("ERROR: 'requests' is NOT in backend/requirements.txt (Needed for setup_fonts.py)")
            else:
                print("✓ 'requests' found in requirements.txt")

    # 判定
    print("\n" + "="*40)
    if errors:
        print("\n❌ FAILED: Please fix the following issues before pushing to GitHub:")
        for err in errors:
            print(f"  - {err}")
        sys.exit(1)
    else:
        print("\n✅ SUCCESS: Ready for GitHub push!")
        print("Everything looks safe and configured correctly.")
        print("="*40)
        sys.exit(0)

if __name__ == "__main__":
    check_pre_deploy()
