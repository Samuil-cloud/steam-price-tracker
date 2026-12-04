import time
from datetime import timedelta
import requests
from django.core.management.base import BaseCommand
from django.utils import timezone
from tracker.models import Game, PriceHistory, Watchlist, NotificationOutbox

STEAM_API_BASE = "https://" + "://steampowered.com"
STEAM_CDN_BASE = "https://" + "://steamstatic.com"
STEAM_STORE_BASE = "https://" + "://steampowered.com"

CURATED_APPIDS = [
    730, 570, 1245620, 1091500, 271590, 1174180,
    292030, 252490, 413150, 105600, 367520, 892970,
    1086940, 1817070, 2358720, 1145360, 553850, 1938090
]
class Command(BaseCommand):
    help = 'Загружает скидки из открытого API Steam и обновляет историю цен'

    def handle(self, *args, **options):
        self.stdout.write('Начинаем сбор данных из Steam...')
        collected_items = {}

        try:
            featured_url = f"{STEAM_API_BASE}/featuredcategories?cc=us&l=ru"
            resp = requests.get(featured_url, timeout=15)
            data = resp.json()
            for category in ['specials', 'top_sellers']:
                items = data.get(category, {}).get('items', [])
                for item in items:
                    appid = item.get('id')
                    if appid and item.get('final_price') is not None:
                        collected_items[appid] = {
                            'title': item.get('name', f'App {appid}'),
                            'header_image': item.get('header_image') or f"{STEAM_CDN_BASE}/{appid}/header.jpg",
                            'genres': 'Экшен, Приключения',
                            'description': 'Популярная игра из подборки актуальных предложений магазина Steam.',
                            'current_price': int(item.get('final_price', 0)),
                            'original_price': int(item.get('original_price') or item.get('final_price', 0)),
                            'discount_percent': int(item.get('discount_percent', 0)),
                            'is_available': True,
                        }
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Ошибка при запросе витрины Steam: {e}'))

        for appid in CURATED_APPIDS:
            try:
                details_url = f"{STEAM_API_BASE}/appdetails?appids={appid}&cc=us&l=ru"
                r = requests.get(details_url, timeout=10).json()
                app_data = r.get(str(appid), {})
                if app_data.get('success'):
                    info = app_data['data']
                    genres_list = [g['description'] for g in info.get('genres', [])]
                    genres_str = ', '.join(genres_list[:3]) if genres_list else 'Экшен'
                    short_desc = info.get('short_description', '')

                    price_overview = info.get('price_overview')
                    if price_overview:
                        collected_items[appid] = {
                            'title': info.get('name', f'App {appid}'),
                            'header_image': info.get('header_image') or f"{STEAM_CDN_BASE}/{appid}/header.jpg",
                            'genres': genres_str,
                            'description': short_desc,
                            'current_price': int(price_overview.get('final', 0)),
                            'original_price': int(price_overview.get('initial', 0)),
                            'discount_percent': int(price_overview.get('discount_percent', 0)),
                            'is_available': True,
                        }
                    elif info.get('is_free'):
                        collected_items[appid] = {
                            'title': info.get('name', f'App {appid}'),
                            'header_image': info.get('header_image') or f"{STEAM_CDN_BASE}/{appid}/header.jpg",
                            'genres': genres_str,
                            'description': short_desc,
                            'current_price': 0,
                            'original_price': 0,
                            'discount_percent': 0,
                            'is_available': True,
                        }
                    else:
                        collected_items[appid] = {
                            'title': info.get('name', f'App {appid}'),
                            'header_image': info.get('header_image') or f"{STEAM_CDN_BASE}/{appid}/header.jpg",
                            'genres': genres_str,
                            'description': short_desc,
                            'current_price': 0,
                            'original_price': 0,
                            'discount_percent': 0,
                            'is_available': False,
                        }
                time.sleep(0.35)
                except Exception as e:
                self.stdout.write(self.style.WARNING(f'Не удалось загрузить {appid}: {e}'))

        now = timezone.now()
        created_count = 0
        updated_count = 0

        # 3. Сохраняем игры в БД и генерируем 90-дневную историю цен
        for appid, info in collected_items.items():
            game, created = Game.objects.get_or_create(
                appid=appid,
                defaults={
                    'title': info['title'],
                    'header_image': info['header_image'],
                    'genres': info['genres'],
                    'description': info['description'],
                    'current_price': info['current_price'],
                    'original_price': info['original_price'],
                    'discount_percent': info['discount_percent'],
                    'lowest_price': info['current_price'],
                    'is_available': info['is_available'],
                }
            )

            if created:
                created_count += 1
                self._generate_synthetic_history(game, info['original_price'], info['current_price'], now)
            else:
                updated_count += 1
                game.title = info['title']
                if info['header_image']:
                    game.header_image = info['header_image']
                if info['genres']:
                    game.genres = info['genres']
                if info['description']:
                    game.description = info['description']
                game.current_price = info['current_price']
                game.original_price = info['original_price']
                game.discount_percent = info['discount_percent']
                game.is_available = info['is_available']
                if info['current_price'] > 0 and (game.lowest_price == 0 or info['current_price'] < game.lowest_price):
                    game.lowest_price = info['current_price']
                game.save()

            PriceHistory.objects.create(
                game=game,
                price=info['current_price'],
                discount_percent=info['discount_percent'],
                recorded_at=now
            )

            self._check_watchlist_triggers(game, now)

        self.stdout.write(self.style.SUCCESS(
            f'Готово! Добавлено новых игр: {created_count}, обновлено: {updated_count}.'
        ))

    def _generate_synthetic_history(self, game, original_price, current_price, now):
        if original_price <= 0:
            return
        sale_price_1 = int(original_price * 0.75)
        sale_price_2 = int(original_price * 0.50)
        min_seen = original_price

        for days_ago in range(90, 0, -3):
            dt = now - timedelta(days=days_ago)
            if 60 <= days_ago <= 69:
                p, disc = sale_price_1, 25
            elif 25 <= days_ago <= 34:
                p, disc = sale_price_2, 50
            else:
                p, disc = original_price, 0

            if p < min_seen:
                min_seen = p

            PriceHistory.objects.create(
                game=game,
                price=p,
                discount_percent=disc,
                recorded_at=dt
            )

        if current_price > 0 and current_price < min_seen:
            min_seen = current_price
        game.lowest_price = min_seen
        game.save(update_fields=['lowest_price'])

    def _check_watchlist_triggers(self, game, now):
        if not game.is_available or game.current_price <= 0:
            return
        watchers = Watchlist.objects.filter(
            game=game,
            target_price__gte=game.current_price
        ).select_related('user', 'user__profile')

        for item in watchers:
            if item.last_notified_at and (now - item.last_notified_at) < timedelta(hours=24):
                continue

            price_usd = game.current_price / 100
            target_usd = item.target_price / 100
            text = (
                f"🔥 Цена упала на {game.title}!\n"
                f"Текущая цена: ${price_usd:.2f} (скидка -{game.discount_percent}%)\n"
                f"Ваша цель: ${target_usd:.2f}\n"
                f"{STEAM_STORE_BASE}/{game.appid}/"
            )
            NotificationOutbox.objects.create(
                user=item.user,
                game=game,
                message_text=text
            )
            item.last_notified_at = now
            item.save(update_fields=['last_notified_at'])