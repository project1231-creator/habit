import sqlite3
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional
import os

def get_db():
    """Получение соединения с БД"""
    # Сначала пробуем локальный путь для Render
    db_path = os.path.join(os.path.dirname(__file__), 'habitmaster.db')
    
    # Если файла нет, пробуем путь к боту (для локальной разработки)
    if not os.path.exists(db_path):
        bot_path = r'C:\botprototype\habitmaster.db'
        if os.path.exists(bot_path):
            db_path = bot_path
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_user(user_id: int) -> Dict:
    """Получить данные пользователя"""
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = c.fetchone()
        return dict(user) if user else {}

def update_user(user_id: int, **kwargs) -> bool:
    """Обновить данные пользователя"""
    if not kwargs:
        return False
    
    with get_db() as conn:
        c = conn.cursor()
        sets = []
        values = []
        
        for key, value in kwargs.items():
            if value is not None:
                sets.append(f"{key} = ?")
                values.append(value)
        
        if not sets:
            return False
        
        query = f"UPDATE users SET {', '.join(sets)} WHERE user_id = ?"
        values.append(user_id)
        
        c.execute(query, values)
        conn.commit()
        return c.rowcount > 0

def get_user_stats(user_id: int) -> Dict:
    """Получить статистику пользователя"""
    with get_db() as conn:
        c = conn.cursor()
        stats = {}
        
        # Основная информация о пользователе
        c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = c.fetchone()
        if not user:
            return {}
        user = dict(user)
        
        # Количество привычек
        c.execute('SELECT COUNT(*) as cnt FROM habits WHERE user_id = ?', (user_id,))
        stats['total_habits'] = c.fetchone()['cnt']
        
        # Количество выполнений
        c.execute('SELECT COUNT(*) as cnt FROM completions WHERE user_id = ?', (user_id,))
        stats['total_completed'] = c.fetchone()['cnt']
        
        # Количество целей
        c.execute('SELECT COUNT(*) as cnt FROM goals WHERE user_id = ? AND status = "active"', (user_id,))
        stats['active_goals'] = c.fetchone()['cnt']
        
        c.execute('SELECT COUNT(*) as cnt FROM goals WHERE user_id = ? AND status = "completed"', (user_id,))
        stats['completed_goals'] = c.fetchone()['cnt']
        
        # Достижения
        c.execute('SELECT COUNT(*) as cnt FROM achievements WHERE user_id = ?', (user_id,))
        stats['achievements'] = c.fetchone()['cnt']
        
        # Рефералы
        c.execute('SELECT COUNT(*) as cnt FROM referrals WHERE referrer_id = ?', (user_id,))
        stats['referrals'] = c.fetchone()['cnt']
        
        # Статистика за все время по дням
        c.execute('''
            SELECT date, habits_completed FROM daily_stats 
            WHERE user_id = ?
            ORDER BY date DESC
            LIMIT 30
        ''', (user_id,))
        stats['daily_stats'] = [dict(row) for row in c.fetchall()]
        
        # Статистика по неделям
        month_ago = (date.today() - timedelta(days=30)).isoformat()
        c.execute('''
            SELECT strftime('%W', date) as week, SUM(habits_completed) as total
            FROM daily_stats 
            WHERE user_id = ? AND date >= ?
            GROUP BY week
            ORDER BY week
        ''', (user_id, month_ago))
        stats['weekly_stats'] = [dict(row) for row in c.fetchall()]
        
        # Статистика по категориям
        c.execute('''
            SELECT h.category, COUNT(*) as count
            FROM completions c
            JOIN habits h ON c.habit_id = h.id
            WHERE h.user_id = ?
            GROUP BY h.category
            ORDER BY count DESC
        ''', (user_id,))
        stats['category_stats'] = [dict(row) for row in c.fetchall()]
        
        return {'user': user, 'stats': stats}

