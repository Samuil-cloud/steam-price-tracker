from django.urls import path

from . import views

urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("game/<int:appid>/", views.game_detail, name="game_detail"),
]