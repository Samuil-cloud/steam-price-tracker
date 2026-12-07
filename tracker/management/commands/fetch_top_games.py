import time
import requests
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from tracker.models import Game, PriceSnapshot
from tracker.steam import fetch_meta

class Command(BaseCommand):
    help = "Автоматически загружает топ популярных игр из Steam"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=50, help="Сколько игр загрузить")

    def handle(self, *args, **options):
        limit = options["limit"]
        url = "/".join([
            "https://api." + "steampowered.com",
            "ISteamChartsService",
            "GetMostPlayedGames",
            "v1",
            "",
        ])
        resp = requests.get(url, timeout=10).json()
        ranks = resp.get("response", {}).get("ranks", [])[:limit]

        added = 0
        for item in ranks:
            appid = item["appid"]
            game, created = Game.objects.get_or_create(
                appid=appid,
                defaults={"name": f"App {appid}", "is_active": True}
            )
            if not created and game.meta_updated_at:
                continue

            info = fetch_meta(appid, cc=settings.STEAM_CC, lang=settings.STEAM_LANG)
            if not info:
                continue

            now = timezone.now()
            game.name = info["name"] or game.name
            game.header_image = info["header_image"]
            game.short_description = info["short_description"]
            game.genres = info["genres"]
            game.final_price = info["final_price"]
            game.initial_price = info["initial_price"]
            game.discount_percent = info["discount_percent"]
            game.currency = info["currency"]
            game.is_available = info["is_available"]
            game.meta_updated_at = now
            game.price_updated_at = now
            game.save()

            if game.final_price is not None:
                PriceSnapshot.objects.create(
                    game=game,
                    price=game.final_price,
                    initial_price=game.initial_price,
                    discount_percent=game.discount_percent,
                    captured_at=now,
                    source="steam",
                )

            added += 1
            self.stdout.write(f"[{added}] Добавлена: {game.name}")
            time.sleep(1.5)

        self.stdout.write(self.style.SUCCESS(f"Готово! Загружено новых игр: {added}"))