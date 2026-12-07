from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

def check_banned(view_func):
    """Проверяет, не заблокирован ли пользователь."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            profile = getattr(request.user, 'profile', None)
            if profile and profile.is_banned:
                messages.error(request, f"Ваш аккаунт заблокирован. Причина: {profile.banned_reason}")
                return redirect('profile')
        return view_func(request, *args, **kwargs)
    return wrapper