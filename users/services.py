from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from users.models import User


def grant_progress(user: User, xp_gain: int = 0, token_gain: int = 0) -> tuple[User, bool]:
    with transaction.atomic():
        locked_user = User.objects.select_for_update().get(pk=user.pk)
        today = timezone.localdate()

        if locked_user.last_activity_date != today:
            if locked_user.last_activity_date == today - timedelta(days=1):
                locked_user.streak += 1
            else:
                locked_user.streak = 1
            locked_user.last_activity_date = today

        locked_user.xp += max(0, xp_gain)
        locked_user.token += token_gain
        if locked_user.token < 0:
            locked_user.token = 0

        new_level = User.calculate_level(locked_user.xp)
        leveled_up = new_level > locked_user.level
        locked_user.level = new_level
        locked_user.save()
        return locked_user, leveled_up


def spend_tokens(user: User, cost: int) -> bool:
    if cost <= 0:
        return True
    with transaction.atomic():
        locked_user = User.objects.select_for_update().get(pk=user.pk)
        if locked_user.token < cost:
            return False
        locked_user.token -= cost
        locked_user.save(update_fields=['token'])
        return True
