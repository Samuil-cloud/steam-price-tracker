import json
from pathlib import Path

from django.core.management.base import BaseCommand

from tracker.models import Game


class Command(BaseCommand):
    help = "Загружает игры из фикстуры tracker/fixtures/games.json"

    def handle(self, *args, **options):
        # fixtures лежит в tracker/fixtures/games.json
        fixtures_path = Path(__file__).parent.parent.parent / "fixtures" / "games.json"
        with open(fixtures_path, encoding="utf-8") as f:
            games_data = json.load(f)

        created = 0
        for item in games_data:
            game, was_created = Game.objects.get_or_create(
                appid=item["appid"],
                defaults={"name": item["name"], "is_active": True},
            )
            if was_created:
                created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Добавлено новых игр: {created}, всего в каталоге: {Game.objects.count()}"
        ))