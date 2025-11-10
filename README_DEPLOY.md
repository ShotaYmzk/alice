# Vercelデプロイ手順

このアプリケーションをVercelにデプロイする手順です。

## 前提条件

1. [Vercelアカウント](https://vercel.com/)を作成
2. [Supabaseアカウント](https://supabase.com/)を作成（無料プランでOK）

## 1. Supabaseのセットアップ

### 1.1 プロジェクト作成

1. [Supabase](https://supabase.com/)にログイン
2. 「New Project」をクリック
3. プロジェクト名、データベースパスワードを設定
4. リージョンを選択（日本なら「Northeast Asia (Tokyo)」）
5. プロジェクトを作成

### 1.2 テーブル作成

1. Supabaseダッシュボードで「SQL Editor」を開く
2. `supabase_setup.sql`の内容をコピー＆ペースト
3. 「Run」をクリックして実行

### 1.3 APIキーの取得

1. Supabaseダッシュボードで「Settings」→「API」を開く
2. 以下の情報をメモ：
   - **Project URL** (例: `https://xxxxx.supabase.co`)
   - **anon public key** (長い文字列)

## 2. Vercelへのデプロイ

### 2.1 GitHubにプッシュ（推奨）

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin <your-github-repo-url>
git push -u origin main
```

### 2.2 Vercelでプロジェクトをインポート

1. [Vercel Dashboard](https://vercel.com/dashboard)にログイン
2. 「Add New...」→「Project」をクリック
3. GitHubリポジトリを選択（またはGitHubに接続）
4. プロジェクトをインポート

### 2.3 環境変数の設定

Vercelのプロジェクト設定で、以下の環境変数を追加：

- **SUPABASE_URL**: SupabaseのProject URL
- **SUPABASE_KEY**: Supabaseのanon public key

設定方法：
1. プロジェクトの「Settings」→「Environment Variables」を開く
2. 上記の2つの環境変数を追加
3. 「Save」をクリック

### 2.4 デプロイ

1. 「Deployments」タブで「Redeploy」をクリック
2. デプロイが完了するまで待つ（数分かかります）

## 3. 動作確認

デプロイが完了したら、Vercelが提供するURL（例: `https://your-project.vercel.app`）にアクセスして動作確認してください。

## 4. データの確認

Supabaseダッシュボードの「Table Editor」で`survey_results`テーブルを開くと、アンケート結果が保存されていることを確認できます。

## トラブルシューティング

### デプロイエラーが発生する場合

- `requirements.txt`の依存関係が正しいか確認
- Vercelのビルドログを確認してエラー内容を確認

### データが保存されない場合

- 環境変数（SUPABASE_URL、SUPABASE_KEY）が正しく設定されているか確認
- Supabaseのテーブルが正しく作成されているか確認
- Supabaseのログを確認

### ローカルでテストする場合

```bash
# 環境変数を設定
export SUPABASE_URL="your-supabase-url"
export SUPABASE_KEY="your-supabase-key"

# Flaskアプリを起動
python app.py
```

## 注意事項

- Supabaseの無料プランには制限があります（500MBのデータベース容量など）
- 本番環境では、RLS（Row Level Security）を適切に設定することを推奨します
- 大量のデータを扱う場合は、Supabaseの有料プランを検討してください

