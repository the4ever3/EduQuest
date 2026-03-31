from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    email = models.EmailField(unique=True)
    middle_name = models.CharField(max_length=150, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    profile_image = models.ImageField(upload_to='profiles/', null=True, blank=True)
    xp = models.PositiveIntegerField(default=0)
    level = models.PositiveIntegerField(default=1)
    token = models.PositiveIntegerField(default=0)
    streak = models.PositiveIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)
    avatar = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    REQUIRED_FIELDS = ['email']

    class Meta:
        ordering = ['-xp', '-token', '-level']

    def __str__(self) -> str:
        return self.username

    @property
    def full_name_for_certificate(self) -> str:
        parts = [self.first_name, self.middle_name, self.last_name]
        clean = [item.strip() for item in parts if item and item.strip()]
        return ' '.join(clean) if clean else self.username

    def is_certificate_profile_complete(self) -> bool:
        return bool(self.first_name and self.last_name and self.middle_name and self.birth_date and self.profile_image)

    @staticmethod
    def calculate_level(xp: int) -> int:
        # Har 100 XP yangi level beradi.
        return max(1, xp // 100 + 1)

    def touch_streak(self) -> None:
        today = timezone.localdate()
        if self.last_activity_date == today:
            return
        if self.last_activity_date == today - timedelta(days=1):
            self.streak += 1
        else:
            self.streak = 1
        self.last_activity_date = today

# Create your models here.
