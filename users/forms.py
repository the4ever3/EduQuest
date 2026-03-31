from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from config.translations import translate_text
from users.models import User


class StyledFormMixin:
    def _apply_bootstrap(self):
        for name, field in self.fields.items():
            css = 'form-control'
            if isinstance(field.widget, forms.CheckboxInput):
                css = 'form-check-input'
            field.widget.attrs['class'] = f"{field.widget.attrs.get('class', '')} {css}".strip()
            if not field.widget.attrs.get('placeholder') and field.label:
                field.widget.attrs['placeholder'] = field.label
            if name == 'birth_date':
                field.widget.attrs['type'] = 'date'

    def _translate_labels(self, lang: str, mapping: dict):
        for field_name, key in mapping.items():
            if field_name in self.fields:
                self.fields[field_name].label = translate_text(key, lang)


class RegisterForm(StyledFormMixin, UserCreationForm):
    email = forms.EmailField(required=True, label='Email')

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        self.lang = kwargs.pop('lang', 'uz')
        super().__init__(*args, **kwargs)
        self._translate_labels(
            self.lang,
            {
                'username': 'username',
                'email': 'email',
            },
        )
        self._apply_bootstrap()

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError(translate_text('msg_email_exists', self.lang))
        return email


class LoginForm(StyledFormMixin, AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'autofocus': True}), label='Username')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        lang = getattr(self.request, 'current_lang', 'uz') if getattr(self, 'request', None) else 'uz'
        self._translate_labels(
            lang,
            {
                'username': 'username',
            },
        )
        self._apply_bootstrap()


class ProfileUpdateForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = (
            'first_name',
            'last_name',
            'middle_name',
            'birth_date',
            'profile_image',
        )

    def __init__(self, *args, **kwargs):
        lang = kwargs.pop('lang', 'uz')
        super().__init__(*args, **kwargs)
        self._translate_labels(
            lang,
            {
                'first_name': 'first_name',
                'last_name': 'last_name',
                'middle_name': 'middle_name',
                'birth_date': 'birth_date',
                'profile_image': 'profile_image',
            },
        )
        self._apply_bootstrap()
