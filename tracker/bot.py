"""Telegram-бот для привязки аккаунта и просмотра избранного."""
import logging

from asgiref.sync import sync_to_async
from django.conf import settings
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from tracker.models import Profile

logger = logging.getLogger(__name__)


# --- Синхронные ORM-функции (вызываются через sync_to_async) ---

def _link_profile(token: str, chat_id: str, username: str) -> str | None:
    """Найти профиль по токену, привязать Telegram, вернуть имя пользователя или None."""
    try:
        profile = Profile.objects.get(link_token=token)
        profile.telegram_chat_id = chat_id
        profile.telegram_username = username or ""
        profile.save()
        return profile.user.username  # user подгружается здесь же, в синхронном контексте
    except Profile.DoesNotExist:
        return None


def _get_watchlist(chat_id: str):
    """Вернуть список (game_name, target_price) для привязанного профиля, или None."""
    try:
        profile = Profile.objects.select_related("user").get(telegram_chat_id=chat_id)
    except Profile.DoesNotExist:
        return None
    items = list(profile.user.watch_items.select_related("game").all())
    return [(item.game.name, item.target_price) for item in items]


# --- Async-хендлеры Telegram ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start: приветствие. Если пришли по ссылке с токеном — сразу привязываем."""
    if context.args:
        token = context.args[0]
        chat_id = str(update.effective_chat.id)
        username = update.effective_user.username or ""
        result_username = await sync_to_async(_link_profile)(token, chat_id, username)
        if result_username:
            await update.message.reply_text(
                f"✅ Telegram привязан к аккаунту {result_username}!\n"
                f"Уведомления о снижении цен будут приходить сюда."
            )
        else:
            await update.message.reply_text(
                "❌ Ссылка устарела или токен неверный. Возьми новую в профиле на сайте."
            )
        return

    await update.message.reply_text(
        "Привет! Я бот Steam Tracker.\n\n"
        "Чтобы привязать Telegram к аккаунту, используй команду:\n"
        "/link <токен>\n\n"
        "Токен можно найти в профиле на сайте."
    )


async def link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Использование: /link <токен>")
        return

    token = context.args[0]
    chat_id = str(update.effective_chat.id)
    username = update.effective_user.username or ""

    # Вся ORM-логика внутри одной sync_to_async — никаких ленивых запросов наружу.
    result_username = await sync_to_async(_link_profile)(token, chat_id, username)

    if result_username is None:
        await update.message.reply_text("❌ Токен не найден. Проверь правильность.")
    else:
        await update.message.reply_text(f"✅ Telegram привязан к аккаунту {result_username}!")


async def watch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    items = await sync_to_async(_get_watchlist)(chat_id)

    if items is None:
        await update.message.reply_text(
            "Telegram не привязан. Используй /link <токен> из профиля на сайте."
        )
        return

    if not items:
        await update.message.reply_text("У тебя пока нет отслеживаемых игр.")
        return

    text = "📊 Твоё избранное:\n\n"
    for name, price in items:
        text += f"• {name} — цель: ${price / 100:.2f}\n"
    await update.message.reply_text(text)


async def error_handler(update, context):
    logger.error("Exception while handling an update:", exc_info=context.error)
    if update and update.effective_message:
        await update.effective_message.reply_text("Произошла ошибка. Попробуй ещё раз.")


def run_bot():
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN не настроен в .env")
        return

    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("link", link))
    application.add_handler(CommandHandler("watch", watch))
    application.add_error_handler(error_handler)

    logger.info("Бот запущен")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


def send_pending_notifications():
    """Отправить все pending-уведомления через бота. Вызывается из джобы."""
    from tracker.models import Notification

    pending = list(
        Notification.objects.filter(status="pending")
        .select_related("user__profile")
        .order_by("created_at")
    )

    if not pending:
        logger.info("Нет pending-уведомлений")
        return

    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN не настроен")
        return

    # Синхронный клиент Telegram (не async, т.к. джоба синхронная).
    import requests

    for notif in pending:
        profile = notif.user.profile
        if not profile.telegram_chat_id:
            logger.warning(f"У пользователя {notif.user.username} нет telegram_chat_id")
            notif.status = "failed"
            notif.save()
            continue

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": profile.telegram_chat_id,
            "text": notif.text,
            "parse_mode": "HTML",
        }

        try:
            resp = requests.post(url, json=payload, timeout=10)
            resp.raise_for_status()
            notif.status = "sent"
            from django.utils import timezone
            notif.sent_at = timezone.now()
            notif.save()
            logger.info(f"Уведомление {notif.id} отправлено пользователю {notif.user.username}")
        except Exception as e:
            logger.error(f"Ошибка отправки уведомления {notif.id}: {e}")
            notif.status = "failed"
            notif.save()