import pandas as pd
import random
import os
import json
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
import re
from supabase import create_client, Client
from dotenv import load_dotenv

# .envファイルを読み込む（ローカル開発用）
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(BASE_DIR, '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)
    print(f".envファイルを読み込みました: {env_path}")
else:
    print(".envファイルが見つかりません。環境変数から読み込みます。")

app = Flask(__name__)
CORS(app)

# --- Base Directory Setup ---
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
                import traceback
                error_detail = traceback.format_exc()
                print(f"Supabase保存エラー: {e}")
                print(f"エラー詳細:\n{error_detail}")
                # エラーが発生しても処理は続行（フォールバック）
        else:
            print("警告: Supabaseが設定されていないため、データは保存されませんでした。")

        return jsonify({'success': True, 'message': 'Result saved to database.'})
    except Exception as e:
        print(f"アンケート保存エラー: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin')
def admin():
    try:
        admin_path = os.path.join(TEMPLATES_DIR, 'admin.html')
        with open(admin_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        return html_content, 200, {'Content-Type': 'text/html; charset=utf-8'}
    except Exception as e:
        return f"Error loading admin template: {str(e)}", 500

@app.route('/api/admin/data', methods=['GET'])
def get_admin_data():
    """管理者画面用のデータ取得API"""
    if not supabase:
        return jsonify({'success': False, 'message': 'Supabaseが設定されていません'}), 500
    
    try:
        # 全データを取得
        response = supabase.table('survey_results').select('*').order('timestamp').execute()
        
        # Supabaseのレスポンスからデータを取得
        # Supabase Pythonクライアントのレスポンス形式に対応
        # APIResponseオブジェクトのdata属性から取得
        if hasattr(response, 'data'):
            all_data = response.data if response.data else []
        elif hasattr(response, 'model_dump'):
            dumped = response.model_dump()
            all_data = dumped.get('data', []) if isinstance(dumped, dict) else []
        elif isinstance(response, dict) and 'data' in response:
            all_data = response['data']
        elif isinstance(response, list):
            all_data = response
        else:
            # レスポンスオブジェクトを文字列に変換してデバッグ
            print(f"Supabaseレスポンスの型: {type(response)}")
            print(f"Supabaseレスポンスの属性: {[attr for attr in dir(response) if not attr.startswith('_')]}")
            all_data = []
        
        if not all_data:
            return jsonify({
                'success': True,
                'data': [],
                'statistics': {},
                'interval_differences': {},
                'message': 'データがありません'
            })
        
        # 統計情報を計算
        statistics = calculate_statistics(all_data)
        
        # 各interval間の差を計算
        interval_differences = calculate_interval_differences(all_data)
        
        # ストレス密度別の統計
        stress_density_stats = calculate_stress_density_statistics(all_data)
        
        # 参加者別の統計
        participant_stats = calculate_participant_statistics(all_data)
        
        # 時系列データ
        time_series_data = calculate_time_series_data(all_data)
        
        return jsonify({
            'success': True,
            'data': all_data,
            'statistics': statistics,
            'interval_differences': interval_differences,
            'stress_density_stats': stress_density_stats,
            'participant_stats': participant_stats,
            'time_series_data': time_series_data
        })
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"管理者データ取得エラー: {e}")
        print(f"エラー詳細:\n{error_detail}")
        return jsonify({
            'success': False, 
            'message': str(e),
            'error_type': type(e).__name__,
            'error_detail': error_detail
        }), 500

def calculate_statistics(data):
    """基本的な統計情報を計算"""
    if not data:
        return {}
    
    stress_levels = [item['stress_level_vas'] for item in data]
    
    return {
        'total_records': len(data),
        'total_sessions': len(set(item['session_id'] for item in data)),
        'total_participants': len(set(item['user_name'] for item in data)),
        'stress_level': {
            'mean': sum(stress_levels) / len(stress_levels) if stress_levels else 0,
            'median': sorted(stress_levels)[len(stress_levels) // 2] if stress_levels else 0,
            'min': min(stress_levels) if stress_levels else 0,
            'max': max(stress_levels) if stress_levels else 0,
            'std': calculate_std(stress_levels) if stress_levels else 0
        }
    }

def calculate_std(values):
    """標準偏差を計算"""
    if not values:
        return 0
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    return variance ** 0.5

def calculate_interval_differences(data):
    """各survey_interval間の差を計算"""
    # セッションごとにデータをグループ化
    sessions = {}
    for item in data:
        session_id = item['session_id']
        if session_id not in sessions:
            sessions[session_id] = {}
        sessions[session_id][item['survey_interval']] = item['stress_level_vas']
    
    # 各interval間の差を計算
    intervals = ['pre_experiment', 'post_warmup', '5_min', '10_min', '15_min']
    differences = {}
    
    # 各intervalの平均値を計算
    interval_means = {}
    for interval in intervals:
        values = [item['stress_level_vas'] for item in data if item['survey_interval'] == interval]
        interval_means[interval] = sum(values) / len(values) if values else 0
    
    # 連続するinterval間の差を計算
    for i in range(len(intervals) - 1):
        current = intervals[i]
        next_interval = intervals[i + 1]
        diff_key = f"{current}_to_{next_interval}"
        differences[diff_key] = {
            'from': current,
            'to': next_interval,
            'mean_difference': interval_means[next_interval] - interval_means[current],
            'from_mean': interval_means[current],
            'to_mean': interval_means[next_interval]
        }
    
    # pre_experimentから各intervalへの差も計算
    base_interval = 'pre_experiment'
    for interval in intervals[1:]:
        diff_key = f"{base_interval}_to_{interval}"
        differences[diff_key] = {
            'from': base_interval,
            'to': interval,
            'mean_difference': interval_means[interval] - interval_means[base_interval],
            'from_mean': interval_means[base_interval],
            'to_mean': interval_means[interval]
        }
    
    # セッション単位での差も計算
    session_differences = []
    for session_id, session_data in sessions.items():
        if all(interval in session_data for interval in intervals):
            # セッションIDからuser_nameを取得
            session_user = next((item['user_name'] for item in data if item['session_id'] == session_id), 'Unknown')
            session_diff = {
                'session_id': session_id,
                'user_name': session_user,
                'pre_to_post_warmup': session_data['post_warmup'] - session_data['pre_experiment'],
                'post_warmup_to_5min': session_data['5_min'] - session_data['post_warmup'],
                '5min_to_10min': session_data['10_min'] - session_data['5_min'],
                '10min_to_15min': session_data['15_min'] - session_data['10_min'],
                'pre_to_15min': session_data['15_min'] - session_data['pre_experiment']
            }
            session_differences.append(session_diff)
    
    differences['session_level'] = session_differences
    
    return differences

def calculate_stress_density_statistics(data):
    """ストレス密度別の統計を計算"""
    density_groups = {}
    
    for item in data:
        density = item['target_probability']
        if density not in density_groups:
            density_groups[density] = []
        density_groups[density].append(item)
    
    stats = {}
    for density, items in density_groups.items():
        stress_levels = [item['stress_level_vas'] for item in items]
        interval_stats = {}
        
        for interval in ['pre_experiment', 'post_warmup', '5_min', '10_min', '15_min']:
            interval_items = [item for item in items if item['survey_interval'] == interval]
            if interval_items:
                interval_stress = [item['stress_level_vas'] for item in interval_items]
                interval_stats[interval] = {
                    'mean': sum(interval_stress) / len(interval_stress),
                    'count': len(interval_stress),
                    'min': min(interval_stress),
                    'max': max(interval_stress)
                }
        
        stats[density] = {
            'total_records': len(items),
            'sessions': len(set(item['session_id'] for item in items)),
            'interval_stats': interval_stats,
            'overall_mean': sum(stress_levels) / len(stress_levels) if stress_levels else 0
        }
    
    return stats

def calculate_participant_statistics(data):
    """参加者別の統計を計算"""
    participant_groups = {}
    
    for item in data:
        user_name = item['user_name']
        if user_name not in participant_groups:
            participant_groups[user_name] = []
        participant_groups[user_name].append(item)
    
    stats = {}
    for user_name, items in participant_groups.items():
        sessions = {}
        for item in items:
            session_id = item['session_id']
            if session_id not in sessions:
                sessions[session_id] = []
            sessions[session_id].append(item)
        
        session_stats = []
        for session_id, session_items in sessions.items():
            stress_levels = [item['stress_level_vas'] for item in session_items]
            session_stats.append({
                'session_id': session_id,
                'target_probability': session_items[0]['target_probability'],
                'mean_stress': sum(stress_levels) / len(stress_levels) if stress_levels else 0,
                'min_stress': min(stress_levels) if stress_levels else 0,
                'max_stress': max(stress_levels) if stress_levels else 0,
                'records': len(session_items)
            })
        
        stats[user_name] = {
            'total_sessions': len(sessions),
            'total_records': len(items),
            'sessions': session_stats
        }
    
    return stats

def calculate_time_series_data(data):
    """時系列データを計算"""
    # 日付ごとにグループ化
    date_groups = {}
    
    for item in data:
        # timestampから日付を抽出
        timestamp = item.get('timestamp', '')
        if timestamp:
            date = timestamp.split(' ')[0] if ' ' in timestamp else timestamp[:10]
            if date not in date_groups:
                date_groups[date] = []
            date_groups[date].append(item)
    
    time_series = []
    for date in sorted(date_groups.keys()):
        items = date_groups[date]
        stress_levels = [item['stress_level_vas'] for item in items]
        time_series.append({
            'date': date,
            'mean_stress': sum(stress_levels) / len(stress_levels) if stress_levels else 0,
            'count': len(items),
            'sessions': len(set(item['session_id'] for item in items))
        })
    
    return time_series

# Vercel用のエントリーポイント
# Vercelは自動的にappを検出します

# ローカル開発用の起動コード
if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
