import pygame
import cv2
import math
import random
import sys
import os
import re
import json
import time
import threading
import shutil
from google import genai

# Ініціалізація Pygame
pygame.init()
pygame.font.init()

# Отримання роздільної здатності монітора для повного екрану
info_screen = pygame.display.Info()
WIDTH, HEIGHT = info_screen.current_w, info_screen.current_h

screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Cyber Menu with Live Japa Chat")
clock = pygame.time.Clock()

# Параметри паралаксу фону (рух відео за курсором)
BG_OVERSCAN = 1.08
BG_WIDTH = int(WIDTH * BG_OVERSCAN)
BG_HEIGHT = int(HEIGHT * BG_OVERSCAN)
BG_MARGIN_X = (BG_WIDTH - WIDTH) / 2
BG_MARGIN_Y = (BG_HEIGHT - HEIGHT) / 2
PARALLAX_EASE = 0.10
bg_offset_x = 0.0  # -1..1, згладжене положення курсора
bg_offset_y = 0.0

# UI (панелі, кнопки, текст) рухається РАЗОМ із фоном - той самий зсув, що й у відео
ui_offset_x = 0.0
ui_offset_y = 0.0

# Шрифти
font_chat = pygame.font.SysFont("monospace", 20, bold=True)
font_title = pygame.font.SysFont("monospace", 26, bold=True)
font_buttons = pygame.font.SysFont("monospace", 24, bold=True)
font_settings_btn = pygame.font.SysFont("monospace", 20, bold=True)

# =====================================================================
# Локалізація (УКР / АНГЛ / РУС) + збереження налаштувань, акаунтів
# =====================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# =====================================================================
# Звуки інтерфейсу: кнопки + відправлення повідомлення
# Файли лежать у assets/audio/. Pygame mixer підтримує Sound.play()
# для коротких SFX.
# =====================================================================
AUDIO_DIR = os.path.join(BASE_DIR, "assets", "audio")

try:
    pygame.mixer.set_num_channels(16)
except Exception:
    pass


def _find_audio_file(base_name):
    """Шукає SFX за назвою незалежно від розширення (wav/mp3/ogg)."""
    for ext in (".wav", ".mp3", ".ogg"):
        candidate = os.path.join(AUDIO_DIR, base_name + ext)
        if os.path.isfile(candidate):
            return candidate
    return None


def _load_sfx(base_name):
    """Завантажує SFX, не ламаючи програму, якщо файл ще не покладений у assets/audio."""
    path = _find_audio_file(base_name)
    if not os.path.isfile(path):
        print(f"SFX не знайдено: {path}")
        return None
    try:
        sound = pygame.mixer.Sound(path)
        sound.set_volume(0.55)
        return sound
    except Exception as e:
        print(f"Не вдалося завантажити SFX {path}: {e}")
        return None


button_click_sound = _load_sfx("denielcz-immersivecontrol-button-click-sound-463065")
message_notification_sound = _load_sfx("universfield-new-notification-07-210334")


def play_button_click():
    if button_click_sound is not None:
        try:
            button_click_sound.play()
        except Exception:
            pass


def play_message_notification():
    if message_notification_sound is not None:
        try:
            message_notification_sound.play()
        except Exception:
            pass
SETTINGS_FILE = os.path.join(BASE_DIR, "japap_settings.json")
AVATARS_DIR = os.path.join(BASE_DIR, "avatars")
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "screenshots")
BRIGHTNESS_LEVELS = [50, 65, 80, 100]
LANGUAGES = ["ukr", "eng", "rus"]
MAX_ACCOUNTS = 3

TRANSLATIONS = {
    "ukr": {
        "chat_button": "Чат",
        "settings_button": "Налаштування",
        "exit_button": "Вийти",
        "chat_title": "Japa Chat",
        "input_placeholder": "Введіть повідомлення...",
        "cooldown_msg": "Ви можете відправити нове повідомлення через {m} хв.",
        "sent_msg": "Повідомлення надіслано. Наступне можна відправити через 1 годину.",
        "system_connected": "Підключено до Japa Core...",
        "japa_greeting": "Привіт! Я на зв'язку. Напиши мені щось.",
        "api_key_error": "Помилка API-ключа!",
        "fetch_error": "Не вдалося отримати відповідь. {error}",
        "you_label": "Ви",
        "system_label": "Система",
        "japa_label": "Japa",
        "settings_title": "Налаштування",
        "brightness_label": "Яскравість",
        "language_label": "Мова",
        "back_button": "Назад",
        "menu_button": "Меню",
        "lang_ukr": "УКР",
        "lang_eng": "АНГЛ",
        "lang_rus": "РУС",
        "login_title": "Вхід",
        "login_username_label": "Логін",
        "login_password_label": "Пароль",
        "remember_password": "Запам'ятати пароль",
        "next_button": "Далі",
        "login_error_msg": "Невірний логін або пароль",
        "create_account_title": "Створити акаунт",
        "create_account_button": "Створити акаунт",
        "fields_required_error": "Заповніть логін і пароль",
        "search_placeholder": "Пошук",
        "select_chat_placeholder": "Оберіть чат, щоб почати переписку",
        "japa_subtitle": "AI асистент",
        "profile_button": "Профіль",
        "profile_title": "Профіль",
        "bio_label": "Про себе",
        "bio_placeholder": "Розкажіть про себе...",
        "change_avatar_button": "Змінити аватар",
        "switch_account_button": "Змінити акаунт",
        "accounts_title": "Акаунти",
        "add_account_button": "Додати акаунт",
        "max_accounts_error": "Досягнуто максимум акаунтів (3)",
        "username_taken_error": "Такий логін вже існує",
        "save_button": "Зберегти",
        "no_results": "Нічого не знайдено",
        "active_label": "Активний",
        "show_password": "Показати пароль",
        "delete_confirm_title": "Видалити акаунт {name}?",
        "yes_button": "Так",
        "no_button": "Ні",
        "invalid_username_error": "Логін: лише англ. літери та цифри (3-20 символів)",
        "invalid_password_chars_error": "Пароль: лише англ. літери та цифри, мінімум 8 символів",
        "invalid_password_complexity_error": "Пароль має містити і літери, і цифри",
        "notes_label": "Нотатки",
        "notes_subtitle": "Тільки для вас",
        "clear_button": "Очистити",
        "clear_notes_confirm_title": "Очистити всі нотатки?",
        "screenshot_label": "[Зображення]",
        "screenshot_button": "Прикріпити",
        "call_button": "Дзвінок",
        "call_status_self": "Дзвінок самому собі",
        "mic_on_label": "Мікрофон: увімк.",
        "mic_off_label": "Мікрофон: вимк.",
        "end_call_button": "Завершити",
    },
    "eng": {
        "chat_button": "Chat",
        "settings_button": "Settings",
        "exit_button": "Exit",
        "chat_title": "Japa Chat",
        "input_placeholder": "Type a message...",
        "cooldown_msg": "You can send a new message in {m} min.",
        "sent_msg": "Message sent. Next one available in 1 hour.",
        "system_connected": "Connected to Japa Core...",
        "japa_greeting": "Hi! I'm here. Write me something.",
        "api_key_error": "API key error!",
        "fetch_error": "Failed to get a response. {error}",
        "you_label": "You",
        "system_label": "System",
        "japa_label": "Japa",
        "settings_title": "Settings",
        "brightness_label": "Brightness",
        "language_label": "Language",
        "back_button": "Back",
        "menu_button": "Menu",
        "lang_ukr": "UKR",
        "lang_eng": "ENG",
        "lang_rus": "RUS",
        "login_title": "Login",
        "login_username_label": "Username",
        "login_password_label": "Password",
        "remember_password": "Remember password",
        "next_button": "Next",
        "login_error_msg": "Invalid username or password",
        "create_account_title": "Create account",
        "create_account_button": "Create account",
        "fields_required_error": "Fill in username and password",
        "search_placeholder": "Search",
        "select_chat_placeholder": "Select a chat to start messaging",
        "japa_subtitle": "AI assistant",
        "profile_button": "Profile",
        "profile_title": "Profile",
        "bio_label": "Bio",
        "bio_placeholder": "Tell about yourself...",
        "change_avatar_button": "Change avatar",
        "switch_account_button": "Switch account",
        "accounts_title": "Accounts",
        "add_account_button": "Add account",
        "max_accounts_error": "Maximum accounts reached (3)",
        "username_taken_error": "This username already exists",
        "save_button": "Save",
        "no_results": "No results found",
        "active_label": "Active",
        "show_password": "Show password",
        "delete_confirm_title": "Delete account {name}?",
        "yes_button": "Yes",
        "no_button": "No",
        "invalid_username_error": "Username: English letters and digits only (3-20 chars)",
        "invalid_password_chars_error": "Password: English letters and digits only, minimum 8 characters",
        "invalid_password_complexity_error": "Password must contain both letters and digits",
        "notes_label": "Notes",
        "notes_subtitle": "Only visible to you",
        "clear_button": "Clear",
        "clear_notes_confirm_title": "Clear all notes?",
        "screenshot_label": "[Image]",
        "screenshot_button": "Attach",
        "call_button": "Call",
        "call_status_self": "Calling yourself",
        "mic_on_label": "Microphone: on",
        "mic_off_label": "Microphone: off",
        "end_call_button": "End call",
    },
    "rus": {
        "chat_button": "Чат",
        "settings_button": "Настройки",
        "exit_button": "Выход",
        "chat_title": "Japa Chat",
        "input_placeholder": "Введите сообщение...",
        "cooldown_msg": "Вы можете отправить новое сообщение через {m} мин.",
        "sent_msg": "Сообщение отправлено. Следующее можно отправить через 1 час.",
        "system_connected": "Подключено к Japa Core...",
        "japa_greeting": "Привет! Я на связи. Напиши мне что-нибудь.",
        "api_key_error": "Ошибка API-ключа!",
        "fetch_error": "Не удалось получить ответ. {error}",
        "you_label": "Вы",
        "system_label": "Система",
        "japa_label": "Japa",
        "settings_title": "Настройки",
        "brightness_label": "Яркость",
        "language_label": "Язык",
        "back_button": "Назад",
        "menu_button": "Меню",
        "lang_ukr": "УКР",
        "lang_eng": "АНГЛ",
        "lang_rus": "РУС",
        "login_title": "Вход",
        "login_username_label": "Логин",
        "login_password_label": "Пароль",
        "remember_password": "Запомнить пароль",
        "next_button": "Далее",
        "login_error_msg": "Неверный логин или пароль",
        "create_account_title": "Создать аккаунт",
        "create_account_button": "Создать аккаунт",
        "fields_required_error": "Заполните логин и пароль",
        "search_placeholder": "Поиск",
        "select_chat_placeholder": "Выберите чат, чтобы начать переписку",
        "japa_subtitle": "AI ассистент",
        "profile_button": "Профиль",
        "profile_title": "Профиль",
        "bio_label": "О себе",
        "bio_placeholder": "Расскажите о себе...",
        "change_avatar_button": "Изменить аватар",
        "switch_account_button": "Сменить аккаунт",
        "accounts_title": "Аккаунты",
        "add_account_button": "Добавить аккаунт",
        "max_accounts_error": "Достигнут максимум аккаунтов (3)",
        "username_taken_error": "Такой логин уже существует",
        "save_button": "Сохранить",
        "no_results": "Ничего не найдено",
        "active_label": "Активный",
        "show_password": "Показать пароль",
        "delete_confirm_title": "Удалить аккаунт {name}?",
        "yes_button": "Да",
        "no_button": "Нет",
        "invalid_username_error": "Логин: только англ. буквы и цифры (3-20 символов)",
        "invalid_password_chars_error": "Пароль: только англ. буквы и цифры, минимум 8 символов",
        "invalid_password_complexity_error": "Пароль должен содержать и буквы, и цифры",
        "notes_label": "Заметки",
        "notes_subtitle": "Только для вас",
        "clear_button": "Очистить",
        "clear_notes_confirm_title": "Очистить все заметки?",
        "screenshot_label": "[Изображение]",
        "screenshot_button": "Прикрепить",
        "call_button": "Звонок",
        "call_status_self": "Звонок самому себе",
        "mic_on_label": "Микрофон: вкл.",
        "mic_off_label": "Микрофон: выкл.",
        "end_call_button": "Завершить",
    },
}

