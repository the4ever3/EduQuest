from django.conf import settings
from django.db import models


class RewardTransaction(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reward_transactions',
    )
    source = models.CharField(max_length=120)
    token_change = models.IntegerField(default=0)
    xp_change = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.user.username} | {self.source} | token:{self.token_change} xp:{self.xp_change}'
