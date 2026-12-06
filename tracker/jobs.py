"""Фоновые джобы для планировщика. Весь код здесь синхронный."""
from datetime import timedelta

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from django_apscheduler import util

from tracker.models import Game, Notification, PriceSnapshot, WatchItem
from tracker.steam import fetch_prices


@util.close_old_connections
def refresh_prices():
    """Обновляет цены всех активных игр и пишет снапшоты истории."""
    now = timezone.now()
    games = list(Game.objects.filter(is_active=True).order_by("price_updated_at"))
    if not games:
        print("[refresh_prices] каталог пуст")
        return

    prices = fetch_prices(
        [g.appid for g in games],
        cc=settings.STEAM_CC,
        lang=settings.STEAM_LANG,
    )

    updated = 0
    for game in games:
        info = prices.get(game.appid)
        if info is None:
            continue
        with transaction.atomic():
            game.final_price = info.get("final_price")
            game.initial_price = info.get("initial_price")
            game.discount_percent = info.get("discount_percent", 0)
            game.currency = info.get("currency", "USD")
            game.is_available = info.get("is_available", False)
            game.price_updated_at = now
            game.save(update_fields=[
                "final_price", "initial_price", "discount_percent",
                "currency", "is_available", "price_updated_at",
            ])
            last = game.snapshots.order_by("-captured_at").first()
            need_snapshot = (
                last is None
                or last.price != game.final_price
                or (now - last.captured_at) > timedelta(hours=24)
            )
            if need_snapshot and game.final_price is not None:
                PriceSnapshot.objects.create(
                    game=game, price=game.final_price,
                    initial_price=game.initial_price,
                    discount_percent=game.discount_percent,
                    captured_at=now, source="steam",
                )
        updated += 1
    print(f"[refresh_prices] обновлено {updated}/{len(games)} игр")


@util.close_old_connections
def check_price_alerts():
    """Проверить WatchItem: если цена <= цели, создать Notification."""
    now = timezone.now()
    items = (
        WatchItem.objects.filter(
            game__final_price__lte=models.F("target_price"),
            game__final_price__isnull=False,
        )
        .exclude(last_notified_at__gte=now - timedelta(hours=24))
        .select_related("game", "user")
    )
    created = 0
    for item in items:
        exists = Notification.objects.filter(
            user=item.user, game=item.game, status="pending",
        ).exists()
        if exists:
            continue
        text = (
            f"🔥 <b>{item.game.name}</b>\n"
            f"Цена упала до <b>{item.game.final_price_display}</b>!\n"
            f"Твоя цель: {item.target_price_display}"
        )
        Notification.objects.create(
            user=item.user, game=item.game, watch_item=item,
            price=item.game.final_price, target_price=item.target_price,
            text=text, status="pending",
        )
        item.last_notified_at = now
        item.save(update_fields=["last_notified_at"])
        created += 1
    print(f"[check_price_alerts] создано уведомлений: {created}")


@util.close_old_connections
def send_notifications():
    """Отправить pending-уведомления через бота."""
    from tracker.bot import send_pending_notifications
    send_pending_notifications()
    print("[send_notifications] готово")