USERNAME_RE = re.compile(r'^[A-Za-z0-9]{3,20}$')
PASSWORD_CHARS_RE = re.compile(r'^[A-Za-z0-9]{8,30}$')


def is_valid_password_complexity(pw):
    return any(c.isalpha() for c in pw) and any(c.isdigit() for c in pw)


def ascii_alnum_filter(ch):
    return ch.isascii() and ch.isalnum()


def default_messages():
    return [
        {"sender": "system", "key": "system_connected", "params": {}, "literal": None, "image_path": None, "created_at": 0.0},
        {"sender": "japa", "key": "japa_greeting", "params": {}, "literal": None, "image_path": None, "created_at": 0.0},
    ]


def make_account(username, password):
    return {
        "username": username,
        "password": password,
        "bio": "",
        "avatar": "",
        "notes": "",
        "messages": default_messages(),
        "last_send_time": 0.0,
    }


def load_settings():
    defaults_language = "ukr"
    defaults_brightness = 100
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError, ValueError):
        data = {}

    language = data.get("language", defaults_language)
    if language not in LANGUAGES:
        language = defaults_language

    brightness = data.get("brightness", defaults_brightness)
    if brightness not in BRIGHTNESS_LEVELS:
        brightness = defaults_brightness

    raw_accounts = data.get("accounts")
    if not isinstance(raw_accounts, list):
        raw_accounts = []

    # Міграція зі старого однокористувацького формату
    if not raw_accounts and data.get("saved_username"):
        raw_accounts = [{
            "username": data.get("saved_username", ""),
            "password": data.get("saved_password", ""),
        }]

    clean_accounts = []
    for acc in raw_accounts[:MAX_ACCOUNTS]:
        if not isinstance(acc, dict) or not acc.get("username"):
            continue
        # Повідомлення з AI навмисно НЕ зберігаються між запусками - завжди
        # починаємо з чистого чату, щоб не роздувати файл налаштувань.
        clean_accounts.append({
            "username": acc.get("username", ""),
            "password": acc.get("password", ""),
            "bio": acc.get("bio", ""),
            "avatar": acc.get("avatar", ""),
            "notes": acc.get("notes", ""),
            "messages": default_messages(),
            "last_send_time": acc.get("last_send_time", 0.0),
        })

    active = data.get("active_account", 0)
    if not isinstance(active, int) or not (0 <= active < len(clean_accounts)):
        active = 0 if clean_accounts else -1

    return language, brightness, clean_accounts, active


current_language, current_brightness, accounts, active_account = load_settings()

settings_lock = threading.Lock()


def save_settings():
    """Зберігає налаштування та акаунти. Текст чату з AI НЕ зберігається -
    зберігаються лише логін/пароль/біо/аватар/нотатки (зошит)."""
    with settings_lock:
        try:
            accounts_for_save = []
            for acc in accounts:
                accounts_for_save.append({
                    "username": acc.get("username", ""),
                    "password": acc.get("password", ""),
                    "bio": acc.get("bio", ""),
                    "avatar": acc.get("avatar", ""),
                    "notes": acc.get("notes", ""),
                    "last_send_time": acc.get("last_send_time", 0.0),
                })
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "language": current_language,
                    "brightness": current_brightness,
                    "accounts": accounts_for_save,
                    "active_account": active_account,
                }, f, ensure_ascii=False, indent=2)
        except OSError as e:
            print(f"Не вдалося зберегти налаштування: {e}")


def t(key):
    return TRANSLATIONS.get(current_language, TRANSLATIONS["ukr"]).get(key, key)


def cycle_brightness():
    global current_brightness
    idx = BRIGHTNESS_LEVELS.index(current_brightness) if current_brightness in BRIGHTNESS_LEVELS else len(BRIGHTNESS_LEVELS) - 1
    current_brightness = BRIGHTNESS_LEVELS[(idx + 1) % len(BRIGHTNESS_LEVELS)]
    save_settings()


def cycle_language():
    global current_language
    idx = LANGUAGES.index(current_language) if current_language in LANGUAGES else 0
    current_language = LANGUAGES[(idx + 1) % len(LANGUAGES)]
    save_settings()


# Налаштування Gemini API
API_KEY = "AQ.Ab8RN6KlaVRe90Zc1aRuzxYiO-Rfr2tf3JQa8kJuMZ_vqpuAUw"
try:
    ai_client = genai.Client(api_key=API_KEY)
except Exception as e:
    print(f"Помилка ініціалізації Gemini: {e}")
    ai_client = None

# Шлях до відео в assets/video/
video_path = os.path.join("assets", "video", "prana-system-error.1920x1080.mp4")
cap = cv2.VideoCapture(video_path)


def get_video_frame():
    if not cap.isOpened():
        return None
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
    if ret:
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = cv2.resize(frame, (BG_WIDTH, BG_HEIGHT))
        frame = cv2.transpose(frame)
        return pygame.surfarray.make_surface(frame)
    return None


def draw_rounded_alpha_rect(surface, color, rect, radius, alpha):
    shape_surf = pygame.Surface(pygame.Rect(rect).size, pygame.SRCALPHA)
    pygame.draw.rect(shape_surf, (*color, max(0, min(255, alpha))), shape_surf.get_rect(), border_radius=radius)
    surface.blit(shape_surf, rect)


def draw_minecraft_text(surface, text, font, color, x, y, shadow_color=(60, 60, 60), alpha=255):
    alpha = max(0, min(255, int(alpha)))
    text_surf = font.render(text, True, color)
    shadow_surf = font.render(text, True, shadow_color)
    text_surf.set_alpha(alpha)
    shadow_surf.set_alpha(alpha)
    surface.blit(shadow_surf, (x + 2, y + 2))
    surface.blit(text_surf, (x, y))


def wrap_text_to_width(text, font, max_width):
    """Розбиває текст на рядки так, щоб жоден рядок не виходив за max_width.
    Також примусово розриває надто довгі 'слова' (без пробілів), щоб текст
    ніколи не виходив за межі бульбашки/поля."""
    max_width = max(20, max_width)
    words = text.split(' ')
    lines = []
    current_line = ""

    def split_long_word(word):
        pieces = []
        while font.size(word)[0] > max_width and len(word) > 1:
            lo, hi, fit = 1, len(word), 1
            while lo <= hi:
                mid = (lo + hi) // 2
                if font.size(word[:mid])[0] <= max_width:
                    fit = mid
                    lo = mid + 1
                else:
                    hi = mid - 1
            pieces.append(word[:fit])
            word = word[fit:]
        pieces.append(word)
        return pieces

    for word in words:
        if font.size(word)[0] > max_width:
            if current_line:
                lines.append(current_line.rstrip())
                current_line = ""
            sub_pieces = split_long_word(word)
            for piece in sub_pieces[:-1]:
                lines.append(piece)
            current_line = f"{sub_pieces[-1]} "
            continue

        test_line = f"{current_line + word} " if current_line else f"{word} "
        if font.size(test_line)[0] <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line.rstrip())
            current_line = f"{word} "
    if current_line:
        lines.append(current_line.rstrip())
    return lines or [""]


def truncate_text_to_width(text, font, max_width):
    """Обрізає текст з '...' так, щоб він точно вміщався в max_width."""
    if max_width <= 0:
        return ""
    if font.size(text)[0] <= max_width:
        return text
    ell = "..."
    while text and font.size(text + ell)[0] > max_width:
        text = text[:-1]
    return (text + ell) if text else ell


def wrap_multiline_text(text, font, max_width):
    """Як wrap_text_to_width, але зберігає ручні переноси рядків (Enter)
    та підтримує порожні рядки - для нотатника (зошита)."""
    result = []
    for raw_line in text.split('\n'):
        if raw_line == "":
            result.append("")
        else:
            result.extend(wrap_text_to_width(raw_line, font, max_width))
    return result


# =====================================================================
# Швидкість кадрів необмежена: dt_scale переводить всі анімації/лерпи
# з "за кадр при 60 fps" на "за секунду", щоб швидкість не залежала від FPS.
# =====================================================================
dt_scale = 1.0


class ChaoticDrift:
    def __init__(self, speed=0.5, amplitude=10):
        self.amplitude = amplitude
        self.angle_x = random.uniform(0, math.pi * 2)
        self.angle_y = random.uniform(0, math.pi * 2)
        self.speed_x = random.uniform(speed * 0.5, speed * 1.5)
        self.speed_y = random.uniform(speed * 0.5, speed * 1.5)

    def update(self):
        self.angle_x += 0.02 * self.speed_x * dt_scale
        self.angle_y += 0.03 * self.speed_y * dt_scale
        return math.sin(self.angle_x) * self.amplitude, math.cos(self.angle_y) * self.amplitude


class MenuButton:
    """Кнопка головного меню - плаваючий заокруглений прямокутник."""

    def __init__(self, key, base_x, base_y, width=260, height=65):
        self.key = key
        self.base_x = base_x
        self.base_y = base_y
        self.width = width
        self.height = height
        self.current_width = width
        self.current_height = height
        self.scale_factor = 1.0
        self.float_angle = random.uniform(0, math.pi * 2)
        self.drift = ChaoticDrift(speed=0.6, amplitude=8)

    def update(self, mouse_pos, global_alpha, ui_offset_x=0.0, ui_offset_y=0.0):
        self.float_angle += 0.075 * dt_scale
        float_y = math.sin(self.float_angle) * 7
        drift_x, drift_y = self.drift.update()
        cx = self.base_x + drift_x + ui_offset_x
        cy = self.base_y + float_y + drift_y + ui_offset_y

        current_rect = pygame.Rect(cx - self.current_width/2, cy - self.current_height/2, self.current_width, self.current_height)
        is_hovered = current_rect.collidepoint(mouse_pos)

        target_scale = 1.15 if is_hovered else 1.0
        self.scale_factor += (target_scale - self.scale_factor) * min(1.0, 0.24 * dt_scale)
        self.current_width = self.width * self.scale_factor
        self.current_height = self.height * self.scale_factor

        final_x = cx - self.current_width / 2
        final_y = cy - self.current_height / 2
        alpha = int((140 if is_hovered else 110) * (global_alpha / 255.0))

        draw_rounded_alpha_rect(screen, (110, 110, 115), (final_x, final_y, self.current_width, self.current_height), radius=14, alpha=alpha)

        if is_hovered:
            shape_surf = pygame.Surface((self.current_width, self.current_height), pygame.SRCALPHA)
            pygame.draw.rect(shape_surf, (220, 220, 220, int(110 * (global_alpha / 255))), shape_surf.get_rect(), width=2, border_radius=14)
            screen.blit(shape_surf, (final_x, final_y))

        label = truncate_text_to_width(t(self.key), font_buttons, self.current_width - 16)
        text_surf = font_buttons.render(label, True, (255, 255, 255))
        text_surf.set_alpha(global_alpha)
        screen.blit(text_surf, text_surf.get_rect(center=(cx, cy)))


