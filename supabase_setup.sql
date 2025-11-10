-- Supabaseテーブル作成SQL
-- SupabaseのダッシュボードのSQL Editorで実行してください

CREATE TABLE IF NOT EXISTS survey_results (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    user_name TEXT NOT NULL,
    target_probability DOUBLE PRECISION NOT NULL,
    actual_probability DOUBLE PRECISION NOT NULL,
    survey_interval TEXT NOT NULL,
    stress_level_vas INTEGER NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- インデックスを作成（検索を高速化）
CREATE INDEX IF NOT EXISTS idx_survey_results_session_id ON survey_results(session_id);
CREATE INDEX IF NOT EXISTS idx_survey_results_user_name ON survey_results(user_name);
CREATE INDEX IF NOT EXISTS idx_survey_results_timestamp ON survey_results(timestamp);

-- RLS (Row Level Security) を有効化（必要に応じて）
-- ALTER TABLE survey_results ENABLE ROW LEVEL SECURITY;

-- 全ユーザーが読み書きできるポリシー（開発用）
-- CREATE POLICY "Allow all operations" ON survey_results FOR ALL USING (true) WITH CHECK (true);

