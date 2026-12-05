from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CatalogFilterForm, LoginForm, RegisterForm, WatchItemForm
from .models import Game, WatchItem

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
    """Карточка игры + форма добавления в избранное."""
    game = get_object_or_404(Game, appid=appid)
    snapshots = game.snapshots.order_by("captured_at")[:90]

    # Проверяем, есть ли уже эта игра в избранном у пользователя.
    already_watching = None
    if request.user.is_authenticated:
        already_watching = WatchItem.objects.filter(
            user=request.user, game=game
        ).first()

    if request.method == "POST" and request.user.is_authenticated:
        form = WatchItemForm(request.POST, game=game)
        if form.is_valid():
            try:
                watch_item = form.save(commit=False)
                watch_item.user = request.user
                watch_item.game = game
                watch_item.save()
                messages.success(request, f"«{game.name}» добавлена в избранное.")
                return redirect("game_detail", appid=game.appid)  # PRG
            except IntegrityError:
                # UniqueConstraint(user, game) сработал — дубликат.
                messages.warning(request, "Эта игра уже в вашем избранном.")
                return redirect("game_detail", appid=game.appid)
    else:
        form = WatchItemForm(game=game) if request.user.is_authenticated else None

    return render(request, "tracker/game_detail.html", {
        "game": game,
        "snapshots": snapshots,
        "form": form,
        "already_watching": already_watching,
    })


def remove_from_watchlist(request, appid):
    """Удалить игру из избранного (только POST)."""
    if request.method != "POST":
        return redirect("game_detail", appid=appid)
    if not request.user.is_authenticated:
        return redirect("login")
    game = get_object_or_404(Game, appid=appid)
    WatchItem.objects.filter(user=request.user, game=game).delete()
    messages.info(request, f"«{game.name}» удалена из избранного.")
    return redirect("game_detail", appid=game.appid)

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

def my_watchlist(request):
    """Страница пользователя: все его отслеживаемые игры."""
    if not request.user.is_authenticated:
        return redirect("login")
    items = (
        WatchItem.objects.filter(user=request.user)
        .select_related("game")
        .order_by("-id")
    )
    return render(request, "tracker/my_watchlist.html", {"items": items})


def profile(request):
    """Профиль: статус привязки Telegram и токен для deep-link."""
    if not request.user.is_authenticated:
        return redirect("login")
    prof = request.user.profile
    return render(request, "tracker/profile.html", {"profile": prof})