def get_habits(user_id: int) -> List[Dict]:
    """Получить привычки пользователя"""
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT * FROM habits 
            WHERE user_id = ? AND is_archived = 0 
            ORDER BY position
        ''', (user_id,))
        return [dict(row) for row in c.fetchall()]

def get_goals(user_id: int) -> List[Dict]:
    """Получить цели пользователя"""
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT * FROM goals 
            WHERE user_id = ? AND archived = 0 
            ORDER BY created_at DESC
        ''', (user_id,))
        return [dict(row) for row in c.fetchall()]

def get_achievements(user_id: int) -> List[Dict]:
    """Получить достижения пользователя"""
    ACHIEVEMENTS = [
        {"id": 1, "name": " Новичок", "desc": "Создай первую привычку", "icon": ""},
        {"id": 2, "name": " Стабильный", "desc": "7 дней подряд", "icon": ""},
        {"id": 3, "name": " Марафонец", "desc": "30 дней подряд", "icon": ""},
        {"id": 4, "name": " Целеустремленный", "desc": "100 выполнений", "icon": ""},
        {"id": 5, "name": " Бегун", "desc": "Пробежать 100 км", "icon": ""},
        {"id": 6, "name": " Качок", "desc": "100 тренировок", "icon": ""},
        {"id": 7, "name": " Аквамарин", "desc": "500 стаканов воды", "icon": ""},
        {"id": 8, "name": " Йог", "desc": "50 медитаций", "icon": ""},
        {"id": 9, "name": " Соня", "desc": "100 дней здорового сна", "icon": ""},
        {"id": 10, "name": " Книголюб", "desc": "Прочитать 10 книг", "icon": ""},
        {"id": 11, "name": " Чемпион", "desc": "Победить в челлендже", "icon": ""},
        {"id": 12, "name": " Легенда", "desc": "50 уровень", "icon": ""},
    ]
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT achievement_id FROM achievements WHERE user_id = ?', (user_id,))
        earned = {row['achievement_id'] for row in c.fetchall()}
        
        result = []
        for ach in ACHIEVEMENTS:
            result.append({**ach, 'earned': ach['id'] in earned})
        return result

def get_library_articles(user_id: int) -> Dict:
    """Получить статьи из библиотеки"""
    KNOWLEDGE_BASE = {
        "fundamentals": {
            "name": " Фундамент",
            "icon": "",
            "articles": [
                {"title": "Сон  точка возврата", "content": "Сон важнее всего. Недосып снижает IQ на 10-15 пунктов. Норма сна: 7-9 часов.", "read_time": "5 мин"},
                {"title": "Еда как топливо", "content": "Избегай сахарных качелей. Ешь белок, клетчатку, полезные жиры. Пей 1.5-2л воды.", "read_time": "4 мин"},
                {"title": "Вода и гидратация", "content": "Вода необходима для всех процессов в организме. Пей равномерно в течение дня.", "read_time": "3 мин"},
            ]
        },
        "habits": {
            "name": " Привычки",
            "icon": "",
            "articles": [
                {"title": "Петля привычки", "content": "Триггер  Действие  Награда. Меняй действие, оставляя триггер и награду.", "read_time": "6 мин"},
                {"title": "Система минимума", "content": "Делай маленькие действия: 1 страница, 1 отжимание, 3 вдоха. Главное - начать.", "read_time": "4 мин"},
                {"title": "21 день миф", "content": "На самом деле привычка формируется от 18 до 254 дней. Не бойся срывов.", "read_time": "5 мин"},
            ]
        },
        "productivity": {
            "name": " Продуктивность",
            "icon": "",
            "articles": [
                {"title": "Метод Помодоро", "content": "25 минут работы, 5 минут отдыха. После 4 циклов - большой перерыв 15-30 мин.", "read_time": "4 мин"},
                {"title": "Матрица Эйзенхауэра", "content": "Важно/срочно  делай сразу. Важно/не срочно  планируй. Не важно/срочно  делегируй.", "read_time": "5 мин"},
                {"title": "Правило двух минут", "content": "Если дело занимает меньше 2 минут - сделай его сразу.", "read_time": "3 мин"},
            ]
        },
        "motivation": {
            "name": " Мотивация",
            "icon": "",
            "articles": [
                {"title": "Как не бросать", "content": "Фокусируйся на системе, а не на цели. Наслаждайся процессом.", "read_time": "5 мин"},
                {"title": "Визуализация успеха", "content": "Представляй себя уже достигшим цели. Это программирует мозг на успех.", "read_time": "4 мин"},
                {"title": "Сила привычек", "content": "Твоя жизнь - это сумма твоих привычек. Меняй привычки - меняй жизнь.", "read_time": "6 мин"},
            ]
        },
    }
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT article_id FROM reading_progress WHERE user_id = ?', (user_id,))
        read = {row['article_id'] for row in c.fetchall()}
        
        c.execute('SELECT article_id FROM favorite_articles WHERE user_id = ?', (user_id,))
        favorites = {row['article_id'] for row in c.fetchall()}
        
        categories = []
        for cat_key, category in KNOWLEDGE_BASE.items():
            articles = []
            for article in category['articles']:
                articles.append({
                    **article,
                    'read': article['title'] in read,
                    'favorite': article['title'] in favorites
                })
            categories.append({
                'key': cat_key,
                'name': category['name'],
                'icon': category['icon'],
                'articles': articles
            })
        
        # Статистика чтения
        total_articles = sum(len(cat['articles']) for cat in KNOWLEDGE_BASE.values())
        read_count = len(read)
        
        return {
            'categories': categories,
            'total_articles': total_articles,
            'read_count': read_count,
            'progress': (read_count / total_articles * 100) if total_articles > 0 else 0
        }

