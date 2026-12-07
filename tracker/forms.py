from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import Comment, Game, Profile, WatchItem


class CatalogFilterForm(forms.Form):
    """F1: фильтры каталога (GET-форма, не связана с моделью)."""
    q = forms.CharField(
        label="Поиск", required=False, max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Поиск по названию"}),
    )
    genre = forms.ChoiceField(
        label="Жанр", required=False, choices=[("", "Все жанры")],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    only_discount = forms.BooleanField(
        label="Только со скидкой", required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    sort = forms.ChoiceField(
        label="Сортировка", required=False,
        choices=[
            ("-discount_percent", "По скидке "),
            ("final_price", "Сначала дешёвые"),
            ("-final_price", "Сначала дорогие"),
            ("name", "По названию"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
        initial="-discount_percent",
    )
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["genre"].choices = [("", "Все жанры")] + [
            (g, g) for g in collect_genres()
        ]


class RegisterForm(UserCreationForm):
    """F2: ModelForm через наследование. Поля: username + password1 + password2.

    Валидация паролей (длина, похожесть на логин, частые пароли) уже встроена
    в UserCreationForm и говорит по-русски благодаря LANGUAGE_CODE='ru-ru'.
    """
    class Meta:
        model = User
        fields = ("username",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Bootstrap-классы навешиваем здесь, а не в шаблоне — единое место стиля.
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class LoginForm(AuthenticationForm):
    """F3: готовая форма Django. Сама проверяет логин/пароль и блокировку аккаунта."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"



class WatchItemForm(forms.ModelForm):
    """F4: добавить игру в избранное с целевой ценой."""

    class Meta:
        model = WatchItem
        fields = ("target_price",)  # user и game подставим во вью

    def __init__(self, *args, **kwargs):
        self.game = kwargs.pop("game", None)  # передаём игру из вью
        super().__init__(*args, **kwargs)
        self.fields["target_price"].widget.attrs.update({
            "class": "form-control",
            "placeholder": "Целевая цена в центах (например, 2999)",
        })
        # Подсказка: показываем текущую цену игры.
        if self.game and self.game.final_price is not None:
            self.fields["target_price"].help_text = (
                f"Текущая цена: {self.game.final_price_display}. "
                f"Уведомление придёт, когда цена упадёт до указанной."
            )

    def clean_target_price(self):
        price = self.cleaned_data.get("target_price")
        if price is not None and price <= 0:
            raise ValidationError("Целевая цена должна быть больше нуля.")
        return price


def collect_genres():
    """Собирает уникальные жанры: поле genres хранит строку 'Action, Adventure'."""
    genres = set()
    values = (
        Game.objects.filter(is_active=True)
        .exclude(genres="")
        .values_list("genres", flat=True)
    )
    for value in values:
        for part in value.split(","):
            part = part.strip()
            if part:
                genres.add(part)
    return sorted(genres)

class AvatarForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["avatar"]
        widgets = {
            "avatar": forms.FileInput(attrs={
                "class": "form-control",
                "accept": "image/*",
            }),
        }

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        widgets = {
            "text": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Поделись мнением об игре…",
            })
        }

    def clean_text(self):
        text = self.cleaned_data["text"].strip()
        if len(text) < 3:
            raise ValidationError("Комментарий слишком короткий.")
        return text