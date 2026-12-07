import secrets

from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.contrib.auth.models import User


def money(cents):
    """Цены храним в центах (int), показываем как $14.99. None -> прочерк."""
    return "—" if cents is None else f"${cents / 100:.2f}"


class Game(models.Model):
    appid = models.PositiveIntegerField("Steam appid", unique=True)  # естественный ключ Steam
    name = models.CharField("Название", max_length=200)
    header_image = models.URLField("Обложка", blank=True)
    short_description = models.TextField("Описание", blank=True)
    genres = models.CharField("Жанры", max_length=200, blank=True)  # строкой, без M2M — проще
    developers = models.CharField("Разработчик", max_length=200, blank=True)
    publishers = models.CharField("Издатель", max_length=200, blank=True)
    release_date = models.CharField("Дата выхода", max_length=64, blank=True)
    platforms = models.CharField("Платформы", max_length=100, blank=True)
    categories = models.CharField("Особенности", max_length=300, blank=True)
    currency = models.CharField("Валюта", max_length=3, default="USD")
    initial_price = models.PositiveIntegerField("Базовая цена, центы", null=True, blank=True)
    final_price = models.PositiveIntegerField("Текущая цена, центы", null=True, blank=True)
    discount_percent = models.PositiveSmallIntegerField("Скидка, %", default=0)
    is_active = models.BooleanField("В каталоге", default=True)
    is_available = models.BooleanField("В продаже", default=True)
    required_age = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="Возрастное ограничение (0 = без ограничения)",
    )
    price_updated_at = models.DateTimeField("Цены обновлены", null=True, blank=True)
    meta_updated_at = models.DateTimeField("Метаданные обновлены", null=True, blank=True)
    created_at = models.DateTimeField("Добавлена", auto_now_add=True)

    class Meta:
        verbose_name = "Игра"
        verbose_name_plural = "Игры"
        ordering = ["-discount_percent", "name"]
        indexes = [models.Index(fields=["final_price"])]

    def __str__(self):
        return self.name

    # свойства ниже нужны, чтобы в шаблоне писать {{ game.final_price_display }}
    @property
    def final_price_display(self):
        return money(self.final_price)

    @property
    def initial_price_display(self):
        return money(self.initial_price)

    @property
    def has_discount(self):
        return self.discount_percent > 0


class PriceSnapshot(models.Model):
    """История цен: одна строка = цена игры в конкретный момент."""
    SOURCES = [("steam", "appdetails"), ("specials", "specials"), ("seed", "демо-данные")]

    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="snapshots")
    price = models.PositiveIntegerField("Цена, центы")
    initial_price = models.PositiveIntegerField("Базовая цена", null=True, blank=True)
    discount_percent = models.PositiveSmallIntegerField("Скидка, %", default=0)
    captured_at = models.DateTimeField("Момент", default=timezone.now)
    source = models.CharField("Источник", max_length=10, choices=SOURCES, default="steam")
    is_synthetic = models.BooleanField("Демо-точка", default=False)

    class Meta:
        verbose_name = "Снапшот цены"
        verbose_name_plural = "Снапшоты цен"
        ordering = ["-captured_at"]
        indexes = [models.Index(fields=["game", "-captured_at"])]  # главный запрос графика

    def __str__(self):
        return f"{self.game.name}: {money(self.price)}"


class WatchItem(models.Model):
    """Игра в избранном у пользователя + его целевая цена."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="watch_items")
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="watch_items")
    target_price = models.PositiveIntegerField("Целевая цена, центы")
    last_notified_at = models.DateTimeField("Последнее уведомление", null=True, blank=True)
    created_at = models.DateTimeField("Добавлена", auto_now_add=True)

    class Meta:
        verbose_name = "Избранное"
        verbose_name_plural = "Избранное"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "game"], name="uniq_user_game"),
        ]  # БД сама не даст добавить дубль

    def __str__(self):
        return f"{self.user} → {self.game}"

    @property
    def target_price_display(self):
        return money(self.target_price)

    @property
    def is_target_reached(self):
        return self.game.final_price is not None and self.game.final_price <= self.target_price


class Notification(models.Model):
    """Outbox: планировщик пишет pending, бот забирает и отправляет."""
    STATUSES = [("pending", "Ожидает"), ("sent", "Отправлено"), ("failed", "Ошибка")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    # Добавляем null=True, blank=True для тестовых уведомлений
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="notifications", null=True, blank=True)
    watch_item = models.ForeignKey(WatchItem, on_delete=models.CASCADE, related_name="notifications", null=True, blank=True)
    price = models.PositiveIntegerField("Цена на момент отправки")
    target_price = models.PositiveIntegerField("Целевая цена")
    text = models.TextField("Текст сообщения")
    status = models.CharField("Статус", max_length=16, choices=STATUSES, default="pending", db_index=True)
    attempts = models.PositiveSmallIntegerField("Попыток", default=0)
    error = models.CharField("Ошибка", max_length=300, blank=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    sent_at = models.DateTimeField("Отправлено", null=True, blank=True)

    class Meta:
        verbose_name = "Уведомление"
        verbose_name_plural = "Уведомления"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["watch_item", "price"], name="uniq_watch_price"),
        ]

    # Защищаем вывод названия от ошибки, если игры нет (game is None)
    def __str__(self):
        game_name = self.game.name if self.game else "Тест"
        return f"{game_name} — {self.get_status_display()}"

class Profile(models.Model):
    """Расширение стандартного User: привязка Telegram."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    telegram_chat_id = models.BigIntegerField("Telegram chat id", null=True, blank=True, unique=True)
    telegram_username = models.CharField("Telegram username", max_length=64, blank=True)
    link_token = models.CharField("Токен привязки", max_length=32, unique=True, blank=True)
    linked_at = models.DateTimeField("Привязан", null=True, blank=True)
    avatar = models.ImageField("Аватар", upload_to="avatars/", blank=True, null=True)

    is_banned = models.BooleanField(default=False, verbose_name="Заблокирован")
    banned_reason = models.TextField(blank=True, verbose_name="Причина блокировки")
    banned_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата блокировки")

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"

    def __str__(self):
        return f"Профиль {self.user}"

    def save(self, *args, **kwargs):
        if not self.link_token:                      # токен генерируется один раз
            self.link_token = secrets.token_urlsafe(12)
        super().save(*args, **kwargs)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    """Создали пользователя — сразу создали ему профиль."""
    if created:
        Profile.objects.create(user=instance)


class Comment(models.Model):
    """Комментарий пользователя к игре."""
    game = models.ForeignKey(
        Game, on_delete=models.CASCADE, related_name="comments", verbose_name="Игра"
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="comments", verbose_name="Автор"
    )
    text = models.TextField("Текст", max_length=1000)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Изменён", null=True, blank=True)

    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} → {self.game.name}"


class CommentReport(models.Model):
    comment = models.ForeignKey('Comment', on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='filed_reports')
    reason = models.TextField(verbose_name="Причина жалобы")
    created_at = models.DateTimeField(auto_now_add=True)
    is_reviewed = models.BooleanField(default=False, verbose_name="Проверено")

    class Meta:
        verbose_name = "Жалоба"
        verbose_name_plural = "Жалобы"
        ordering = ['-created_at']

    def __str__(self):
        return f"Жалоба на комментарий #{self.comment.id} от {self.reporter.username}"