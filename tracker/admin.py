from django.contrib import admin

from .models import Comment,Game, Notification, PriceSnapshot, Profile, WatchItem
from .models import CommentReport
from django.utils import timezone



@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ("appid", "name", "final_price_display", "discount_percent",
                    "is_active", "is_available", "price_updated_at")
    list_filter = ("is_active", "is_available")
    search_fields = ("name", "appid")


@admin.register(PriceSnapshot)
class PriceSnapshotAdmin(admin.ModelAdmin):
    list_display = ("game", "price", "discount_percent", "captured_at", "source", "is_synthetic")
    list_filter = ("source", "is_synthetic")
    search_fields = ("game__name",)
    date_hierarchy = "captured_at"


@admin.register(WatchItem)
class WatchItemAdmin(admin.ModelAdmin):
    list_display = ("user", "game", "target_price_display", "last_notified_at", "created_at")
    search_fields = ("user__username", "game__name")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "game", "price", "status", "sent_at")
    list_filter = ("status",)
    search_fields = ("user__username", "game__name")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "telegram_username", "telegram_chat_id", "link_token", "linked_at")
    search_fields = ("user__username", "telegram_username")

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("game", "user", "created_at")
    list_filter = ("game",)
    search_fields = ("text", "user__username")


@admin.register(CommentReport)
class CommentReportAdmin(admin.ModelAdmin):
    list_display = ['comment', 'reporter', 'reason', 'created_at', 'is_reviewed']
    list_filter = ['is_reviewed', 'created_at']
    actions = ['mark_reviewed', 'ban_author']

    def save_model(self, request, obj, form, change):
        """При установке галочки 'Проверено' — автоматически банить автора и удалять комментарий."""
        super().save_model(request, obj, form, change)
        if obj.is_reviewed and obj.comment:
            from .models import Profile
            author = obj.comment.user
            profile, created = Profile.objects.get_or_create(user=author)
            if not profile.is_banned:
                profile.is_banned = True
                profile.banned_reason = f"Жалоба: {obj.reason}"
                profile.banned_at = timezone.now()
                profile.save()
                obj.comment.delete()
                self.message_user(request, f"Автор '{author.username}' забанен, комментарий удалён.")

    def mark_reviewed(self, request, queryset):
        queryset.update(is_reviewed=True)

    mark_reviewed.short_description = "Отметить как проверенные"

    def ban_author(self, request, queryset):
        from .models import Profile
        banned = 0
        deleted = 0
        for report in queryset:
            author = report.comment.user
            profile, created = Profile.objects.get_or_create(user=author)
            profile.is_banned = True
            profile.banned_reason = f"Жалоба: {report.reason}"
            profile.banned_at = timezone.now()
            profile.save()
            report.comment.delete()
            report.is_reviewed = True
            report.save()
            banned += 1
            deleted += 1
        self.message_user(request, f"Забанено авторов: {banned}. Удалено комментариев: {deleted}.")

    ban_author.short_description = "Забанить автора и удалить этот комментарий"