def get_shop_items(user_id: int) -> Dict:
    """Получить товары магазина"""
    SHOP_ITEMS = [
        {"id": 1, "name": " Темная тема", "price": 500, "icon": "", "desc": "Эксклюзивная темная тема для профиля", "type": "cosmetic"},
        {"id": 2, "name": " Детальная статистика", "price": 300, "icon": "", "desc": "Расширенные графики и аналитика", "type": "feature"},
        {"id": 3, "name": " Умножитель опыта x2", "price": 800, "icon": "", "desc": "24 часа двойного опыта", "type": "booster", "duration": "24ч"},
        {"id": 4, "name": " Защита серии", "price": 400, "icon": "", "desc": "Защити свою серию от сброса (3 шт)", "type": "booster", "uses": 3},
        {"id": 5, "name": " Премиум рамка", "price": 600, "icon": "", "desc": "Золотая рамка для профиля", "type": "cosmetic"},
        {"id": 6, "name": " Кристалл удачи", "price": 200, "icon": "", "desc": "Случайный приз от 50 до 500 монет", "type": "lootbox"},
        {"id": 7, "name": " Своя иконка", "price": 350, "icon": "", "desc": "Уникальная иконка для профиля", "type": "cosmetic"},
        {"id": 8, "name": " Энергетик", "price": 150, "icon": "", "desc": "+50 XP мгновенно", "type": "consumable"},
    ]
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT coins FROM users WHERE user_id = ?', (user_id,))
        user = c.fetchone()
        coins = user['coins'] if user else 0
        
        c.execute('SELECT item_id FROM purchases WHERE user_id = ?', (user_id,))
        purchased = {row['item_id'] for row in c.fetchall()}
        
        items = []
        for item in SHOP_ITEMS:
            items.append({
                **item,
                'can_afford': coins >= item['price'],
                'purchased': item['id'] in purchased
            })
        
        # Рекомендуемые товары (те, что можно купить)
        recommended = [item for item in items if not item['purchased'] and item['can_afford']][:3]
        
        return {
            'items': items,
            'user_coins': coins,
            'recommended': recommended
        }
