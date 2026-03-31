from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.utils import timezone
from django.utils.timesince import timesince
from django.shortcuts import render

from games.models import GameAttempt
from users.models import User


@login_required
def leaderboard_view(request):
    global_xp = User.objects.order_by('-xp', '-level', '-token')[:15]
    top_token = User.objects.order_by('-token', '-xp', '-level')[:15]

    week_start = timezone.now() - timedelta(days=7)
    weekly_xp = (
        GameAttempt.objects.filter(created_at__gte=week_start)
        .values('user__username')
        .annotate(total_weekly_xp=Sum('xp_earned'))
        .order_by('-total_weekly_xp')[:15]
    )

    return render(
        request,
        'leaderboard/leaderboard.html',
        {
            'global_xp': global_xp,
            'weekly_xp': weekly_xp,
            'top_token': top_token,
            'week_start_human': timesince(week_start),
        },
    )
