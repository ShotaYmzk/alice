# 環境変数の設定方法

このプロジェクトでは、Supabaseの環境変数を設定する必要があります。

## 1. SupabaseのAPIキーを取得

1. [Supabase](https://supabase.com/)にログイン
2. プロジェクトを選択
3. 「Settings」→「API」を開く
4. 以下の情報をコピー：
   - **Project URL** (例: `https://xxxxxxxxxxxxx.supabase.co`)
   - **anon public key** (長い文字列)

## 2. ローカル開発用の設定

### 方法1: .envファイルを作成（推奨）

プロジェクトのルートディレクトリに`.env`ファイルを作成：

```bash
cd /Users/yamazakiakirafutoshi/Downloads/api
cp .env.example .env
```

`.env`ファイルを編集して、実際の値を設定：

```env
SUPABASE_URL=https://xxxxxxxxxxxxx.supabase.co
SUPABASE_KEY=your_actual_anon_key_here
```

**注意**: `.env`ファイルは`.gitignore`に含まれているため、Gitにはコミットされません。

### 方法2: 環境変数を直接設定

ターミナルで実行：

```bash
export SUPABASE_URL="https://xxxxxxxxxxxxx.supabase.co"
export SUPABASE_KEY="your_actual_anon_key_here"
```

## 3. Vercelでの設定（本番環境）

Vercelにデプロイする場合：

1. [Vercel Dashboard](https://vercel.com/dashboard)にログイン
2. プロジェクトを選択
3. 「Settings」→「Environment Variables」を開く
4. 以下の環境変数を追加：
   - **SUPABASE_URL**: SupabaseのProject URL
   - **SUPABASE_KEY**: Supabaseのanon public key
5. 「Save」をクリック
6. 「Deployments」タブで「Redeploy」をクリック

## 4. 動作確認

環境変数が正しく設定されているか確認：

```bash
# ローカルで実行
python3 api/index.py

# または
python3 app.py
```

ブラウザで以下にアクセス：
- メイン画面: `http://localhost:5000/`
- 管理者画面: `http://localhost:5000/admin`

## トラブルシューティング

### 環境変数が読み込まれない場合

1. `.env`ファイルがプロジェクトのルートディレクトリにあるか確認
2. `.env`ファイルの書式が正しいか確認（`KEY=value`の形式、余分なスペースがないか）
3. `python-dotenv`パッケージがインストールされているか確認：
   ```bash
   pip install python-dotenv
   ```

### Vercelで環境変数が設定されていない場合

1. Vercelの環境変数設定を確認
2. デプロイ後に環境変数が反映されているか確認（再デプロイが必要な場合があります）

