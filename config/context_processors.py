from config.translations import SUPPORTED_LANGS


def language_context(request):
    current_lang = getattr(request, 'current_lang', request.session.get('platform_lang', 'uz'))
    return {
        'current_lang': current_lang,
        'supported_langs': sorted(SUPPORTED_LANGS),
    }
