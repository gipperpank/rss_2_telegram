import feedparser
import requests
import time
import json
import os
from datetime import datetime

# Импортируем настройки из config.py
try:
    from config import BOT_TOKEN, CHAT_IDS, RSS_FEEDS, KEYWORDS, BOT_SETTINGS
except ImportError:
    print("Ошибка: Файл config.py не найден!")
    exit(1)

# Используем настройки из конфига
STATE_FILE = BOT_SETTINGS['state_file']
REQUEST_TIMEOUT = BOT_SETTINGS['request_timeout']
RETRY_ATTEMPTS = BOT_SETTINGS['retry_attempts']
DELAY_BETWEEN_MESSAGES = BOT_SETTINGS['delay_between_messages']

def load_state():
    """Загружает состояние из файла"""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Ошибка загрузки состояния: {e}")
    return {}

def save_state(state):
    """Сохраняет состояние в файл"""
    try:
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        print("Состояние сохранено")
    except Exception as e:
        print(f"Ошибка сохранения состояния: {e}")

def check_keywords(text, entry):
    """Проверяет ключевые слова в тексте"""
    text_lower = text.lower()
    
    # Проверка исключающих слов
    for exclude_word in KEYWORDS.get('exclude', []):
        if exclude_word.lower() in text_lower:
            return False
    
    # Проверка включающих слов (если список не пустой)
    include_words = KEYWORDS.get('include', [])
    if include_words:
        for include_word in include_words:
            if include_word.lower() in text_lower:
                return True
        return False
    
    return True

def get_new_entries(feed_url, feed_name, last_post_time):
    """Получает новые записи из RSS-ленты"""
    print(f"[{datetime.now()}] Проверяем {feed_name}...")
    entries = []
    
    try:
        feed = feedparser.parse(feed_url)
        
        for entry in feed.entries:
            # Получаем время публикации
            if hasattr(entry, 'published_parsed'):
                published_time = time.mktime(entry.published_parsed)
            else:
                published_time = time.time()
            
            # Если это первая проверка, берем только последнюю запись
            if last_post_time == 0:
                entries.append(entry)
                return entries, published_time
            
            # Если запись новее последней сохраненной
            if published_time > last_post_time:
                entries.append(entry)
            else:
                # Записи идут от новых к старым, поэтому можно прерваться
                break
                
        # Находим время самой свежей записи
        latest_time = last_post_time
        if entries:
            if hasattr(entries[0], 'published_parsed'):
                latest_time = time.mktime(entries[0].published_parsed)
            else:
                latest_time = time.time()
                
    except Exception as e:
        print(f"Ошибка при парсинге {feed_name}: {e}")
        latest_time = last_post_time
    
    return entries, latest_time

def send_telegram_message(message, feed_name, chat_id):
    """Отправляет сообщение в Telegram"""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    
    data = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }
    
    for attempt in range(RETRY_ATTEMPTS):
        try:
            response = requests.post(url, data=data, timeout=REQUEST_TIMEOUT)
            if response.status_code == 200:
                print(f"✓ [{feed_name}] Сообщение отправлено в чат {chat_id}")
                return True
            else:
                print(f"✗ [{feed_name}] Ошибка отправки: {response.status_code}")
                if attempt < RETRY_ATTEMPTS - 1:
                    time.sleep(2)
        except Exception as e:
            print(f"✗ [{feed_name}] Ошибка сети: {e}")
            if attempt < RETRY_ATTEMPTS - 1:
                time.sleep(2)
    
    return False

def create_message(entry, feed_name):
    """Создает сообщение из записи RSS"""
    title = entry.title
    link = entry.link
    summary = getattr(entry, 'summary', '')
    
    if summary:
        # Очищаем HTML теги из описания
        import re
        summary = re.sub('<[^<]+?>', '', summary)
        summary = summary[:300] + "..." if len(summary) > 300 else summary
    else:
        summary = ""

    # Добавляем источник в сообщение
    message = f"📰 <b>{feed_name}</b>\n\n"
    message += f"<b>{title}</b>\n\n"
    if summary:
        message += f"{summary}\n\n"
    message += f"🔗 <a href='{link}'>Читать далее</a>"
    
    return message

