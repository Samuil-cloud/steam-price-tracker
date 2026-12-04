from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .models import Game


def catalog(request):
    """Главная: каталог активных игр с пагинацией по 12."""
    games = Game.objects.filter(is_active=True).order_by("-discount_percent", "name")
    paginator = Paginator(games, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "tracker/catalog.html", {"page_obj": page_obj})


def game_detail(request, appid):
    """Карточка игры. Пока заглушка, график добавим позже."""
    game = get_object_or_404(Game, appid=appid)
    return render(request, "tracker/game_detail.html", {"game": game})