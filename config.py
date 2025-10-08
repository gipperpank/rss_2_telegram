# config.py
import json

# Настройки Telegram Bot
BOT_TOKEN = "00000000000000000000000000000000000000000000000000000000"

# Список чатов для отправки сообщений (можно несколько)
CHAT_IDS = [
    "0000000000",  # Основной канал/чат
    "0000000000"   # Резервный канал/чат
]

# RSS-ленты с разными интервалами проверки (в секундах)
RSS_FEEDS = {
    'https://': {
        'name': 'Еженедельный план работы Гордумы',
        'interval': 300,  # 5 минут
        'last_check': 0
    },
    'https://': {
        'name': 'Заседания Гордумы',
        'interval': 3600,  # час
        'last_check': 0
    },
    'https://': {
        'name': 'Новости Гордумы',
        'interval': 3600,  # час
        'last_check': 0
    },
    'https://': {
        'name': 'Новости Администрации',
        'interval': 3600,  # час
        'last_check': 0
    },
    'http://': {
        'name': 'Новости КЖКХ',
        'interval': 3600,  # час
        'last_check': 0
    },
    'https://': {
        'name': 'Новости МУ МВД',
        'interval': 3600,  # час
        'last_check': 0
    },
    'https://': {
        'name': 'Муниципальный район',
        'interval': 3600,  # час
        'last_check': 0
    },
    'https://': {
        'name': 'ЕДС', 
        'interval': 300,  # 5 минут
        'last_check': 0
    }
}

# Настройки фильтрации (опционально)
KEYWORDS = {
#   'include': ['технологии', 'искусственный интеллект', 'программирование'],
    'include': [],
#   'exclude': ['политика', 'криптовалюты']
    'exclude': []
}

# Общие настройки бота
BOT_SETTINGS = {
    'request_timeout': 10,
    'retry_attempts': 3,
    'delay_between_messages': 1,
    'state_file': "rss_bot_state.json"
}

def save_config():
    """Сохраняет конфигурацию в JSON файл (для бэкапа)"""
    config_data = {
        'bot_token': BOT_TOKEN,
        'chat_ids': CHAT_IDS,
        'rss_feeds': RSS_FEEDS,
        'keywords': KEYWORDS,
        'bot_settings': BOT_SETTINGS
    }
    
    try:
        with open('config_backup.json', 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
        print("Конфигурация сохранена в config_backup.json")
    except Exception as e:
        print(f"Ошибка сохранения конфигурации: {e}")

# Автоматически создаем бэкап при импорте
save_config()
