from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse

from achievements.models import UserAchievement
from config.translations import translate_request
from courses.services import issue_all_eligible_certificates
from shop.models import ShopPurchase, UserShopInventory
from users.forms import LoginForm, ProfileUpdateForm, RegisterForm


class EduQuestLoginView(LoginView):
    template_name = 'users/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.is_staff:
            return reverse('competition_admin_dashboard')
        return super().get_success_url()


def register_view(request):
    if request.user.is_authenticated:
        return redirect('courses:home')
    current_lang = getattr(request, 'current_lang', 'uz')
    form = RegisterForm(request.POST or None, lang=current_lang)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, translate_request(request, 'msg_register_welcome'))
        return redirect('users:profile_edit')
    return render(request, 'users/register.html', {'form': form})


@login_required
def profile_view(request):
    inventory = UserShopInventory.objects.filter(user=request.user).select_related('item')
    purchases = ShopPurchase.objects.filter(user=request.user).select_related('item')[:12]
    achievement_count = UserAchievement.objects.filter(user=request.user).count()
    certificates = request.user.subject_certificates.select_related('subject')[:10]
    return render(
        request,
        'users/profile.html',
        {
            'inventory': inventory,
            'purchases': purchases,
            'achievement_count': achievement_count,
            'certificates': certificates,
            'profile_complete': request.user.is_certificate_profile_complete(),
        },
    )


@login_required
def profile_edit_view(request):
    form = ProfileUpdateForm(
        request.POST or None,
        request.FILES or None,
        instance=request.user,
        lang=getattr(request, 'current_lang', 'uz'),
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        new_certificates = issue_all_eligible_certificates(request.user)
        if new_certificates:
            names = ', '.join(item.subject.name for item in new_certificates)
            messages.success(request, translate_request(request, 'msg_new_certificates_awarded', names=names))
        else:
            messages.success(request, translate_request(request, 'msg_profile_updated'))
        return redirect('users:profile')
    return render(request, 'users/profile_edit.html', {'form': form})
