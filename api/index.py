import pandas as pd
import random
import os
import json
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
import re
from supabase import create_client, Client

app = Flask(__name__)
CORS(app)

# --- Base Directory Setup ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

# --- Supabase Setup ---
supabase: Client = None
try:
    supabase_url = os.getenv('SUPABASE_URL')
    supabase_key = os.getenv('SUPABASE_KEY')
    
    if supabase_url and supabase_key:
        supabase = create_client(supabase_url, supabase_key)
        print("Supabase接続に成功しました。")
    else:
        print("警告: Supabase環境変数が設定されていません。データは保存されません。")
except Exception as e:
    print(f"Supabase接続エラー: {e}")
    supabase = None

# --- Helper Function ---
def clean_text_line(text):
    if not isinstance(text, str):
        return ""
    cleaned = re.sub(r'^\s*([A-Za-z0-9_]+:|@\w+\s*:|\s*[-\*\d\.]+\s*)', '', text)
    return cleaned.strip().strip('「」')

# --- Main Simulator Class ---
class TwitterSimulator:
    def __init__(self, low_stress_file, mid_stress_file, high_stress_file):
        self.P_LOW = 0.0
        self.P_MID = 0.44
        self.P_HIGH = 0.74

        try:
            self.df_low = pd.read_csv(low_stress_file, on_bad_lines='skip', engine='python')
            self.low_tweets = self.df_low['text'].dropna().tolist()

            self.df_mid = pd.read_csv(mid_stress_file, on_bad_lines='skip', engine='python')
            self.mid_tweets = self.df_mid['text'].dropna().tolist()

            self.df_high = pd.read_csv(high_stress_file, on_bad_lines='skip', engine='python')
            self.high_tweets = self.df_high['text'].dropna().tolist()

        except Exception as e:
            print(f"データ読み込みエラー: {e}")
            self.low_tweets = []
            self.mid_tweets = []
            self.high_tweets = []

    def _calculate_counts(self, p, n):
        if p <= 0:
            return n, 0, 0
        
        if p >= 1:
            return 0, 0, n
        
        if p <= self.P_MID:
            if self.P_MID > 0:
                ratio = p / self.P_MID
                n_mid = round(n * ratio)
                n_low = n - n_mid
                n_high = 0
            else:
                n_low = n
                n_mid = 0
                n_high = 0
        else:
            if self.P_HIGH > self.P_MID:
                ratio = (p - self.P_MID) / (self.P_HIGH - self.P_MID)
                n_high = round(n * ratio)
                n_mid = n - n_high
                n_low = 0
            else:
                n_high = n
                n_mid = 0
                n_low = 0

        n_low = max(0, n_low)
        n_mid = max(0, n_mid)
        n_high = max(0, n_high)
        
        return int(n_low), int(n_mid), int(n_high)

    def create_timeline(self, target_probability, total_tweets=100):
        n_low, n_mid, n_high = self._calculate_counts(target_probability, total_tweets)
        
        low_samples = random.choices(self.low_tweets, k=n_low) if n_low > 0 and self.low_tweets else []
        mid_samples = random.choices(self.mid_tweets, k=n_mid) if n_mid > 0 and self.mid_tweets else []
        high_samples = random.choices(self.high_tweets, k=n_high) if n_high > 0 and self.high_tweets else []

        timeline = []
        timeline.extend([{'text': clean_text_line(t), 'source': 'Low Stress', 'stress': self.P_LOW} for t in low_samples])
        timeline.extend([{'text': clean_text_line(t), 'source': 'Mid Stress', 'stress': self.P_MID} for t in mid_samples])
        timeline.extend([{'text': clean_text_line(t), 'source': 'High Stress', 'stress': self.P_HIGH} for t in high_samples])

        random.shuffle(timeline)

        actual_stress_points = sum(t['stress'] for t in timeline)
        actual_prob = actual_stress_points / len(timeline) if timeline else 0
        
        return timeline, actual_prob

# CSVファイルのパス設定
simulator = TwitterSimulator(
    low_stress_file=os.path.join(DATA_DIR, 'wrime-ver1_converted.csv'),
    mid_stress_file=os.path.join(DATA_DIR, 'all_merged.csv'),
    high_stress_file=os.path.join(DATA_DIR, 'output.csv')
)

@app.route('/')
def index():
    try:
        html_path = os.path.join(TEMPLATES_DIR, 'index.html')
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        return html_content, 200, {'Content-Type': 'text/html; charset=utf-8'}
    except Exception as e:
        return f"Error loading template: {str(e)}", 500

@app.route('/api/timeline', methods=['GET'])
def get_timeline():
    try:
        probability_percent = float(request.args.get('probability', '25'))
        target_probability = probability_percent / 100.0
        timeline, actual_prob = simulator.create_timeline(target_probability=target_probability, total_tweets=100)
        
        return jsonify({
            'success': True, 
            'timeline': timeline, 
            'target_probability': target_probability, 
            'actual_probability': actual_prob
        })
    except Exception as e:
        print(f"APIエラー: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/save_survey', methods=['POST'])
def save_survey():
    data = request.get_json()
    try:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        survey_data = {
            'session_id': data.get('sessionId'),
            'user_name': data.get('userName'),
            'target_probability': float(data.get('targetProbability', 0)),
            'actual_probability': float(data.get('actualProbability', 0)),
            'survey_interval': data.get('interval', ''),
            'stress_level_vas': int(data.get('stressLevel', 0)),
            'timestamp': timestamp
        }

        # Supabaseに保存
        if supabase:
            try:
                result = supabase.table('survey_results').insert(survey_data).execute()
                print(f"Supabaseに保存成功: {survey_data}")
            except Exception as e:
                print(f"Supabase保存エラー: {e}")
                # エラーが発生しても処理は続行（フォールバック）
        else:
            print("警告: Supabaseが設定されていないため、データは保存されませんでした。")

        return jsonify({'success': True, 'message': 'Result saved to database.'})
    except Exception as e:
        print(f"アンケート保存エラー: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# Vercel用のエントリーポイント
# Vercelは自動的にappを検出します

