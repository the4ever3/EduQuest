from django.db import models
from django.conf import settings


class Achievement(models.Model):
    class ConditionKey(models.TextChoices):
        FIRST_WIN = 'first_win', 'First Win'
        GAMES_PLAYED = 'games_played', 'Games Played'
        SUBJECT_COMPLETIONS = 'subject_completions', 'Subject Completions'
        XP_TOTAL = 'xp_total', 'XP Total'

    name = models.CharField(max_length=120, unique=True)
    description = models.TextField()
    condition_key = models.CharField(max_length=40, choices=ConditionKey.choices)
    condition_target = models.PositiveIntegerField(default=1)
    xp_reward = models.PositiveIntegerField(default=0)
    token_reward = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class UserAchievement(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='user_achievements',
    )
    achievement = models.ForeignKey(
        Achievement,
        on_delete=models.CASCADE,
        related_name='user_awards',
    )
    awarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'achievement')
        ordering = ['-awarded_at']

    def __str__(self) -> str:
        return f'{self.user.username} -> {self.achievement.name}'

# Create your models here.