class StyledButton:
    """Конструктор-кнопка в стилі MenuButton, для використання всередині будь-якої Panel.
    Має власну анімацію появи (фейд + масштаб) зі стагером, і показує текст,
    що повертається get_text() (миттєво перекладається)."""

    def __init__(self, get_text, on_click, appear_delay=0):
        self.get_text = get_text
        self.on_click = on_click
        self.appear_delay = appear_delay
        self.appear_timer = 0.0
        self.local_alpha = 0.0
        self.local_scale = 0.6
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.last_alpha = 0

    def update(self, mouse_pos, panel_alpha_frac, x, y, width, height):
        if panel_alpha_frac > 0.85:
            self.appear_timer += dt_scale
        else:
            self.appear_timer = 0

        appearing = self.appear_timer > self.appear_delay
        target_alpha = 255.0 if appearing else 0.0
        target_scale = 1.0 if appearing else 0.6
        self.local_alpha += (target_alpha - self.local_alpha) * min(1.0, 0.30 * dt_scale)
        self.local_scale += (target_scale - self.local_scale) * min(1.0, 0.30 * dt_scale)

        w = width * self.local_scale
        h = height * self.local_scale
        self.rect = pygame.Rect(x - w / 2, y - h / 2, w, h)

        alpha = int(max(0, min(255, self.local_alpha * panel_alpha_frac)))
        self.last_alpha = alpha
        if alpha <= 0:
            return

        is_hovered = self.rect.collidepoint(mouse_pos)
        fill_alpha = int((140 if is_hovered else 110) * (alpha / 255.0))
        draw_rounded_alpha_rect(screen, (110, 110, 115), self.rect, radius=14, alpha=fill_alpha)
        if is_hovered:
            hover_surf = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(hover_surf, (220, 220, 220, int(110 * (alpha / 255.0))), hover_surf.get_rect(), width=2, border_radius=14)
            screen.blit(hover_surf, self.rect.topleft)

        label = truncate_text_to_width(self.get_text(), font_settings_btn, max(10, w - 14))
        text_surf = font_settings_btn.render(label, True, (255, 255, 255))
        text_surf.set_alpha(alpha)
        screen.blit(text_surf, text_surf.get_rect(center=(x, y)))

    def reset(self):
        self.appear_timer = 0.0

    def handle_click(self, pos):
        if self.last_alpha > 200 and self.rect.collidepoint(pos):
            play_button_click()
            if self.on_click:
                self.on_click()
            return True
        return False


class TextField:
    """Конструктор-поле вводу тексту, у тому ж стилі, що й кнопки.
    Текст обрізається по межах поля (з горизонтальним автопрокручуванням
    до курсора), щоб ніколи не виходити за рамку."""

    def __init__(self, get_label=None, is_password=False, max_len=40, char_filter=None):
        self.get_label = get_label
        self.is_password = is_password
        self.max_len = max_len
        self.char_filter = char_filter  # optional func(ch) -> bool, restricts allowed input chars
        self.text = ""
        self.rect = pygame.Rect(0, 0, 0, 0)

    def draw(self, x, y, width, height, alpha, focused, placeholder=""):
        label_h = 0
        if self.get_label:
            label_surf = font_chat.render(self.get_label(), True, (230, 230, 230))
            label_surf.set_alpha(max(0, min(255, int(alpha))))
            screen.blit(label_surf, (x, y))
            label_h = 26

        box_rect = pygame.Rect(x, y + label_h, width, height)
        self.rect = box_rect
        alpha_frac = max(0, min(255, int(alpha))) / 255.0

        fill = (95, 95, 100) if focused else (75, 75, 80)
        draw_rounded_alpha_rect(screen, fill, box_rect, radius=10, alpha=int(200 * alpha_frac))
        if focused:
            f_surf = pygame.Surface((width, height), pygame.SRCALPHA)
            pygame.draw.rect(f_surf, (220, 220, 220, int(140 * alpha_frac)), f_surf.get_rect(), width=2, border_radius=10)
            screen.blit(f_surf, box_rect.topleft)

        cursor_on = (pygame.time.get_ticks() // 500) % 2 == 0
        shown = ("*" * len(self.text)) if self.is_password else self.text
        show_cursor = focused and cursor_on

        if shown == "" and not focused and placeholder:
            display_text = placeholder
            text_color = (180, 180, 185)
        else:
            display_text = shown + ("|" if show_cursor else "")
            text_color = (255, 255, 255)

        inner_x = box_rect.x + 12
        inner_y = box_rect.y + 11
        avail_w = max(10, width - 24)
        text_w = font_chat.size(display_text)[0]
        offset_x = min(0, avail_w - text_w)  # прокрутка вліво, щоб курсор лишався видимим

        prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(box_rect.x + 4, box_rect.y, max(0, width - 8), height))
        draw_minecraft_text(screen, display_text, font_chat, text_color, inner_x + offset_x, inner_y,
                             shadow_color=(20, 20, 30), alpha=alpha)
        screen.set_clip(prev_clip)
        return label_h + height

    def handle_click(self, pos):
        return self.rect.collidepoint(pos)

    def handle_key(self, event):
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.unicode and event.unicode.isprintable() and len(self.text) < self.max_len:
            ch = event.unicode
            if self.char_filter is None or self.char_filter(ch):
                self.text += ch


class Checkbox:
    """Конструктор-чекбокс, той самий стиль (заокруглений прямокутник + альфа)."""

    def __init__(self, get_label, checked=False):
        self.get_label = get_label
        self.checked = checked
        self.rect = pygame.Rect(0, 0, 0, 0)

    def draw(self, x, y, alpha):
        alpha = max(0, min(255, int(alpha)))
        alpha_frac = alpha / 255.0
        box_size = 24
        self.rect = pygame.Rect(x, y, box_size, box_size)
        draw_rounded_alpha_rect(screen, (90, 90, 95), self.rect, radius=6, alpha=int(200 * alpha_frac))
        if self.checked:
            inner = self.rect.inflate(-10, -10)
            draw_rounded_alpha_rect(screen, (220, 220, 220), inner, radius=3, alpha=alpha)
        label_surf = font_chat.render(self.get_label(), True, (230, 230, 230))
        label_surf.set_alpha(alpha)
        screen.blit(label_surf, (x + box_size + 10, y + 1))

    def handle_click(self, pos):
        if self.rect.collidepoint(pos):
            self.checked = not self.checked
            return True
        return False


UI_FADE_EASE = 0.20


class Panel:
    """Конструктор 'квадрата' - однакова анімація появи/зникнення для будь-якого екрану."""

    def __init__(self, width, height, state_name):
        self.width = width
        self.height = height
        self.state_name = state_name
        self.alpha = 0.0
        self.scale = 0.5

    def update(self, menu_alpha_now):
        target = 255.0 if (app_state == self.state_name and menu_alpha_now < 5.0) else 0.0
        self.alpha += (target - self.alpha) * min(1.0, UI_FADE_EASE * dt_scale)
        if abs(target - self.alpha) < 0.5:
            self.alpha = target
        if self.alpha > 0:
            self.scale = min(1.0, self.scale + 0.055 * dt_scale)
        else:
            self.scale = 0.5

    @property
    def effective_alpha(self):
        return int(max(0, min(255, self.alpha)))

    def geometry(self):
        w = int(self.width * self.scale)
        h = int(self.height * self.scale)
        x = WIDTH // 2 - w // 2 + int(ui_offset_x)
        y = HEIGHT // 2 - h // 2 + int(ui_offset_y)
        return x, y, w, h

    def draw_frame(self, title=None):
        x, y, w, h = self.geometry()
        frac = self.effective_alpha / 255.0
        draw_rounded_alpha_rect(screen, (110, 110, 115), (x, y, w, h), radius=18, alpha=int(150 * frac))
        border_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(border_surf, (220, 220, 220, int(140 * frac)), border_surf.get_rect(), width=2, border_radius=18)
        screen.blit(border_surf, (x, y))
        if title:
            title = truncate_text_to_width(title, font_title, w - 52)
            draw_minecraft_text(screen, title, font_title, (255, 255, 255), x + 26, y + 22,
                                 shadow_color=(30, 30, 40), alpha=self.effective_alpha)
        return x, y, w, h


def go_back_to_menu():
    global app_state
    app_state = "menu"


def go_back_to_chat():
    global app_state
    app_state = "chat"


# =====================================================================
# Повідомлення чату - належать активному акаунту, автоматично
# перекладаються "на льоту" за ключем при зміні мови.
# =====================================================================
messages = []
message_blocks = []
message_dirty = True
message_area_width = 0
chat_scroll_offset = 0.0
chat_scroll_target = 0.0


def add_message(sender, key=None, params=None, literal=None, image_path=None):
    """Додає повідомлення в чат АКТИВНОГО (поточного) акаунта, у головному потоці.
    Текст з AI навмисно НЕ зберігається на диск - лише тримається в пам'яті сесії."""
    global message_dirty
    messages.append({
        "sender": sender, "key": key, "params": params or {}, "literal": literal,
        "image_path": image_path, "created_at": time.time(),
    })
    message_dirty = True


def add_message_to_account(idx, sender, key=None, params=None, literal=None, image_path=None):
    """Безпечно додає повідомлення в конкретний акаунт (для фонового потоку API).
    Не зберігається на диск - лише в пам'яті поточної сесії."""
    global message_dirty
    if 0 <= idx < len(accounts):
        accounts[idx]["messages"].append({
            "sender": sender, "key": key, "params": params or {}, "literal": literal,
            "image_path": image_path, "created_at": time.time(),
        })
        if idx == active_account:
            message_dirty = True


def render_message_text(msg):
    if msg.get("image_path"):
        return t('screenshot_label')
    if msg["key"]:
        return t(msg["key"]).format(**msg["params"])
    return msg["literal"] or ""


last_send_time = 0.0
send_cooldown_seconds = 3600.0
is_loading_response = False


def fetch_gemini_response(prompt, account_idx):
    global is_loading_response
    if not ai_client:
        add_message_to_account(account_idx, "japa", key="api_key_error")
        is_loading_response = False
        return
    try:
        response = ai_client.models.generate_content(
            model='models/gemini-flash-latest',
            contents=prompt,
        )
        text = None
        if hasattr(response, 'text') and response.text:
            text = response.text
        elif hasattr(response, 'output_text') and response.output_text:
            text = response.output_text
        elif hasattr(response, 'content') and response.content:
            text = str(response.content)
        if not text:
            raise ValueError('No text returned from Japa response')
        add_message_to_account(account_idx, "japa", literal=text)
    except Exception as e:
        error_message = str(e)
        add_message_to_account(account_idx, "japa", key="fetch_error", params={"error": error_message})
        print(f"Деталі помилки Japa: {error_message}")
    is_loading_response = False


MESSAGE_ANIM_DURATION = 0.20  # секунди плавної появи нового повідомлення


