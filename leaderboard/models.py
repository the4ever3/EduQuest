from django.conf import settings
from django.db import models


class LeaderboardSnapshot(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='leaderboard_snapshots',
    )
    xp_rank = models.PositiveIntegerField()
    token_rank = models.PositiveIntegerField()
    level_rank = models.PositiveIntegerField()
    captured_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-captured_at', 'xp_rank']

    def __str__(self) -> str:
        return f'{self.user.username} snapshot @ {self.captured_at:%Y-%m-%d %H:%M}'

# Create your models here.
