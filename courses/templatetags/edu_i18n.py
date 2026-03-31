from django import template

from config.translations import translate_text

register = template.Library()


@register.simple_tag(takes_context=True)
def tr(context, key: str, **kwargs):
    request = context.get('request')
    lang = getattr(request, 'current_lang', 'uz')
    return translate_text(key, lang, **kwargs)