def rebuild_message_blocks(max_width):
    global message_blocks, message_dirty, message_area_width
    message_blocks = []
    message_area_width = max_width
    line_h = 24
    for msg in messages:
        sender = msg["sender"]
        if sender == "you":
            color, align, text_color = (90, 130, 165), "right", (255, 255, 255)
        elif sender == "japa":
            color, align, text_color = (90, 90, 95), "left", (255, 255, 255)
        else:
            color, align, text_color = None, "center", (195, 195, 200)

        image_path = msg.get("image_path")
        if image_path:
            max_img_w = int(max_width * 0.55)
            surf = get_screenshot_surface(image_path, max_img_w)
            if surf:
                iw, ih = surf.get_size()
                block_h = ih + 16
                message_blocks.append({
                    "type": "image", "image_path": image_path, "img_w": iw, "img_h": ih,
                    "align": align, "color": color, "text_color": text_color, "height": block_h,
                    "created_at": msg.get("created_at", 0.0),
                })
                continue
            # якщо файл зображення не знайдено - показуємо як текстову позначку
        text = render_message_text(msg)
        wrap_width = max_width if sender == "system" else int(max_width * 0.68)
        lines = wrap_text_to_width(text, font_chat, max(60, wrap_width - 24))
        block_h = len(lines) * line_h + (16 if sender != "system" else 10)
        message_blocks.append({
            "type": "text", "lines": lines, "align": align, "color": color,
            "text_color": text_color, "height": block_h,
            "created_at": msg.get("created_at", 0.0),
        })
    message_dirty = False


# =====================================================================
# Аватарки: круглі, кешовані, завантажуються з /avatars, з плейсхолдером
# =====================================================================
avatar_cache = {}


