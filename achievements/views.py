from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from achievements.models import Achievement, UserAchievement


@login_required
def achievement_list_view(request):
    achievements = Achievement.objects.filter(is_active=True)
    unlocked_ids = set(
        UserAchievement.objects.filter(user=request.user).values_list('achievement_id', flat=True)
    )
    unlocked = UserAchievement.objects.filter(user=request.user).select_related('achievement')[:30]
    return render(
        request,
        'achievements/list.html',
        {
            'achievements': achievements,
            'unlocked_ids': unlocked_ids,
            'unlocked': unlocked,
        },
    )

# Create your views here.
