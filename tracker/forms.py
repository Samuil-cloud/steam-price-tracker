from django import forms


class CatalogFilterForm(forms.Form):
    """Фильтры каталога: поиск, жанр, только со скидкой, сортировка."""
    q = forms.CharField(
        label="Поиск",
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Поиск по названию",
        }),
    )
    genre = forms.ChoiceField(
        label="Жанр",
        required=False,
        choices=[("", "Все жанры")],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    only_discount = forms.BooleanField(
        label="Только со скидкой",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    sort = forms.ChoiceField(
        label="Сортировка",
        required=False,
        choices=[
            ("-discount_percent", "По скидке"),
            ("final_price", "Сначала дешёвые"),
            ("-final_price", "Сначала дорогие"),
            ("name", "По названию"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
        initial="-discount_percent",
    )