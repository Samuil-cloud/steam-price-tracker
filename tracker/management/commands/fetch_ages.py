"""Подтягивает возрастные ограничения (required_age) из Steam appdetails."""
import requests
from django.conf import settings
from django.core.management.base import BaseCommand

from tracker.models import Game

URL = "https://store.steampowered.com/api/appdetails"


class Command(BaseCommand):
    help = "Заполняет поле required_age у всех активных игр из Steam API"

    def handle(self, *args, **options):
        updated = 0
        for game in Game.objects.filter(is_active=True):
            resp = requests.get(
                URL,
                params={"appids": game.appid, "cc": settings.STEAM_CC, "l": settings.STEAM_LANG},
                timeout=10,
            )
            resp.raise_for_status()
            payload = resp.json().get(str(game.appid), {})
            if not payload.get("success"):
                self.stdout.write(f"  {game.name}: API не отдал данные")
                continue

            # required_age приходит строкой ("18", "0" или ""), приводим к числу.
            raw = payload.get("data", {}).get("required_age", "") or ""
            try:
                age = int(raw)
            except ValueError:
                age = 0

            if game.required_age != age:
                game.required_age = age
                game.save(update_fields=["required_age"])
                updated += 1
            self.stdout.write(f"  {game.name}: {age}+")

        self.stdout.write(self.style.SUCCESS(f"Обновлено возрастов: {updated}"))