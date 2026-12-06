"""Генерирует демонстрационную историю цен (source='demo') за N дней."""
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from tracker.models import Game, PriceSnapshot


class Command(BaseCommand):
    help = "Генерирует демо-историю цен для всех активных игр"

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=60,
                            help="Сколько дней истории сгенерировать")

    def handle(self, *args, **options):
        days = options["days"]
        now = timezone.now()
        created_total = 0

        for game in Game.objects.filter(is_active=True):
            # База — «полная» цена игры. Если её нет — берём текущую.
            base = game.initial_price or game.final_price or 0
            if base <= 0:
                self.stdout.write(f"  {game.name}: бесплатная — пропуск")
                continue

            # Удаляем ТОЛЬКО старые демо-снапшоты. Реальные (source='steam') не трогаем.
            deleted, _ = PriceSnapshot.objects.filter(game=game, source="demo").delete()

            # Генератор с зерном = appid: один и тот же appid → один и тот же график.
            rng = random.Random(game.appid)

            # Две распродажи: (начало, конец в «днях назад», скидка %).
            # Окна считаются от days, поэтому работают и при --days 30.
            sales = [
                (int(days * 0.75), int(days * 0.62), rng.choice([25, 33, 50])),
                (int(days * 0.25), int(days * 0.15), rng.choice([50, 60, 75])),
            ]

            snapshots = []
            for days_ago in range(days, 0, -1):
                captured = now - timedelta(days=days_ago)

                discount = 0
                for start, end, pct in sales:
                    if end <= days_ago <= start:
                        discount = pct
                        break

                if discount:
                    price = round(base * (1 - discount / 100))
                else:
                    price = round(base * (1 + rng.uniform(-0.02, 0.02)))
                price = max(price, 1)  # цена не может быть нулём у платной игры

                snapshots.append(PriceSnapshot(
                    game=game,
                    price=price,
                    initial_price=base if discount else price,
                    discount_percent=discount,
                    captured_at=captured,
                    source="demo",
                ))

            # bulk_create — один INSERT на все 60 строк вместо 60 запросов.
            PriceSnapshot.objects.bulk_create(snapshots)
            created_total += len(snapshots)
            self.stdout.write(
                f"  {game.name}: +{len(snapshots)} снапшотов (старых демо удалено: {deleted})"
            )

        self.stdout.write(self.style.SUCCESS(f"Готово: {created_total} демо-снапшотов"))