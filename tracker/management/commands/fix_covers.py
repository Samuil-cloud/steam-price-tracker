"""Приводит URL обложек всех игр к рабочему CDN Steam."""
from django.core.management.base import BaseCommand

from tracker.models import Game

CDN = "https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg"


class Command(BaseCommand):
    help = "Заменяет header_image у всех игр на рабочий CDN-адрес"

    def handle(self, *args, **options):
        updated = 0
        for game in Game.objects.all():
            url = CDN.format(appid=game.appid)
            if game.header_image != url:
                game.header_image = url
                game.save(update_fields=["header_image"])
                updated += 1
        self.stdout.write(self.style.SUCCESS(f"Обновлено обложек: {updated}"))