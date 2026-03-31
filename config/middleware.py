from config.translations import SUPPORTED_LANGS


class PlatformLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        lang = request.GET.get('lang') or request.session.get('platform_lang') or 'uz'
        if lang not in SUPPORTED_LANGS:
            lang = 'uz'
        request.session['platform_lang'] = lang
        request.current_lang = lang
        response = self.get_response(request)
        return response
