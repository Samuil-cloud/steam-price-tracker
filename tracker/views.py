from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (AvatarForm,CatalogFilterForm,CommentForm,LoginForm, RegisterForm,WatchItemForm,)
from .models import Comment, Game, Notification, WatchItem
from django.utils import timezone
from django.conf import settings

from uuid import uuid4
from .decorators import check_banned
from .models import CommentReport
from django.db.models import Q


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
        avg_val = sum(values) / len(values)
        saving_cents = (game.initial_price - game.final_price) if (game.initial_price and game.final_price) else 0
        diff_pct = round((avg_val - game.final_price) / avg_val * 100) if (
                    avg_val > 0 and game.final_price is not None) else 0

        price_stats = {
            "min": f"${min(values) / 100:.2f}",
            "max": f"${max(values) / 100:.2f}",
            "avg": f"${avg_val / 100:.2f}",
            "count": len(points),
            "saving": f"${saving_cents / 100:.2f}" if saving_cents > 0 else None,
            "diff_percent": diff_pct,
        }

    back_url = request.session.get("last_catalog_url", "/")


    if request.user.is_authenticated and request.user.is_staff:
        # Админ видит всё, включая комментарии забаненных
        comments = game.comments.select_related("user", "user__profile").all()[:50]
    elif request.user.is_authenticated:
        # Обычный юзер видит незабаненные + свои собственные
        comments = game.comments.select_related("user", "user__profile").filter(
            Q(user__profile__is_banned=False) | Q(user=request.user)
        )[:50]
    else:
        # Гость видит только незабаненные
        comments = game.comments.select_related("user", "user__profile").filter(
            user__profile__is_banned=False
        )[:50]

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
    """Профиль: статус привязки Telegram, токен для deep-link и аватар."""
    if not request.user.is_authenticated:
        return redirect("login")
    prof = request.user.profile

    # Удаление аватара — отдельный POST-путь (своя кнопка).
    if request.method == "POST" and request.POST.get("remove_avatar"):
        prof.avatar = None
        prof.save(update_fields=["avatar"])
        messages.success(request, "Аватар удалён.")
        return redirect("profile")

    # Загрузка/смена аватара.
    if request.method == "POST":
        form = AvatarForm(request.POST, request.FILES, instance=prof)
        if form.is_valid():
            if request.FILES.get("avatar"):
                form.save()
                messages.success(request, "Аватар обновлён.")
            else:
                messages.info(request, "Файл не выбран — аватар остался прежним.")
            return redirect("profile")
    else:
        form = AvatarForm(instance=prof)

    return render(request, "tracker/profile.html", {
        "profile": prof,
        "bot_username": settings.BOT_USERNAME,
        "avatar_form": form,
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

@check_banned
def add_comment(request, appid):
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




@check_banned
def unlink_telegram(request):
    """Отвязать Telegram и сгенерировать новый токен привязки."""
    if not request.user.is_authenticated:
        return redirect("login")
    if request.method == "POST":
        prof = request.user.profile
        prof.telegram_chat_id = None
        prof.telegram_username = ""
        prof.link_token = uuid4().hex
        prof.save(update_fields=["telegram_chat_id", "telegram_username", "link_token"])
        messages.success(request, "Telegram отвязан. Новый токен привязки создан.")
    return redirect("profile")

@check_banned
def test_notification(request):
    """Отправить тестовое уведомление в Telegram."""
    if not request.user.is_authenticated:
        return redirect("login")
    prof = request.user.profile
    if not prof.telegram_chat_id:
        messages.error(request, "Сначала привяжи Telegram в профиле.")
        return redirect("profile")
    if request.method == "POST":
        from tracker.models import Notification
        from tracker.bot import send_pending_notifications

        text = (
            f"🔔 <b>Тестовое уведомление</b>\n"
            f"Привет, {request.user.username}! Если ты видишь это сообщение — "
            f"бот работает корректно."
        )
        Notification.objects.create(
            user=request.user,
            game=None,
            price=0,
            target_price=0,
            text=text,
            status="pending",
        )
        send_pending_notifications()
        messages.success(request, "Тестовое уведомление отправлено. Проверь Telegram.")
    return redirect("profile")

@check_banned
def edit_comment(request, pk):
    """Редактирование комментария: только автор."""
    if not request.user.is_authenticated:
        return redirect("login")
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user != request.user:
        messages.error(request, "Можно редактировать только свои комментарии.")
        return redirect("game_detail", appid=comment.game.appid)

    if request.method == "POST":
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            edited = form.save(commit=False)
            edited.updated_at = timezone.now()
            edited.save()
            messages.success(request, "Комментарий изменён.")
            return redirect("game_detail", appid=comment.game.appid)
    else:
        form = CommentForm(instance=comment)

    return render(request, "tracker/comment_edit.html", {
        "form": form,
        "comment": comment,
    })


@check_banned
def delete_comment(request, pk):
    """Удаление комментария: только автор, только POST."""
    if not request.user.is_authenticated:
        return redirect("login")
    comment = get_object_or_404(Comment, pk=pk)
    if comment.user != request.user:
        messages.error(request, "Можно удалять только свои комментарии.")
        return redirect("game_detail", appid=comment.game.appid)

    appid = comment.game.appid
    if request.method == "POST":
        comment.delete()
        messages.success(request, "Комментарий удалён.")
    return redirect("game_detail", appid=appid)



@login_required
@check_banned
def report_comment(request, pk):
    """Создать жалобу на комментарий."""
    comment = get_object_or_404(Comment, pk=pk)
    if request.method == 'POST':
        reason = request.POST.get('reason', 'Нецензурное содержание')
        CommentReport.objects.create(
            comment=comment,
            reporter=request.user,
            reason=reason
        )
        messages.success(request, "Жалоба отправлена модераторам.")
    return redirect(request.META.get('HTTP_REFERER', 'catalog'))