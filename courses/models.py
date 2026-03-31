from django.db import models
from django.conf import settings


class Subject(models.Model):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField()
    icon = models.CharField(max_length=100, blank=True, help_text='Bootstrap icon class yoki emoji')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class Level(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='levels')
    level_number = models.PositiveIntegerField()
    required_xp = models.PositiveIntegerField(default=0)
    token_unlock_cost = models.PositiveIntegerField(default=20)
    is_locked = models.BooleanField(default=True)

    class Meta:
        unique_together = ('subject', 'level_number')
        ordering = ['subject', 'level_number']

    def __str__(self) -> str:
        return f'{self.subject.name} - Level {self.level_number}'


class UserLevelAccess(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='unlocked_levels',
    )
    level = models.ForeignKey(Level, on_delete=models.CASCADE, related_name='user_accesses')
    unlocked_by_token = models.BooleanField(default=True)
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'level')
        ordering = ['-unlocked_at']

    def __str__(self) -> str:
        return f'{self.user.username} unlocked {self.level}'


class SubjectCertificate(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subject_certificates',
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='certificates',
    )
    certificate_code = models.CharField(max_length=32, unique=True)
    full_name = models.CharField(max_length=255)
    birth_date = models.DateField()
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'subject')
        ordering = ['-issued_at']

    def __str__(self) -> str:
        return f'Certificate {self.certificate_code} - {self.user.username} - {self.subject.name}'

# Create your models here.
