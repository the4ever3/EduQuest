from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from courses.models import Subject


class Competition(models.Model):
    WINDOW_HOURS = 3
    DEFAULT_ATTEMPT_DURATION_MINUTES = 60

    title = models.CharField(max_length=180)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='competitions')
    description = models.TextField(blank=True)
    registration_token_cost = models.PositiveIntegerField(default=20)
    prize_token_pool = models.PositiveIntegerField(default=300)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField(blank=True, null=True)
    duration_minutes = models.PositiveIntegerField(default=60)
    is_active = models.BooleanField(default=True)
    results_published = models.BooleanField(default=False)
    prizes_distributed = models.BooleanField(default=False)
    results_published_at = models.DateTimeField(blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_competitions',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_at']

    def __str__(self) -> str:
        return f'{self.subject.name}: {self.title}'

    def clean(self):
        if self.start_at:
            self.end_at = self.start_at + timedelta(hours=self.WINDOW_HOURS)
        if self.end_at and self.end_at <= self.start_at:
            raise ValidationError('Competition end time must be greater than start time.')

    def save(self, *args, **kwargs):
        if self.start_at:
            # Competition always runs in a shared 3-hour window.
            self.end_at = self.start_at + timedelta(hours=self.WINDOW_HOURS)
        if not self.duration_minutes:
            self.duration_minutes = self.DEFAULT_ATTEMPT_DURATION_MINUTES
        super().save(*args, **kwargs)

    def is_registration_open(self, now=None) -> bool:
        now = now or timezone.now()
        return self.is_active and now < self.start_at

    def is_live(self, now=None) -> bool:
        now = now or timezone.now()
        return self.is_active and self.start_at <= now < self.end_at

    def has_ended(self, now=None) -> bool:
        now = now or timezone.now()
        return now >= self.end_at

    def can_publish_results(self, now=None) -> bool:
        now = now or timezone.now()
        return self.has_ended(now=now) and timezone.localdate(now) > timezone.localdate(self.end_at)

    def attempt_deadline(self, attempt_started_at):
        personal_deadline = attempt_started_at + timedelta(minutes=self.duration_minutes)
        return min(personal_deadline, self.end_at)


class CompetitionQuestion(models.Model):
    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name='questions')
    order = models.PositiveIntegerField(default=1)
    question = models.TextField()
    option1 = models.CharField(max_length=255)
    option2 = models.CharField(max_length=255)
    option3 = models.CharField(max_length=255)
    option4 = models.CharField(max_length=255)
    correct_answer = models.PositiveSmallIntegerField(choices=[(1, 'Option 1'), (2, 'Option 2'), (3, 'Option 3'), (4, 'Option 4')])
    points = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['competition', 'order', 'id']

    def __str__(self) -> str:
        return f'{self.competition.title} Q{self.order}'


class CompetitionRegistration(models.Model):
    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='competition_registrations')
    token_paid = models.PositiveIntegerField(default=0)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('competition', 'user')
        ordering = ['-registered_at']

    def __str__(self) -> str:
        return f'{self.user.username} registered {self.competition.title}'


class CompetitionAttempt(models.Model):
    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name='attempts')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='competition_attempts')
    started_at = models.DateTimeField(default=timezone.now)
    submitted_at = models.DateTimeField(blank=True, null=True)
    answers = models.JSONField(default=dict, blank=True)
    score = models.PositiveIntegerField(default=0)
    correct_count = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    is_submitted = models.BooleanField(default=False)

    class Meta:
        unique_together = ('competition', 'user')
        ordering = ['-started_at']

    def __str__(self) -> str:
        return f'{self.user.username} attempt {self.competition.title}'

    def get_deadline(self):
        return self.competition.attempt_deadline(self.started_at)


class CompetitionResult(models.Model):
    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name='results')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='competition_results')
    position = models.PositiveIntegerField()
    score = models.PositiveIntegerField(default=0)
    correct_count = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    token_reward = models.PositiveIntegerField(default=0)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('competition', 'user')
        ordering = ['competition', 'position']

    def __str__(self) -> str:
        return f'{self.competition.title} #{self.position} {self.user.username}'