def get_avatar_surface(account, size):
    path = (account or {}).get("avatar", "")
    cache_key = (path, size)
    if cache_key in avatar_cache:
        return avatar_cache[cache_key]

    surf = None
    if path:
        full_path = os.path.join(AVATARS_DIR, path)
        if os.path.isfile(full_path):
            try:
                img = pygame.image.load(full_path).convert_alpha()
                img = pygame.transform.smoothscale(img, (size, size))
                mask = pygame.Surface((size, size), pygame.SRCALPHA)
                pygame.draw.circle(mask, (255, 255, 255, 255), (size // 2, size // 2), size // 2)
                circular = pygame.Surface((size, size), pygame.SRCALPHA)
                circular.blit(img, (0, 0))
                circular.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                surf = circular
            except Exception as e:
                print(f"Помилка завантаження аватарки: {e}")
                surf = None

    if surf is None:
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(surf, (90, 90, 95), (size // 2, size // 2), size // 2)
        initial = (account["username"][0].upper() if account and account.get("username") else "?")
        letter_font = pygame.font.SysFont("monospace", max(10, int(size * 0.5)), bold=True)
        letter_surf = letter_font.render(initial, True, (255, 255, 255))
        surf.blit(letter_surf, letter_surf.get_rect(center=(size // 2, size // 2)))

    avatar_cache[cache_key] = surf
    return surf


def pick_image_file(title):
    """Відкриває системний діалог вибору файлу зображення (через tkinter)."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes('-topmost', True)
        except Exception:
            pass
        path = filedialog.askopenfilename(
            title=title,
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif")],
        )
        root.destroy()
        return path or None
    except Exception as e:
        print(f"Не вдалося відкрити діалог вибору файлу: {e}")
        return None


def pick_avatar_file():
    return pick_image_file("Оберіть зображення для аватарки")


def change_avatar():
    global avatar_cache
    if not (0 <= active_account < len(accounts)):
        return
    path = pick_avatar_file()
    if not path:
        return
    try:
        ext = os.path.splitext(path)[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".bmp", ".gif"):
            ext = ".png"
        os.makedirs(AVATARS_DIR, exist_ok=True)
        safe_username = "".join(c for c in accounts[active_account]["username"] if c.isalnum()) or "user"
        filename = f"{safe_username}_{int(time.time())}{ext}"
        shutil.copy(path, os.path.join(AVATARS_DIR, filename))
        accounts[active_account]["avatar"] = filename
        avatar_cache = {}
        save_settings()
    except Exception as e:
        print(f"Помилка збереження аватарки: {e}")


# =====================================================================
# Зображення в чаті: користувач обирає файл з диска (не знімок екрана!)
# і він додається у переписку як вкладене фото.
# =====================================================================
screenshot_cache = {}


def get_screenshot_surface(image_path, max_w, max_h=280):
    key = (image_path, max_w, max_h)
    if key in screenshot_cache:
        return screenshot_cache[key]
    full_path = os.path.join(SCREENSHOTS_DIR, image_path)
    surf = None
    if os.path.isfile(full_path):
        try:
            img = pygame.image.load(full_path).convert()
            iw, ih = img.get_size()
            scale = min(max_w / iw, max_h / ih, 1.0)
            new_size = (max(1, int(iw * scale)), max(1, int(ih * scale)))
            surf = pygame.transform.smoothscale(img, new_size)
        except Exception as e:
            print(f"Помилка завантаження зображення: {e}")
            surf = None
    screenshot_cache[key] = surf
    return surf


def send_image_from_file():
    """Відкриває діалог вибору файлу і додає обране зображення як повідомлення від 'Ви' в чат Japa."""
    if not (0 <= active_account < len(accounts)) or is_loading_response:
        return
    path = pick_image_file("Оберіть зображення для надсилання")
    if not path:
        return
    try:
        ext = os.path.splitext(path)[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".bmp", ".gif"):
            ext = ".png"
        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
        filename = f"img_{int(time.time() * 1000)}{ext}"
        shutil.copy(path, os.path.join(SCREENSHOTS_DIR, filename))
        add_message("you", image_path=filename)
        play_message_notification()
    except Exception as e:
        print(f"Помилка надсилання зображення: {e}")


# =====================================================================
# МІКРОФОН: використовуємо саме мікрофон, який вибраний у Windows
# =====================================================================
try:
    import sounddevice as sd
    import numpy as np
    AUDIO_AVAILABLE = True
except Exception as e:
    print(f"Аудіо недоступне (sounddevice/numpy): {e}")
    AUDIO_AVAILABLE = False

mic_level = 0.0
_mic_stream = None
_mic_device = None


def get_windows_default_microphone():
    """Отримує саме системний Default Input Device Windows через PortAudio."""
    if not AUDIO_AVAILABLE:
        return None
    try:
        device = sd.default.device[0]
        if device is not None and int(device) >= 0:
            info = sd.query_devices(int(device), 'input')
            if info.get('max_input_channels', 0) > 0:
                return int(device)
    except Exception:
        pass
    try:
        info = sd.query_devices(kind='input')
        if info.get('max_input_channels', 0) > 0:
            return int(info['index'])
    except Exception:
        pass
    return None


def _audio_callback(indata, frames, time_info, status):
    """Читає реальний сигнал Windows-мікрофона і рахує RMS."""
    global mic_level
    try:
        if status:
            print(f"Мікрофон: {status}")
        if frames <= 0:
            return

        samples = np.asarray(indata, dtype=np.float32)
        rms = float(np.sqrt(np.mean(samples * samples)))

        # Значно чутливіша шкала, щоб пульсація була видна навіть при тихій мові.
        # Приблизно 0.002 = дуже тихо, 0.01 = нормальна мова, 0.03+ = голосно.
        level = (rms - 0.0008) * 45.0
        level = max(0.0, min(1.0, level))

        # Швидка реакція на голос + плавне затухання.
        if level > mic_level:
            mic_level = mic_level * 0.25 + level * 0.75
        else:
            mic_level = mic_level * 0.72 + level * 0.28
    except Exception as e:
        print(f"Помилка читання мікрофона: {e}")


def start_mic_stream():
    """Відкриває саме Default Input Device Windows, без прив'язки до динаміків."""
    global _mic_stream, _mic_device
    if not AUDIO_AVAILABLE or _mic_stream is not None:
        return

    try:
        _mic_device = get_windows_default_microphone()
        if _mic_device is None:
            raise RuntimeError("Не знайдено Default Input Device Windows")

        info = sd.query_devices(_mic_device, 'input')
        print(f"[MIC] Windows default: {info['name']}")
        print(f"[MIC] Channels: {info['max_input_channels']}, rate: {info['default_samplerate']}")

        # Не задаємо 16000/іншу чужу частоту — беремо нативну частоту
        # саме системного Windows-пристрою.
        samplerate = float(info['default_samplerate'])
        channels = 1 if info['max_input_channels'] >= 1 else 0
        if channels == 0:
            raise RuntimeError("У вибраного Windows-пристрою немає input channels")

        # ВАЖЛИВО: не підключаємо WASAPI вручну.
        # device=_mic_device — це саме Default Input Device Windows,
        # який повернув PortAudio. Так код не ламається через різний host API.
        _mic_stream = sd.InputStream(
            device=_mic_device,
            channels=channels,
            samplerate=samplerate,
            dtype='float32',
            callback=_audio_callback,
            blocksize=0,
            latency='low',
        )
        _mic_stream.start()
        print("[MIC] УВІМКНЕНО — говори в мікрофон.")

    except Exception as e:
        print(f"[MIC ERROR] Не вдалося відкрити Windows мікрофон: {e}")
        _mic_stream = None
        _mic_device = None


def stop_mic_stream():
    global _mic_stream, _mic_device, mic_level
    if _mic_stream is not None:
        try:
            _mic_stream.stop()
            _mic_stream.close()
        except Exception:
            pass
        _mic_stream = None
    _mic_device = None
    mic_level = 0.0

# =====================================================================
# Стан застосунку: "menu" / "settings" / "login" / "chat" / "profile" / "accounts" / "call"
# =====================================================================
app_state = "menu"
menu_alpha = 255.0
spawn_alpha = 0.0  # плавна поява меню на старті гри

settings_panel = Panel(640, 440, "settings")
login_panel = Panel(640, 540, "login")
chat_panel = Panel(int(WIDTH * 0.82), int(HEIGHT * 0.82), "chat")
profile_panel = Panel(560, 560, "profile")
accounts_panel = Panel(640, min(860, HEIGHT - 100), "accounts")
call_panel = Panel(560, min(680, HEIGHT - 80), "call")

is_logged_in = False
login_mode = "auth"  # "auth" - вхід/реєстрація при старті, "add" - додавання ще одного акаунта
login_username_field = TextField(get_label=lambda: t('login_username_label'), max_len=20, char_filter=ascii_alnum_filter)
login_password_field = TextField(get_label=lambda: t('login_password_label'), is_password=True, max_len=30, char_filter=ascii_alnum_filter)
login_active_field = "username"
login_error = ""
show_password_checkbox = Checkbox(get_label=lambda: t('show_password'), checked=False)


def find_account_index(username):
    for i, acc in enumerate(accounts):
        if acc["username"] == username:
            return i
    return -1


def switch_to_active_account():
    global messages, message_dirty, last_send_time, chat_scroll_offset, chat_scroll_target
    global notes_buffer, notes_scroll_offset, notes_scroll_target
    if 0 <= active_account < len(accounts):
        messages = accounts[active_account]["messages"]
        last_send_time = accounts[active_account].get("last_send_time", 0.0)
        notes_buffer = accounts[active_account].get("notes", "")
    else:
        messages = []
        last_send_time = 0.0
        notes_buffer = ""
    message_dirty = True
    chat_scroll_offset = 0.0
    chat_scroll_target = 0.0
    notes_scroll_offset = 0.0
    notes_scroll_target = 0.0
    save_settings()


def handle_notes_key(event):
    """Обробляє введення тексту в нотатник (зошит) активного акаунта і одразу зберігає."""
    global notes_buffer, notes_scroll_target
    if not (0 <= active_account < len(accounts)):
        return
    changed = True
    if event.key == pygame.K_BACKSPACE:
        notes_buffer = notes_buffer[:-1]
    elif event.key == pygame.K_RETURN:
        notes_buffer += "\n"
    elif event.unicode and event.unicode.isprintable() and len(notes_buffer) < 4000:
        notes_buffer += event.unicode
    else:
        changed = False
    if changed:
        accounts[active_account]["notes"] = notes_buffer
        save_settings()
        notes_scroll_target = -10 ** 9  # прокрутити до кінця тексту


def attempt_auth():
    global is_logged_in, login_error, app_state, active_account

    username = login_username_field.text.strip()
    password = login_password_field.text

    if username == "" or password == "":
        login_error = t('fields_required_error')
        return

    if not USERNAME_RE.match(username):
        login_error = t('invalid_username_error')
        return

    if not PASSWORD_CHARS_RE.match(password):
        login_error = t('invalid_password_chars_error')
        return

    if not is_valid_password_complexity(password):
        login_error = t('invalid_password_complexity_error')
        return

    idx = find_account_index(username)

    if login_mode == "add":
        if idx != -1:
            login_error = t('username_taken_error')
            return
        if len(accounts) >= MAX_ACCOUNTS:
            login_error = t('max_accounts_error')
            return
        accounts.append(make_account(username, password))
        active_account = len(accounts) - 1
        switch_to_active_account()
        login_error = ""
        app_state = "chat"
        return

    # login_mode == "auth"
    if idx != -1:
        if accounts[idx]["password"] == password:
            active_account = idx
            switch_to_active_account()
            is_logged_in = True
            login_error = ""
            app_state = "chat"
        else:
            login_error = t('login_error_msg')
    else:
        if len(accounts) >= MAX_ACCOUNTS:
            login_error = t('max_accounts_error')
            return
        accounts.append(make_account(username, password))
        active_account = len(accounts) - 1
        switch_to_active_account()
        is_logged_in = True
        login_error = ""
        app_state = "chat"


def go_back_from_login():
    global app_state
    if login_mode == "add" and is_logged_in:
        app_state = "accounts"
    else:
        app_state = "menu"


def open_add_account():
    global app_state, login_mode, login_active_field, login_error
    login_mode = "add"
    login_username_field.text = ""
    login_password_field.text = ""
    login_active_field = "username"
    login_error = ""
    app_state = "login"


accounts_error = ""


def try_add_account():
    global accounts_error
    if len(accounts) >= MAX_ACCOUNTS:
        accounts_error = t('max_accounts_error')
    else:
        accounts_error = ""
        open_add_account()


def switch_account(idx):
    global active_account, app_state
    if 0 <= idx < len(accounts) and idx != active_account:
        active_account = idx
        switch_to_active_account()
    app_state = "chat"


pending_delete_idx = None


def request_delete_account(idx):
    global pending_delete_idx, accounts_error
    if 0 <= idx < len(accounts):
        pending_delete_idx = idx
        accounts_error = ""


def cancel_delete_account():
    global pending_delete_idx
    pending_delete_idx = None


def confirm_delete_account():
    global pending_delete_idx, active_account, is_logged_in, app_state
    idx = pending_delete_idx
    pending_delete_idx = None
    if idx is None or not (0 <= idx < len(accounts)):
        return
    accounts.pop(idx)
    if not accounts:
        active_account = -1
        is_logged_in = False
        switch_to_active_account()
        app_state = "menu"
        return
    if active_account == idx:
        active_account = 0
        switch_to_active_account()
    elif active_account > idx:
        active_account -= 1
        save_settings()
    else:
        save_settings()
    app_state = "accounts"


pending_clear_notes = False


def request_clear_notes():
    global pending_clear_notes
    pending_clear_notes = True


def cancel_clear_notes():
    global pending_clear_notes
    pending_clear_notes = False


def confirm_clear_notes():
    global pending_clear_notes, notes_buffer
    pending_clear_notes = False
    notes_buffer = ""
    if 0 <= active_account < len(accounts):
        accounts[active_account]["notes"] = ""
        save_settings()


# =====================================================================
# Дзвінок: локальний режим мікрофона. Мікрофон береться з Windows Default Input,
# а пульсація аватарки реагує на реальну гучність голосу.
# =====================================================================
call_mic_on = True
call_start_time = 0.0


def open_call():
    global app_state, call_mic_on, call_start_time
    call_mic_on = True
    call_start_time = time.time()
    start_mic_stream()
    app_state = "call"


def end_call():
    global app_state
    stop_mic_stream()
    app_state = "chat"


def toggle_mic():
    global call_mic_on
    call_mic_on = not call_mic_on
    if call_mic_on:
        start_mic_stream()
    else:
        stop_mic_stream()


def open_profile():
    global app_state
    if 0 <= active_account < len(accounts):
        profile_bio_field.text = accounts[active_account].get("bio", "")
    app_state = "profile"


def open_accounts():
    global app_state, accounts_error, accounts_search_active
    accounts_error = ""
    accounts_search_field.text = ""
    accounts_search_active = False
    app_state = "accounts"


def go_back_to_profile():
    global app_state
    open_profile()


def save_profile_and_back():
    global app_state
    if 0 <= active_account < len(accounts):
        accounts[active_account]["bio"] = profile_bio_field.text
        save_settings()
    app_state = "chat"


def login_title_text():
    if login_mode == "add":
        return t('create_account_title')
    return t('login_title') if accounts else t('create_account_title')


def login_button_text():
    if login_mode == "add":
        return t('create_account_button')
    return t('next_button') if accounts else t('create_account_button')


brightness_button = StyledButton(
    get_text=lambda: f"{t('brightness_label')}: {current_brightness}%",
    on_click=cycle_brightness, appear_delay=6,
)
language_button = StyledButton(
    get_text=lambda: f"{t('language_label')}: {t('lang_' + current_language)}",
    on_click=cycle_language, appear_delay=18,
)
settings_back_button = StyledButton(get_text=lambda: t('back_button'), on_click=go_back_to_menu, appear_delay=30)

login_next_button = StyledButton(get_text=login_button_text, on_click=attempt_auth, appear_delay=26)
login_back_button = StyledButton(get_text=lambda: t('back_button'), on_click=go_back_from_login, appear_delay=34)

sidebar_menu_button = StyledButton(get_text=lambda: t('menu_button'), on_click=go_back_to_menu, appear_delay=4)
profile_button = StyledButton(get_text=lambda: t('profile_button'), on_click=open_profile, appear_delay=12)
call_open_button = StyledButton(get_text=lambda: t('call_button'), on_click=open_call, appear_delay=16)

change_avatar_button = StyledButton(get_text=lambda: t('change_avatar_button'), on_click=change_avatar, appear_delay=10)
switch_account_button = StyledButton(get_text=lambda: t('switch_account_button'), on_click=open_accounts, appear_delay=18)
profile_save_button = StyledButton(get_text=lambda: t('save_button'), on_click=save_profile_and_back, appear_delay=24)

accounts_add_button = StyledButton(get_text=lambda: t('add_account_button'), on_click=try_add_account, appear_delay=20)
accounts_back_button = StyledButton(get_text=lambda: t('back_button'), on_click=go_back_to_profile, appear_delay=28)

delete_buttons = [
    StyledButton(get_text=lambda: "X", on_click=(lambda i=i: request_delete_account(i)), appear_delay=0)
    for i in range(MAX_ACCOUNTS)
]
confirm_delete_button = StyledButton(get_text=lambda: t('yes_button'), on_click=confirm_delete_account, appear_delay=0)
cancel_delete_button = StyledButton(get_text=lambda: t('no_button'), on_click=cancel_delete_account, appear_delay=0)

notes_clear_button = StyledButton(get_text=lambda: t('clear_button'), on_click=request_clear_notes, appear_delay=0)
notes_clear_confirm_button = StyledButton(get_text=lambda: t('yes_button'), on_click=confirm_clear_notes, appear_delay=0)
notes_clear_cancel_button = StyledButton(get_text=lambda: t('no_button'), on_click=cancel_clear_notes, appear_delay=0)

screenshot_button = StyledButton(get_text=lambda: t('screenshot_button'), on_click=send_image_from_file, appear_delay=0)

mic_toggle_button = StyledButton(
    get_text=lambda: t('mic_on_label') if call_mic_on else t('mic_off_label'),
    on_click=toggle_mic, appear_delay=10,
)
end_call_button = StyledButton(get_text=lambda: t('end_call_button'), on_click=end_call, appear_delay=16)

profile_bio_field = TextField(get_label=lambda: t('bio_label'), max_len=150)
profile_bio_focused = False
profile_avatar_rect = pygame.Rect(0, 0, 0, 0)

search_field = TextField(get_label=None, max_len=40)
search_active = False

accounts_search_field = TextField(get_label=None, max_len=20)
accounts_search_active = False

chat_input_field = TextField(get_label=None, max_len=300)
chat_selected = "japa"  # який пункт сайдбару відкритий: "notes" (нотатки) або "japa" (AI чат)
sidebar_item_rects = {}

notes_buffer = ""
notes_scroll_offset = 0.0
notes_scroll_target = 0.0

accounts_item_rects = {}

# Ініціалізація активного акаунта (якщо збережений)
switch_to_active_account()

# Кнопки головного меню
buttons = [
    MenuButton("chat_button", WIDTH // 2 - 340, HEIGHT - 130),
    MenuButton("settings_button", WIDTH // 2, HEIGHT - 130),
    MenuButton("exit_button", WIDTH // 2 + 340, HEIGHT - 130),
]

running = True
while running:
    # Необмежений FPS: dt_scale переводить всі "за кадр"-анімації в "за секунду",
    # щоб швидкість інтерфейсу не залежала від фактичної частоти кадрів.
    dt_ms = clock.get_time()
    dt_scale = min(3.0, max(0.1, dt_ms / (1000.0 / 60.0))) if dt_ms > 0 else 1.0

    mouse_pos = pygame.mouse.get_pos()

    if spawn_alpha < 255:
        spawn_alpha = min(255.0, spawn_alpha + 5 * dt_scale)

    # Паралакс фону за курсором + UI рухається РАЗОМ із фоном (той самий зсув)
    target_off_x = (mouse_pos[0] - WIDTH / 2) / (WIDTH / 2)
    target_off_y = (mouse_pos[1] - HEIGHT / 2) / (HEIGHT / 2)
    bg_offset_x += (target_off_x - bg_offset_x) * min(1.0, PARALLAX_EASE * dt_scale)
    bg_offset_y += (target_off_y - bg_offset_y) * min(1.0, PARALLAX_EASE * dt_scale)
    ui_offset_x = -bg_offset_x * BG_MARGIN_X
    ui_offset_y = -bg_offset_y * BG_MARGIN_Y

    # Послідовні переходи між екранами: спочатку зникає поточний, потім з'являється наступний
    target_menu_alpha = 255.0 if (
        app_state == "menu"
        and settings_panel.alpha < 5 and login_panel.alpha < 5 and chat_panel.alpha < 5
        and profile_panel.alpha < 5 and accounts_panel.alpha < 5 and call_panel.alpha < 5
    ) else 0.0
    menu_alpha += (target_menu_alpha - menu_alpha) * min(1.0, UI_FADE_EASE * dt_scale)
    if abs(target_menu_alpha - menu_alpha) < 0.5:
        menu_alpha = target_menu_alpha

    settings_panel.update(menu_alpha)
    login_panel.update(menu_alpha)
    chat_panel.update(menu_alpha)
    profile_panel.update(menu_alpha)
    accounts_panel.update(menu_alpha)
    call_panel.update(menu_alpha)

    effective_menu_alpha = int(max(0, min(255, spawn_alpha * (menu_alpha / 255.0))))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if app_state == "login":
                    go_back_from_login()
                elif app_state == "profile":
                    save_profile_and_back()
                elif app_state == "accounts":
                    app_state = "profile" if is_logged_in else "menu"
                elif app_state == "call":
                    end_call()
                elif app_state == "chat" and pending_clear_notes:
                    pending_clear_notes = False
                elif app_state in ("settings", "chat"):
                    app_state = "menu"
                else:
                    running = False

            elif app_state == "login":
                if login_panel.effective_alpha > 200:
                    if event.key == pygame.K_RETURN:
                        attempt_auth()
                    elif event.key == pygame.K_TAB:
                        login_active_field = "password" if login_active_field == "username" else "username"
                    else:
                        active_field = login_username_field if login_active_field == "username" else login_password_field
                        active_field.handle_key(event)

            elif app_state == "profile":
                if profile_panel.effective_alpha > 200 and profile_bio_focused:
                    if event.key == pygame.K_RETURN:
                        save_profile_and_back()
                    else:
                        profile_bio_field.handle_key(event)

            elif app_state == "accounts":
                if accounts_panel.effective_alpha > 200 and accounts_search_active and pending_delete_idx is None:
                    if event.key != pygame.K_RETURN:
                        accounts_search_field.handle_key(event)

            elif app_state == "chat":
                if chat_panel.effective_alpha > 200:
                    if search_active:
                        if event.key == pygame.K_RETURN:
                            pass
                        else:
                            search_field.handle_key(event)
                    elif chat_selected == "notes" and not pending_clear_notes:
                        handle_notes_key(event)
                    elif chat_selected == "japa" and not is_loading_response:
                        if event.key == pygame.K_RETURN:
                            current_time = time.time()
                            if current_time - last_send_time < send_cooldown_seconds:
                                cooldown_minutes = int((send_cooldown_seconds - (current_time - last_send_time)) // 60) + 1
                                add_message("system", key="cooldown_msg", params={"m": cooldown_minutes})
                            elif chat_input_field.text.strip() != "":
                                user_text = chat_input_field.text
                                add_message("you", literal=user_text)
                                play_message_notification()
                                last_send_time = current_time
                                if 0 <= active_account < len(accounts):
                                    accounts[active_account]["last_send_time"] = current_time
                                    save_settings()
                                add_message("system", key="sent_msg")
                                is_loading_response = True
                                threading.Thread(target=fetch_gemini_response, args=(user_text, active_account), daemon=True).start()
                                chat_input_field.text = ""
                        else:
                            chat_input_field.handle_key(event)

            elif app_state == "menu":
                pass

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if app_state == "menu":
                for btn in buttons:
                    btn_rect = pygame.Rect(
                        btn.base_x - btn.current_width / 2 + ui_offset_x,
                        btn.base_y - btn.current_height / 2 + ui_offset_y,
                        btn.current_width, btn.current_height,
                    )
                    if btn_rect.collidepoint(mouse_pos):
                        play_button_click()
                        if btn.key == "exit_button":
                            running = False
                        elif btn.key == "settings_button":
                            app_state = "settings"
                        elif btn.key == "chat_button":
                            if is_logged_in:
                                app_state = "chat"
                            else:
                                login_mode = "auth"
                                if 0 <= active_account < len(accounts):
                                    login_username_field.text = accounts[active_account]["username"]
                                    login_password_field.text = accounts[active_account]["password"]
                                else:
                                    login_username_field.text = ""
                                    login_password_field.text = ""
                                login_active_field = "username"
                                login_error = ""
                                app_state = "login"

            elif app_state == "settings":
                for sbtn in (brightness_button, language_button, settings_back_button):
                    if sbtn.handle_click(mouse_pos):
                        break

            elif app_state == "login":
                if login_username_field.handle_click(mouse_pos):
                    login_active_field = "username"
                elif login_password_field.handle_click(mouse_pos):
                    login_active_field = "password"
                elif show_password_checkbox.handle_click(mouse_pos):
                    pass
                else:
                    for sbtn in (login_next_button, login_back_button):
                        if sbtn.handle_click(mouse_pos):
                            break

            elif app_state == "profile":
                if profile_bio_field.handle_click(mouse_pos):
                    profile_bio_focused = True
                elif profile_avatar_rect.collidepoint(mouse_pos):
                    profile_bio_focused = False
                    change_avatar()
                else:
                    profile_bio_focused = False
                    for sbtn in (change_avatar_button, switch_account_button, profile_save_button):
                        if sbtn.handle_click(mouse_pos):
                            break

            elif app_state == "accounts":
                if pending_delete_idx is not None:
                    if confirm_delete_button.handle_click(mouse_pos):
                        pass
                    elif cancel_delete_button.handle_click(mouse_pos):
                        pass
                elif accounts_search_field.handle_click(mouse_pos):
                    accounts_search_active = True
                else:
                    clicked_item = False
                    for idx in list(accounts_item_rects.keys()):
                        if delete_buttons[idx].handle_click(mouse_pos):
                            clicked_item = True
                            break
                    if not clicked_item:
                        for idx, rect in accounts_item_rects.items():
                            if rect.collidepoint(mouse_pos):
                                switch_account(idx)
                                clicked_item = True
                                break
                    if not clicked_item:
                        for sbtn in (accounts_add_button, accounts_back_button):
                            if sbtn.handle_click(mouse_pos):
                                break
                    accounts_search_active = False

            elif app_state == "chat":
                if sidebar_menu_button.handle_click(mouse_pos):
                    pass
                elif profile_button.handle_click(mouse_pos):
                    pass
                elif call_open_button.handle_click(mouse_pos):
                    pass
                elif search_field.handle_click(mouse_pos):
                    search_active = True
                elif chat_selected == "notes" and pending_clear_notes:
                    if notes_clear_confirm_button.handle_click(mouse_pos):
                        pass
                    elif notes_clear_cancel_button.handle_click(mouse_pos):
                        pass
                elif chat_selected == "notes" and notes_clear_button.handle_click(mouse_pos):
                    pass
                elif chat_selected == "japa" and screenshot_button.handle_click(mouse_pos):
                    pass
                else:
                    clicked_sidebar_item = False
                    for item_id, rect in sidebar_item_rects.items():
                        if rect.collidepoint(mouse_pos):
                            chat_selected = item_id
                            search_active = False
                            pending_clear_notes = False
                            clicked_sidebar_item = True
                            break
                    if not clicked_sidebar_item:
                        search_active = False

            elif app_state == "call":
                if mic_toggle_button.handle_click(mouse_pos):
                    pass
                elif end_call_button.handle_click(mouse_pos):
                    pass

        elif event.type == pygame.MOUSEWHEEL:
            if app_state == "chat":
                if chat_selected == "notes":
                    notes_scroll_target -= event.y * 30
                else:
                    chat_scroll_target -= event.y * 30

    # --- Фон і паралакс ---
    video_frame = get_video_frame()
    if video_frame:
        bg_draw_x = -BG_MARGIN_X - bg_offset_x * BG_MARGIN_X
        bg_draw_y = -BG_MARGIN_Y - bg_offset_y * BG_MARGIN_Y
        screen.blit(video_frame, (bg_draw_x, bg_draw_y))
    else:
        screen.fill((10, 10, 18))

    if current_brightness < 100:
        dim_alpha = int((100 - current_brightness) / 100 * 200)
        dim_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim_surf.fill((0, 0, 0, dim_alpha))
        screen.blit(dim_surf, (0, 0))

    # --- Головне меню ---
    if effective_menu_alpha > 0:
        for btn in buttons:
            btn.update(mouse_pos, effective_menu_alpha, ui_offset_x, ui_offset_y)

    # --- Панель налаштувань ---
    if settings_panel.effective_alpha > 0:
        frac = settings_panel.effective_alpha / 255.0
        x, y, w, h = settings_panel.draw_frame(title=t('settings_title'))
        btn_w = min(380, w - 80)
        btn_h = 60
        brightness_button.update(mouse_pos, frac, x + w / 2, y + h * 0.40, btn_w, btn_h)
        language_button.update(mouse_pos, frac, x + w / 2, y + h * 0.58, btn_w, btn_h)
        settings_back_button.update(mouse_pos, frac, x + w / 2, y + h - 50, 220, 60)
    else:
        for sbtn in (brightness_button, language_button, settings_back_button):
            sbtn.reset()

    # --- Панель логіну / реєстрації ---
    if login_panel.effective_alpha > 0:
        frac = login_panel.effective_alpha / 255.0
        alpha = login_panel.effective_alpha
        x, y, w, h = login_panel.draw_frame(title=login_title_text())
        field_w = min(420, w - 80)
        field_h = 46

        login_username_field.draw(x + 26, y + 78, field_w, field_h, alpha, login_active_field == "username")

        login_password_field.is_password = not show_password_checkbox.checked
        login_password_field.draw(x + 26, y + 166, field_w, field_h, alpha, login_active_field == "password")

        show_password_checkbox.draw(x + 26, y + 254, alpha)

        if login_error:
            err = truncate_text_to_width(login_error, font_chat, w - 52)
            draw_minecraft_text(screen, err, font_chat, (255, 120, 120),
                                 x + 26, y + 296, shadow_color=(30, 10, 10), alpha=alpha)

        login_next_button.update(mouse_pos, frac, x + w * 0.32, y + h - 50, min(220, w * 0.4), 60)
        login_back_button.update(mouse_pos, frac, x + w * 0.68, y + h - 50, min(220, w * 0.4), 60)
    else:
        for sbtn in (login_next_button, login_back_button):
            sbtn.reset()

    # --- Панель профілю: аватар, ім'я, біо, зміна акаунта ---
    if profile_panel.effective_alpha > 0:
        frac = profile_panel.effective_alpha / 255.0
        alpha = profile_panel.effective_alpha
        x, y, w, h = profile_panel.draw_frame(title=t('profile_title'))
        acc = accounts[active_account] if 0 <= active_account < len(accounts) else None

        avatar_size = 110
        avatar_x = x + w / 2 - avatar_size / 2
        avatar_y = y + 56
        avatar_surf = get_avatar_surface(acc, avatar_size).copy()
        avatar_surf.set_alpha(alpha)
        screen.blit(avatar_surf, (avatar_x, avatar_y))
        profile_avatar_rect = pygame.Rect(avatar_x, avatar_y, avatar_size, avatar_size)

        username_display = acc["username"] if acc else ""
        uname_disp = truncate_text_to_width(username_display, font_title, w - 60)
        uname_w = font_title.size(uname_disp)[0]
        draw_minecraft_text(screen, uname_disp, font_title, (255, 255, 255),
                             x + w / 2 - uname_w / 2, avatar_y + avatar_size + 12,
                             shadow_color=(30, 30, 40), alpha=alpha)

        # Кнопка зміни аватарки розташована ЗНИЗУ, з відступом від імені - не перекриває аватар/текст
        change_avatar_button.update(mouse_pos, frac, x + w / 2, avatar_y + avatar_size + 78, 260, 48)

        field_w = min(460, w - 80)
        bio_y = avatar_y + avatar_size + 150
        profile_bio_field.draw(x + (w - field_w) / 2, bio_y, field_w, 46, alpha, profile_bio_focused,
                                placeholder=t('bio_placeholder'))

        switch_account_button.update(mouse_pos, frac, x + w / 2 - 140, y + h - 46, 240, 54)
        profile_save_button.update(mouse_pos, frac, x + w / 2 + 140, y + h - 46, 200, 54)
    else:
        profile_avatar_rect = pygame.Rect(0, 0, 0, 0)
        for sbtn in (change_avatar_button, switch_account_button, profile_save_button):
            sbtn.reset()

    # --- Панель акаунтів: список (до 10), перемикання, видалення, додавання ---
    if accounts_panel.effective_alpha > 0:
        frac = accounts_panel.effective_alpha / 255.0
        alpha = accounts_panel.effective_alpha
        x, y, w, h = accounts_panel.draw_frame(title=t('accounts_title'))
        accounts_item_rects = {}

        # Пошук акаунта за логіном
        accounts_search_field.draw(x + 24, y + 62, w - 48, 40, alpha, accounts_search_active,
                                    placeholder=t('search_placeholder'))
        search_q = accounts_search_field.text.strip().lower()
        visible_accounts = [
            (i, acc) for i, acc in enumerate(accounts[:MAX_ACCOUNTS])
            if search_q == "" or search_q in acc["username"].lower()
        ]

        # Динамічно підганяємо висоту рядка, щоб усі акаунти влізли без накладання
        list_area_h = h - 120 - 130
        row_count = max(1, len(visible_accounts))
        item_h = max(46, min(62, int(list_area_h / row_count) - 8))
        gap = 8
        del_btn_size = min(40, item_h - 4)
        list_top = y + 120
        if not visible_accounts:
            no_res = truncate_text_to_width(t('no_results'), font_chat, w - 48)
            draw_minecraft_text(screen, no_res, font_chat, (170, 170, 175),
                                 x + 24, list_top, shadow_color=(20, 20, 25), alpha=alpha)
        for row_i, (i, acc) in enumerate(visible_accounts):
            item_y = list_top + row_i * (item_h + gap)
            item_rect = pygame.Rect(x + 24, item_y, w - 48 - del_btn_size - 10, item_h)
            accounts_item_rects[i] = item_rect

            is_active = (i == active_account)
            hovered = item_rect.collidepoint(mouse_pos)
            fill = (95, 130, 95) if is_active else ((85, 85, 92) if hovered else (65, 65, 71))
            draw_rounded_alpha_rect(screen, fill, item_rect, radius=12, alpha=int(190 * frac))

            av_size = item_h - 14
            av_surf = get_avatar_surface(acc, av_size).copy()
            av_surf.set_alpha(alpha)
            screen.blit(av_surf, (item_rect.x + 7, item_rect.y + 7))

            name_max_w = item_rect.width - av_size - 40
            name_disp = truncate_text_to_width(acc["username"], font_settings_btn, name_max_w)
            draw_minecraft_text(screen, name_disp, font_settings_btn, (255, 255, 255),
                                 item_rect.x + av_size + 20, item_rect.y + 10,
                                 shadow_color=(20, 20, 25), alpha=alpha)
            if is_active:
                draw_minecraft_text(screen, t('active_label'), font_chat, (200, 255, 200),
                                     item_rect.x + av_size + 20, item_rect.y + 34,
                                     shadow_color=(20, 30, 20), alpha=alpha)

            del_cx = item_rect.right + 10 + del_btn_size / 2
            del_cy = item_rect.centery
            delete_buttons[i].update(mouse_pos, frac, del_cx, del_cy, del_btn_size, del_btn_size)

        if accounts_error:
            err = truncate_text_to_width(accounts_error, font_chat, w - 52)
            draw_minecraft_text(screen, err, font_chat, (255, 150, 150),
                                 x + 26, y + h - 108, shadow_color=(30, 10, 10), alpha=alpha)

        accounts_add_button.update(mouse_pos, frac, x + w / 2 - 130, y + h - 46, 220, 54)
        accounts_back_button.update(mouse_pos, frac, x + w / 2 + 130, y + h - 46, 200, 54)

        # Оверлей підтвердження видалення акаунта
        if pending_delete_idx is not None and 0 <= pending_delete_idx < len(accounts):
            overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            overlay.fill((10, 10, 14, int(190 * frac)))
            screen.blit(overlay, (x, y))
            confirm_name = accounts[pending_delete_idx]["username"]
            confirm_text = t('delete_confirm_title').format(name=confirm_name)
            confirm_text = truncate_text_to_width(confirm_text, font_title, w - 60)
            ctw = font_title.size(confirm_text)[0]
            draw_minecraft_text(screen, confirm_text, font_title, (255, 255, 255),
                                 x + w / 2 - ctw / 2, y + h / 2 - 60, shadow_color=(30, 10, 10), alpha=alpha)
            confirm_delete_button.update(mouse_pos, frac, x + w / 2 - 90, y + h / 2 + 20, 160, 54)
            cancel_delete_button.update(mouse_pos, frac, x + w / 2 + 90, y + h / 2 + 20, 160, 54)
        else:
            confirm_delete_button.reset()
            cancel_delete_button.reset()
    else:
        accounts_item_rects = {}
        for sbtn in (accounts_add_button, accounts_back_button, confirm_delete_button, cancel_delete_button):
            sbtn.reset()
        for dbtn in delete_buttons:
            dbtn.reset()

    # --- Панель чату: сайдбар (меню/профіль/пошук/нотатки/Japa) + переписка ---
    if chat_panel.effective_alpha > 0:
        frac = chat_panel.effective_alpha / 255.0
        alpha = chat_panel.effective_alpha
        x, y, w, h = chat_panel.draw_frame()

        sidebar_w = min(320, int(w * 0.32))
        divider_x = x + sidebar_w

        sidebar_tint = pygame.Surface((sidebar_w, h), pygame.SRCALPHA)
        sidebar_tint.fill((55, 55, 62, int(110 * frac)))
        screen.blit(sidebar_tint, (x, y))
        if alpha > 180:
            pygame.draw.line(screen, (35, 35, 40), (divider_x, y + 10), (divider_x, y + h - 10), 2)

        # Меню + Профіль + Дзвінок зверху сайдбару
        third_btn_w = min(120, (sidebar_w - 48) / 3)
        col1_cx = x + 16 + third_btn_w / 2
        col2_cx = x + sidebar_w / 2
        col3_cx = x + sidebar_w - 16 - third_btn_w / 2
        sidebar_menu_button.update(mouse_pos, frac, col1_cx, y + 32, third_btn_w, 44)
        profile_button.update(mouse_pos, frac, col2_cx, y + 32, third_btn_w, 44)
        call_open_button.update(mouse_pos, frac, col3_cx, y + 32, third_btn_w, 44)

        # Робоче поле пошуку - фільтрує список чатів (Нотатки / Japa) за назвою
        search_box_y = y + 86
        search_field.draw(x + 16, search_box_y, sidebar_w - 32, 40, alpha, search_active,
                           placeholder=t('search_placeholder'))
        search_query = search_field.text.strip().lower()

        cur_acc = accounts[active_account] if 0 <= active_account < len(accounts) else None

        notes_name = t('notes_label')
        notes_full = (cur_acc.get("notes", "") if cur_acc else "").strip()
        notes_preview = notes_full.split("\n")[-1] if notes_full else t('notes_subtitle')

        japa_name = t('japa_label')
        japa_preview = render_message_text(messages[-1]) if messages else ""

        sidebar_entries = []
        if search_query == "" or search_query in notes_name.lower():
            sidebar_entries.append(("notes", notes_name, notes_preview))
        if search_query == "" or search_query in japa_name.lower():
            sidebar_entries.append(("japa", japa_name, japa_preview))

        sidebar_item_rects = {}
        list_top = search_box_y + 54
        item_h = 68
        item_gap = 8
        if not sidebar_entries:
            no_res = truncate_text_to_width(t('no_results'), font_chat, sidebar_w - 32)
            draw_minecraft_text(screen, no_res, font_chat, (170, 170, 175),
                                 x + 16, list_top + 6, shadow_color=(20, 20, 25), alpha=alpha)
        for row_i, (item_id, item_name, item_preview) in enumerate(sidebar_entries):
            item_y = list_top + row_i * (item_h + item_gap)
            item_rect = pygame.Rect(x + 12, item_y, sidebar_w - 24, item_h)
            sidebar_item_rects[item_id] = item_rect

            item_hovered = item_rect.collidepoint(mouse_pos)
            item_fill = (85, 85, 92) if (chat_selected == item_id or item_hovered) else (65, 65, 71)
            draw_rounded_alpha_rect(screen, item_fill, item_rect, radius=12, alpha=int(190 * frac))

            name_disp = truncate_text_to_width(item_name, font_settings_btn, sidebar_w - 40)
            preview_disp = truncate_text_to_width(item_preview, font_chat, sidebar_w - 40)
            draw_minecraft_text(screen, name_disp, font_settings_btn, (255, 255, 255),
                                 item_rect.x + 14, item_rect.y + 10,
                                 shadow_color=(20, 20, 25), alpha=alpha)
            draw_minecraft_text(screen, preview_disp, font_chat, (185, 185, 190),
                                 item_rect.x + 14, item_rect.y + 38,
                                 shadow_color=(20, 20, 25), alpha=alpha)

        # --- Права частина: переписка або нотатки ---
        main_x = divider_x + 18
        main_w = x + w - main_x - 18

        if chat_selected == "japa":
            draw_minecraft_text(screen, t('japa_label'), font_title, (255, 255, 255), main_x, y + 18,
                                 shadow_color=(30, 30, 40), alpha=alpha)
            draw_minecraft_text(screen, t('japa_subtitle'), font_chat, (170, 200, 170), main_x, y + 48,
                                 shadow_color=(20, 30, 20), alpha=alpha)

            header_h = 84
            input_h = 54
            input_margin = 18
            msg_area_top = y + header_h
            msg_area_height = h - header_h - input_h - input_margin * 2
            msg_area_width = main_w

            if message_dirty or message_area_width != msg_area_width:
                rebuild_message_blocks(msg_area_width)

            spacing = 8
            content_height = sum(b["height"] for b in message_blocks) + max(0, len(message_blocks) - 1) * spacing
            scroll_min = min(0, msg_area_height - content_height)
            chat_scroll_target = max(min(chat_scroll_target, 0), scroll_min)
            chat_scroll_offset += (chat_scroll_target - chat_scroll_offset) * min(1.0, 0.25 * dt_scale)
            if abs(chat_scroll_target - chat_scroll_offset) < 0.5:
                chat_scroll_offset = chat_scroll_target

            clip_rect = pygame.Rect(main_x, msg_area_top, main_w, msg_area_height)
            prev_clip = screen.get_clip()
            screen.set_clip(clip_rect)
            cursor_y = msg_area_top + chat_scroll_offset
            now_time = time.time()
            for block in message_blocks:
                bh = block["height"]
                if cursor_y + bh >= clip_rect.top and cursor_y <= clip_rect.bottom:
                    # Плавна поява нового повідомлення: fade-in + невеликий зсув знизу вгору
                    created_at = block.get("created_at", 0.0)
                    if created_at > 0:
                        anim_t = max(0.0, min(1.0, (now_time - created_at) / MESSAGE_ANIM_DURATION))
                    else:
                        anim_t = 1.0
                    anim_ease = 1 - (1 - anim_t) ** 3  # ease-out cubic
                    anim_alpha_mult = anim_ease
                    anim_y_off = (1 - anim_ease) * 16
                    block_alpha = int(max(0, min(255, alpha * anim_alpha_mult)))
                    draw_y = cursor_y + anim_y_off

                    if block.get("type") == "image":
                        img_w = block["img_w"]
                        img_h = block["img_h"]
                        bubble_w = img_w + 16
                        bubble_x = (main_x + main_w - 24 - bubble_w) if block["align"] == "right" else (main_x + 24)
                        bubble_rect = pygame.Rect(bubble_x, draw_y, bubble_w, bh)
                        draw_rounded_alpha_rect(screen, block["color"], bubble_rect, radius=14,
                                                 alpha=int(190 * frac * anim_alpha_mult))
                        img_surf = get_screenshot_surface(block["image_path"], img_w, img_h + 4)
                        if img_surf:
                            img_copy = img_surf.copy()
                            img_copy.set_alpha(block_alpha)
                            screen.blit(img_copy, (bubble_x + 8, draw_y + 8))
                    elif block.get("type") == "image_missing":
                        pass
                    elif block["align"] == "center":
                        lines = block["lines"]
                        text_w = max((font_chat.size(line)[0] for line in lines), default=0)
                        pill_w = min(text_w + 24, main_w)
                        pill_x = main_x + (main_w - pill_w) / 2
                        pill_rect = pygame.Rect(pill_x, draw_y, pill_w, bh)
                        draw_rounded_alpha_rect(screen, (50, 50, 55), pill_rect, radius=bh // 2,
                                                 alpha=int(160 * frac * anim_alpha_mult))
                        for i, line in enumerate(lines):
                            line_w = font_chat.size(line)[0]
                            lx = main_x + (main_w - line_w) / 2
                            draw_minecraft_text(screen, line, font_chat, block["text_color"], lx, draw_y + 5 + i * 24,
                                                 shadow_color=(20, 20, 25), alpha=block_alpha)
                    else:
                        lines = block["lines"]
                        text_w = max((font_chat.size(line)[0] for line in lines), default=0)
                        bubble_w = min(text_w + 24, main_w - 24)
                        bubble_x = (main_x + main_w - 24 - bubble_w) if block["align"] == "right" else (main_x + 24)
                        bubble_rect = pygame.Rect(bubble_x, draw_y, bubble_w, bh)
                        draw_rounded_alpha_rect(screen, block["color"], bubble_rect, radius=14,
                                                 alpha=int(190 * frac * anim_alpha_mult))
                        for i, line in enumerate(lines):
                            draw_minecraft_text(screen, line, font_chat, block["text_color"], bubble_x + 12, draw_y + 8 + i * 24,
                                                 shadow_color=(20, 20, 25), alpha=block_alpha)
                cursor_y += bh + spacing
            screen.set_clip(prev_clip)

            input_y = y + h - input_h - input_margin
            shot_btn_w = 54
            input_gap = 10
            input_w = main_w - shot_btn_w - input_gap
            chat_input_field.draw(main_x, input_y, input_w, input_h, alpha, True, placeholder=t('input_placeholder'))
            screenshot_button.update(mouse_pos, frac, main_x + input_w + input_gap + shot_btn_w / 2,
                                      input_y + input_h / 2, shot_btn_w, input_h)

        elif chat_selected == "notes":
            draw_minecraft_text(screen, t('notes_label'), font_title, (255, 255, 255), main_x, y + 18,
                                 shadow_color=(30, 30, 40), alpha=alpha)
            draw_minecraft_text(screen, t('notes_subtitle'), font_chat, (170, 200, 200), main_x, y + 48,
                                 shadow_color=(20, 30, 30), alpha=alpha)
            notes_clear_button.update(mouse_pos, frac, main_x + main_w - 70, y + 30, 130, 40)

            header_h = 84
            bottom_margin = 24
            area_top = y + header_h
            area_height = h - header_h - bottom_margin
            area_width = main_w

            cursor_on = (pygame.time.get_ticks() // 500) % 2 == 0
            display_buffer = notes_buffer + ("|" if cursor_on and not pending_clear_notes else "")
            notes_lines = wrap_multiline_text(display_buffer, font_chat, max(40, area_width - 24))
            line_h = 24
            content_height = len(notes_lines) * line_h
            scroll_min = min(0, area_height - content_height)
            notes_scroll_target = max(min(notes_scroll_target, 0), scroll_min)
            notes_scroll_offset += (notes_scroll_target - notes_scroll_offset) * min(1.0, 0.25 * dt_scale)
            if abs(notes_scroll_target - notes_scroll_offset) < 0.5:
                notes_scroll_offset = notes_scroll_target

            notes_bg_rect = pygame.Rect(main_x, area_top, area_width, area_height)
            draw_rounded_alpha_rect(screen, (45, 45, 50), notes_bg_rect, radius=14, alpha=int(150 * frac))

            clip_rect = pygame.Rect(main_x + 6, area_top + 6, area_width - 12, area_height - 12)
            prev_clip = screen.get_clip()
            screen.set_clip(clip_rect)
            cy = area_top + 12 + notes_scroll_offset
            for line in notes_lines:
                if cy + line_h >= clip_rect.top and cy <= clip_rect.bottom:
                    draw_minecraft_text(screen, line, font_chat, (225, 225, 230), main_x + 14, cy,
                                         shadow_color=(15, 15, 20), alpha=alpha)
                cy += line_h
            screen.set_clip(prev_clip)

            if pending_clear_notes:
                overlay = pygame.Surface((area_width, area_height), pygame.SRCALPHA)
                overlay.fill((10, 10, 14, int(190 * frac)))
                screen.blit(overlay, (main_x, area_top))
                confirm_text = truncate_text_to_width(t('clear_notes_confirm_title'), font_title, area_width - 60)
                ctw = font_title.size(confirm_text)[0]
                draw_minecraft_text(screen, confirm_text, font_title, (255, 255, 255),
                                     main_x + area_width / 2 - ctw / 2, area_top + area_height / 2 - 60,
                                     shadow_color=(30, 10, 10), alpha=alpha)
                notes_clear_confirm_button.update(mouse_pos, frac, main_x + area_width / 2 - 90,
                                                   area_top + area_height / 2 + 20, 160, 54)
                notes_clear_cancel_button.update(mouse_pos, frac, main_x + area_width / 2 + 90,
                                                  area_top + area_height / 2 + 20, 160, 54)
            else:
                notes_clear_confirm_button.reset()
                notes_clear_cancel_button.reset()
        else:
            placeholder_text = truncate_text_to_width(t('select_chat_placeholder'), font_chat, main_w - 28)
            pw = font_chat.size(placeholder_text)[0] + 28
            ph = 40
            px = main_x + (main_w - pw) / 2
            py = y + h / 2 - ph / 2
            draw_rounded_alpha_rect(screen, (60, 60, 66), (px, py, pw, ph), radius=ph // 2, alpha=int(170 * frac))
            draw_minecraft_text(screen, placeholder_text, font_chat, (200, 200, 205),
                                 px + 14, py + 9, shadow_color=(20, 20, 25), alpha=alpha)
    else:
        sidebar_menu_button.reset()
        profile_button.reset()
        call_open_button.reset()
        notes_clear_button.reset()
        notes_clear_confirm_button.reset()
        notes_clear_cancel_button.reset()
        screenshot_button.reset()

    # --- Панель дзвінка: демонстраційний дзвінок (навіть "самому собі") ---
    if call_panel.effective_alpha > 0:
        frac = call_panel.effective_alpha / 255.0
        alpha = call_panel.effective_alpha
        x, y, w, h = call_panel.draw_frame()

        cur_acc = accounts[active_account] if 0 <= active_account < len(accounts) else None
        center_x = x + w / 2
        avatar_size = 150
        center_y = y + 60 + avatar_size / 2

        # ПУЛЬСАЦІЯ ПОВНІСТЮ ЗАЛЕЖИТЬ ВІД ГУЧНОСТІ МІКРОФОНА.
        # Тиша -> кільце майже не видно. Говориш тихо -> маленький пульс.
        # Говориш голосно -> кільце стає значно більшим і яскравішим.
        effective_level = mic_level if call_mic_on else 0.0

        # Прибираємо мінімальну незалежну від звуку пульсацію: тепер
        # розмір/яскравість змінюються тільки від реального RMS рівня мікрофона.
        audio_level = max(0.0, min(1.0, effective_level))
        pulse_radius = int(avatar_size / 2 + 5 + avatar_size * (audio_level * 0.35))
        pulse_alpha = int((audio_level * 185) * frac)
        pulse_width = max(2, int(2 + audio_level * 7))

        glow_surf = pygame.Surface((w, int(avatar_size * 2.8)), pygame.SRCALPHA)
        glow_center = (int(w / 2), int(avatar_size * 1.1))

        if audio_level > 0.002:
            # Одне основне кільце + м'яке світіння. Вони масштабуються
            # прямо пропорційно гучності мікрофона.
            for glow_i, extra in enumerate((16, 9, 4)):
                radius = pulse_radius + extra
                ga = max(0, int(pulse_alpha * (0.22 - glow_i * 0.05)))
                pygame.draw.circle(
                    glow_surf, (150, 210, 190, ga), glow_center, radius, width=pulse_width
                )

            pygame.draw.circle(
                glow_surf,
                (180, 230, 210, min(210, pulse_alpha)),
                glow_center,
                pulse_radius,
                width=pulse_width
            )

        glow_surf.set_alpha(int(255 * frac))
        screen.blit(glow_surf, (x, int(center_y - avatar_size * 1.1)))

        avatar_surf = get_avatar_surface(cur_acc, avatar_size).copy()
        avatar_surf.set_alpha(alpha)
        screen.blit(avatar_surf, (center_x - avatar_size / 2, center_y - avatar_size / 2))

        username_display = cur_acc["username"] if cur_acc else ""
        uname_disp = truncate_text_to_width(username_display, font_title, w - 60)
        uname_w = font_title.size(uname_disp)[0]
        draw_minecraft_text(screen, uname_disp, font_title, (255, 255, 255),
                             center_x - uname_w / 2, center_y + avatar_size / 2 + 16,
                             shadow_color=(30, 30, 40), alpha=alpha)

        status_disp = truncate_text_to_width(t('call_status_self'), font_chat, w - 60)
        status_w = font_chat.size(status_disp)[0]
        draw_minecraft_text(screen, status_disp, font_chat, (170, 200, 190),
                             center_x - status_w / 2, center_y + avatar_size / 2 + 48,
                             shadow_color=(20, 30, 25), alpha=alpha)

        call_elapsed = max(0.0, time.time() - call_start_time)
        mm = int(call_elapsed // 60)
        ss = int(call_elapsed % 60)
        timer_text = f"{mm:02d}:{ss:02d}"
        timer_w = font_chat.size(timer_text)[0]
        draw_minecraft_text(screen, timer_text, font_chat, (200, 200, 205),
                             center_x - timer_w / 2, center_y + avatar_size / 2 + 74,
                             shadow_color=(20, 20, 25), alpha=alpha)

        mic_toggle_button.update(mouse_pos, frac, center_x - 130, y + h - 60, 220, 56)
        end_call_button.update(mouse_pos, frac, center_x + 130, y + h - 60, 220, 56)
    else:
        mic_toggle_button.reset()
        end_call_button.reset()

    pygame.display.flip()
    clock.tick(0)  # без обмеження FPS