def check_single_feed(feed_url, feed_config, state):
    """Проверяет одну RSS-ленту на новые записи"""
    current_time = time.time()
    feed_name = feed_config['name']
    
    # Проверяем, нужно ли проверять эту ленту
    time_since_last_check = current_time - feed_config['last_check']
    if time_since_last_check < feed_config['interval']:
        return state
    
    # Получаем время последней новости из состояния
    last_post_time = state.get(feed_url, 0)
    
    # Получаем новые записи
    new_entries, latest_time = get_new_entries(feed_url, feed_name, last_post_time)
    
    # Отправляем новые записи во все чаты
    for entry in reversed(new_entries):
        # Проверяем ключевые слова
        entry_text = f"{entry.title} {getattr(entry, 'summary', '')}"
        if not check_keywords(entry_text, entry):
            print(f"✗ [{feed_name}] Пропущено по фильтру ключевых слов: {entry.title[:50]}...")
            continue
            
        message = create_message(entry, feed_name)
        
        # Отправляем во все указанные чаты
        for chat_id in CHAT_IDS:
            send_telegram_message(message, feed_name, chat_id)
            time.sleep(DELAY_BETWEEN_MESSAGES)
    
    # Обновляем состояние
    if new_entries:
        state[feed_url] = latest_time
    
    # Обновляем время последней проверки
    feed_config['last_check'] = current_time
    
    return state

def check_feeds(state):
    """Проверяет все RSS-ленты на новые записи"""
    print(f"\n[{datetime.now()}] Начинаем проверку RSS...")
    
    updated_state = state.copy()
    
    for feed_url, feed_config in RSS_FEEDS.items():
        updated_state = check_single_feed(feed_url, feed_config, updated_state)
    
    return updated_state

def print_status():
    """Выводит статус лент"""
    print("\n" + "="*50)
    print("Статус RSS-лент:")
    print("="*50)
    
    for feed_url, feed_config in RSS_FEEDS.items():
        feed_name = feed_config['name']
        interval = feed_config['interval'] // 60
        last_check = feed_config['last_check']
        
        if last_check == 0:
            status = "Еще не проверялась"
        else:
            time_since_check = (time.time() - last_check) // 60
            next_check = max(0, (feed_config['interval'] - (time.time() - last_check)) // 60)
            status = f"Проверялась {time_since_check:.0f} мин. назад, след. через {next_check:.0f} мин."
        
        print(f"📡 {feed_name}")
        print(f"   Интервал: {interval} мин.")
        print(f"   Статус: {status}")
        print()

def main():
    """Основная функция"""
    print("=" * 50)
    print(f"Отслеживается источников: {len(RSS_FEEDS)}")
    print(f"Отправка в чатов: {len(CHAT_IDS)}")
    print("Сохраняет состояние между запусками")
    print("Разные интервалы для разных лент")
    print("Для остановки нажмите Ctrl+C")
    print("=" * 50)
    
    # Загружаем состояние
    state = load_state()
    print("Состояние загружено")
    
    # Инициализируем время последней проверки для лент
    current_time = time.time()
    for feed_config in RSS_FEEDS.values():
        if feed_config['last_check'] == 0:
            feed_config['last_check'] = current_time - feed_config['interval'] + 10
    
    # Основной цикл
    while True:
        try:
            # Проверяем все ленты
            state = check_feeds(state)
            
            # Сохраняем состояние
            save_state(state)
            
            # Выводим статус
            print_status()
            
            # Ждем 1 минуту перед следующей проверкой
            print("Ожидание 1 минуту...")
            time.sleep(60)
            
        except KeyboardInterrupt:
            print("\nСохранение состояния и выход...")
            save_state(state)
            print("Бот остановлен")
            break
        except Exception as e:
            print(f"Неожиданная ошибка: {e}")
            time.sleep(60)

# Запуск программы
if __name__ == "__main__":
    main()