from django.contrib import admin

from .models import Comment,Game, Notification, PriceSnapshot, Profile, WatchItem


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