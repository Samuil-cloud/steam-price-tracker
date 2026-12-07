from django.urls import path

from . import views

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("game/<int:appid>/", views.game_detail, name="game_detail"),
    path("game/<int:appid>/remove/", views.remove_from_watchlist, name="remove_from_watchlist"),
    path("watchlist/", views.my_watchlist, name="my_watchlist"),
    path("notifications/", views.my_notifications, name="my_notifications"),
    path("profile/", views.profile, name="profile"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/login/", views.login_view, name="login"),
    path("accounts/logout/", views.logout_view, name="logout"),
    path("game/<int:appid>/comment/", views.add_comment, name="add_comment"),
    path("profile/unlink/", views.unlink_telegram, name="unlink_telegram"),
    path("profile/test-notification/", views.test_notification, name="test_notification"),
    path("comment/<int:pk>/edit/", views.edit_comment, name="edit_comment"),
    path("comment/<int:pk>/delete/", views.delete_comment, name="delete_comment"),
    path("comment/<int:pk>/report/", views.report_comment, name="report_comment"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)