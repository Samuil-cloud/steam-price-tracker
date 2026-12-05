from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User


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
            ("-discount_percent", "По скидке"),
            ("final_price", "Сначала дешёвые"),
            ("-final_price", "Сначала дорогие"),
            ("name", "По названию"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
        initial="-discount_percent",
    )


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