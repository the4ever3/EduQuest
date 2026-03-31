from django.shortcuts import redirect

from config.translations import SUPPORTED_LANGS


def set_language_view(request, lang: str):
    if lang in SUPPORTED_LANGS:
        request.session['platform_lang'] = lang
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or '/'
    return redirect(next_url)
