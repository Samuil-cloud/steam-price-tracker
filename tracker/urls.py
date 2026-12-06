from django.urls import path

from . import views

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
]