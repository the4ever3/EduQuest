from django.db.models import Count

from achievements.models import Achievement, UserAchievement
from games.models import GameAttempt, UserGameProgress
from rewards.models import RewardTransaction
from users.models import User
from users.services import grant_progress


def _metric_value(user: User, achievement: Achievement) -> int:
    if achievement.condition_key == Achievement.ConditionKey.FIRST_WIN:
        return 1 if UserGameProgress.objects.filter(user=user, completed=True).exists() else 0
    if achievement.condition_key == Achievement.ConditionKey.GAMES_PLAYED:
        return GameAttempt.objects.filter(user=user).count()
    if achievement.condition_key == Achievement.ConditionKey.SUBJECT_COMPLETIONS:
        return (
            UserGameProgress.objects.filter(user=user, completed=True)
            .values('game__subject')
            .annotate(total=Count('id'))
            .count()
        )
    if achievement.condition_key == Achievement.ConditionKey.XP_TOTAL:
        return user.xp
    return 0


def grant_eligible_achievements(user: User) -> list[Achievement]:
    unlocked = []
    existing_ids = set(UserAchievement.objects.filter(user=user).values_list('achievement_id', flat=True))
    achievements = Achievement.objects.filter(is_active=True).order_by('id')
    for achievement in achievements:
        if achievement.id in existing_ids:
            continue
        metric = _metric_value(user, achievement)
        if metric < achievement.condition_target:
            continue
        UserAchievement.objects.create(user=user, achievement=achievement)
        if achievement.xp_reward or achievement.token_reward:
            grant_progress(user, xp_gain=achievement.xp_reward, token_gain=achievement.token_reward)
            RewardTransaction.objects.create(
                user=user,
                source=f'Achievement: {achievement.name}',
                token_change=achievement.token_reward,
                xp_change=achievement.xp_reward,
            )
        unlocked.append(achievement)
    return unlocked
