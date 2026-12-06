from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (AvatarForm,CatalogFilterForm,CommentForm,LoginForm, RegisterForm,WatchItemForm,)
from .models import Game, Notification, WatchItem
from django.utils import timezone
from django.conf import settings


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
    # Запоминаем, где пользователь остановился: страница + все фильтры.
    request.session["last_catalog_url"] = request.get_full_path()
    return render(request, "tracker/catalog.html", {"page_obj": page_obj, "form": form})




def game_detail(request, appid):
    """Карточка игры + форма избранного + данные для графика цен."""
    game = get_object_or_404(Game, appid=appid)
    snapshots = list(game.snapshots.order_by("captured_at")[:120])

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
                return redirect("game_detail", appid=game.appid)
            except IntegrityError:
                messages.warning(request, "Эта игра уже в вашем избранном.")
                return redirect("game_detail", appid=game.appid)
    else:
        form = WatchItemForm(game=game) if request.user.is_authenticated else None

    # --- Данные для графика ---
    # Отбрасываем снапшоты без цены, чтобы дыры не ломали линию.
    points = [s for s in snapshots if s.price is not None]
    chart_payload = None
    price_stats = None

    if len(points) >= 2:
        chart_payload = {
            "labels": [timezone.localtime(s.captured_at).strftime("%d.%m") for s in points],
            "prices": [round(s.price / 100, 2) for s in points],
            "discounts": [s.discount_percent or 0 for s in points],
            "target": round(already_watching.target_price / 100, 2) if already_watching else None,
        }
        values = [s.price for s in points]
        price_stats = {
            "min": f"${min(values) / 100:.2f}",
            "max": f"${max(values) / 100:.2f}",
            "avg": f"${sum(values) / len(values) / 100:.2f}",
            "count": len(points),
        }

    back_url = request.session.get("last_catalog_url", "/")

    comments = game.comments.select_related("user").all()[:50]
    comment_form = CommentForm() if request.user.is_authenticated else None

    return render(request, "tracker/game_detail.html", {
        "game": game,
        "snapshots": snapshots,
        "form": form,
        "already_watching": already_watching,
        "chart_payload": chart_payload,
        "price_stats": price_stats,
        "back_url": back_url,
        "comments": comments,
        "comment_form": comment_form,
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
    return render(request, "tracker/profile.html", {
        "profile": prof,
        "bot_username": settings.BOT_USERNAME,
    })

def my_notifications(request):
    """История уведомлений пользователя: что создано и что отправлено в Telegram."""
    if not request.user.is_authenticated:
        return redirect("login")
    notifications = (
        Notification.objects.filter(user=request.user)
        .select_related("game")
        .order_by("-created_at")
    )
    stats = {
        "total": notifications.count(),
        "sent": notifications.filter(status="sent").count(),
        "pending": notifications.filter(status="pending").count(),
    }
    return render(request, "tracker/notifications.html", {
        "notifications": notifications,
        "stats": stats,
    })


def add_comment(request, appid):
    """Добавить комментарий к игре (только для залогиненных)."""
    game = get_object_or_404(Game, appid=appid)
    if not request.user.is_authenticated:
        return redirect("login")
    if request.method == "POST":
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.user = request.user
            comment.game = game
            comment.save()
            messages.success(request, "Комментарий добавлен.")
        else:
            messages.error(request, "Не удалось добавить комментарий.")
    return redirect("game_detail", appid=game.appid)