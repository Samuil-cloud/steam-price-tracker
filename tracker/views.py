from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .forms import CatalogFilterForm
from .models import Game


def catalog(request):
    """Главная: каталог с фильтрами и пагинацией."""
    form = CatalogFilterForm(request.GET)
    games = Game.objects.filter(is_active=True)

    if form.is_valid():
        data = form.cleaned_data
        if data.get("q"):
            games = games.filter(name__icontains=data["q"])
        if data.get("genre"):
            games = games.filter(genres__icontains=data["genre"])
        if data.get("only_discount"):
            games = games.filter(discount_percent__gt=0)
        sort = data.get("sort") or "-discount_percent"
        games = games.order_by(sort)

    paginator = Paginator(games, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "tracker/catalog.html", {
        "page_obj": page_obj,
        "form": form,
    })


def game_detail(request, appid):
    """Карточка игры. Пока заглушка."""
    game = get_object_or_404(Game, appid=appid)
    return render(request, "tracker/game_detail.html", {"game": game})