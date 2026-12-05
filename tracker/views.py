from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CatalogFilterForm, LoginForm, RegisterForm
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
        games = games.order_by(data.get("sort") or "-discount_percent")

    paginator = Paginator(games, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "tracker/catalog.html", {"page_obj": page_obj, "form": form})


def game_detail(request, appid):
    """Карточка игры: мета + последние 90 снапшотов для графика."""
    game = get_object_or_404(Game, appid=appid)
    # Берём последние 90 снапшотов, от старых к новым — так удобно рисовать график.
    snapshots = game.snapshots.order_by("captured_at")[:90]
    return render(request, "tracker/game_detail.html", {
        "game": game,
        "snapshots": snapshots,
    })

def register(request):
    """Регистрация: классика POST → is_valid → save → redirect."""
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # сразу входим после регистрации
            messages.success(request, "Аккаунт создан. Добро пожаловать!")
            return redirect("catalog")  # PRG: защита от повторной отправки формы
    else:
        form = RegisterForm()
    return render(request, "tracker/register.html", {"form": form})


def login_view(request):
    """Вход: AuthenticationForm сама сверяет пароль и отдаёт ошибку."""
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, "Вы вошли в аккаунт")
            return redirect("catalog")
    else:
        form = LoginForm(request)
    return render(request, "tracker/login.html", {"form": form})


def logout_view(request):
    """Выход только через POST: GET-ссылку на выход можно подсунуть жертве (CSRF)."""
    if request.method == "POST":
        logout(request)
        messages.info(request, "Вы вышли из аккаунта")
    return redirect("catalog")