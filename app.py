import os
import json
import hmac
import hashlib
import urllib.parse
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from functools import wraps
from datetime import datetime, timedelta

from config import Config
from database import (
    get_user_stats, get_habits, get_goals, 
    get_achievements, get_library_articles, get_shop_items,
    get_user, update_user
)

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY

# Токен твоего бота
BOT_TOKEN = "8534219584:AAHW2T8MTmoR3dJN_bQDtru49lUSx401QqA"

def check_telegram_authorization(init_data: str) -> bool:
    """Проверяет подпись данных от Telegram"""
    try:
        parsed_data = urllib.parse.parse_qs(init_data)
        hash_value = parsed_data.get('hash', [''])[0]
        
        data_check_list = []
        for key in sorted(parsed_data.keys()):
            if key != 'hash':
                data_check_list.append(f"{key}={parsed_data[key][0]}")
        data_check_string = '\n'.join(data_check_list)
        
        secret_key = hashlib.sha256(BOT_TOKEN.encode()).digest()
        
        hmac_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return hmac_hash == hash_value
    except Exception as e:
        print(f"Auth error: {e}")
        return False

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def utility_processor():
    def format_date(date_str):
        if not date_str:
            return ''
        try:
            dt = datetime.fromisoformat(date_str)
            return dt.strftime('%d.%m.%Y')
        except:
            return date_str
    
    def format_number(num):
        if num >= 1000000:
            return f"{num/1000000:.1f}M"
        elif num >= 1000:
            return f"{num/1000:.1f}K"
        return str(num)
    
    return dict(format_date=format_date, format_number=format_number)

@app.route('/')
def index():
    # Получаем данные от Telegram Web App
    init_data = request.args.get('tgWebAppData', '')
    
    if init_data and check_telegram_authorization(init_data):
        try:
            parsed = urllib.parse.parse_qs(init_data)
            user_data = json.loads(parsed.get('user', ['{}'])[0])
            user_id = user_data.get('id')
            first_name = user_data.get('first_name', 'Пользователь')
            username = user_data.get('username', '')
            photo_url = user_data.get('photo_url', '')
            
            session['user_id'] = user_id
            session['user_name'] = first_name
            session['username'] = username
            session['photo_url'] = photo_url
            
            return redirect(url_for('home'))
        except Exception as e:
            print(f"Error parsing user data: {e}")
    
    return render_template('index.html')

@app.route('/home')
@login_required
def home():
    """Главная страница с описанием"""
    user_id = session['user_id']
    data = get_user_stats(user_id)
    return render_template('home.html', **data)

@app.route('/library')
@login_required
def library():
    """Библиотека знаний"""
    user_id = session['user_id']
    library_data = get_library_articles(user_id)
    return render_template('library.html', **library_data)

@app.route('/shop')
@login_required
def shop():
    """Магазин"""
    user_id = session['user_id']
    shop_data = get_shop_items(user_id)
    return render_template('shop.html', **shop_data)

@app.route('/stats')
@login_required
def stats():
    """Статистика"""
    user_id = session['user_id']
    data = get_user_stats(user_id)
    return render_template('stats.html', **data)

@app.route('/achievements')
@login_required
def achievements():
    """Достижения"""
    user_id = session['user_id']
    achievements_list = get_achievements(user_id)
    return render_template('achievements.html', achievements=achievements_list)

@app.route('/profile')
@login_required
def profile():
    """Профиль пользователя"""
    user_id = session['user_id']
    data = get_user_stats(user_id)
    data['username'] = session.get('username', '')
    data['photo_url'] = session.get('photo_url', '')
    return render_template('profile.html', **data)

@app.route('/share')
@login_required
def share():
    """Поделиться прогрессом"""
    user_id = session['user_id']
    data = get_user_stats(user_id)
    text = f" Мой прогресс в HabitMaster Pro!\n\n"
    text += f" Уровень: {data['user']['level']}\n"
    text += f" XP: {data['user']['xp']}\n"
    text += f" Серия: {data['user']['current_streak']} дней\n"
    text += f" Выполнено: {data['stats']['total_completed']}\n"
    text += f" Достижений: {data['stats']['achievements']}"
    
    return jsonify({'text': text})

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/api/stats/<int:user_id>')
@login_required
def api_stats(user_id):
    if user_id != session['user_id']:
        return jsonify({'error': 'Access denied'}), 403
    data = get_user_stats(user_id)
    return jsonify(data)

if __name__ == '__main__':
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
