"""Разовый импорт метаданных: обложки, жанры, описания, стартовые цены."""
import time

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from tracker.models import Game, PriceSnapshot
from tracker.steam import fetch_meta


class Command(BaseCommand):
    help = "Импортирует метаданные игр из Steam (по одной, с паузой 2 с)"

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true",
                            help="обновить даже игры, у которых метаданные уже есть")

    def handle(self, *args, **options):
        qs = Game.objects.filter(is_active=True)
        if not options["all"]:
            qs = qs.filter(meta_updated_at__isnull=True)
        games = list(qs.order_by("appid"))
        self.stdout.write(f"Игр к импорту: {len(games)}")

        ok = 0
        for i, game in enumerate(games, 1):
            info = fetch_meta(game.appid, cc=settings.STEAM_CC, lang=settings.STEAM_LANG)
            if info is None:
                self.stdout.write(self.style.WARNING(f"[{i}/{len(games)}] {game.appid}: нет данных"))
                time.sleep(2)
                continue

            game.developers = info.get("developers", "")
            game.publishers = info.get("publishers", "")
            game.release_date = info.get("release_date", "")
            game.platforms = info.get("platforms", "")
            game.categories = info.get("categories", "")
            game.name = info["name"] or game.name
            game.header_image = info["header_image"]
            game.short_description = info["short_description"]
            game.genres = info["genres"]
            game.final_price = info["final_price"]
            game.initial_price = info["initial_price"]
            game.discount_percent = info["discount_percent"]
            game.currency = info["currency"]
            game.is_available = info["is_available"]
            now = timezone.now()
            game.meta_updated_at = now
            game.price_updated_at = now
            game.save()

            if not game.snapshots.exists() and game.final_price is not None:
                PriceSnapshot.objects.create(
                    game=game, price=game.final_price,
                    initial_price=game.initial_price,
                    discount_percent=game.discount_percent,
                    captured_at=now, source="steam",
                )
            ok += 1
            if i % 10 == 0:
                self.stdout.write(f"[{i}/{len(games)}] готово")
            time.sleep(2)  # пауза против лимита Steam

        self.stdout.write(self.style.SUCCESS(f"Импортировано: {ok}/{len(games)}"))