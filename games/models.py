from django.conf import settings
from django.db import models

from courses.models import Level, Subject


class GameType(models.Model):
    code = models.SlugField(max_length=50, unique=True)
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField()
    min_level_required = models.PositiveIntegerField(default=1)
    default_xp_reward = models.PositiveIntegerField(default=10)
    default_token_reward = models.PositiveIntegerField(default=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['min_level_required', 'name']

    def __str__(self) -> str:
        return f'{self.name} (L{self.min_level_required}+)'


class Game(models.Model):
    class GameCode(models.TextChoices):
        QUIZ_CHALLENGE = 'quiz_challenge', 'Quiz Challenge'
        DRAG_DROP_CODE = 'drag_drop_code', 'Drag and Drop Code'
        SPEED_MATH = 'speed_math', 'Speed Math'
        WORD_BUILDER = 'word_builder', 'Word Builder'
        MEMORY_MATCH = 'memory_match', 'Memory Match'
        TRUE_FALSE = 'true_false', 'True or False'
        CODE_FIX_GAME = 'code_fix_game', 'Code Fix Game'
        ALGORITHM_ORDER = 'algorithm_order', 'Algorithm Order'
        IMAGE_GUESS = 'image_guess', 'Image Guess'
        SENTENCE_BUILDER = 'sentence_builder', 'Sentence Builder'
        PUZZLE_CHALLENGE = 'puzzle_challenge', 'Puzzle Challenge'
        BOSS_LEVEL_CHALLENGE = 'boss_level_challenge', 'Boss Level Challenge'

    game_type = models.CharField(max_length=50, choices=GameCode.choices, default=GameCode.QUIZ_CHALLENGE)
    game_type_ref = models.ForeignKey(
        GameType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='linked_games',
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='games')
    level = models.ForeignKey(Level, on_delete=models.CASCADE, related_name='games')
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    question_data = models.JSONField(default=dict)
    correct_answer = models.CharField(max_length=500, default='', blank=True)
    xp_reward = models.PositiveIntegerField(default=10)
    token_reward = models.PositiveIntegerField(default=2)
    token_unlock_cost = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['game_type', 'subject__name', 'id']
        indexes = [
            models.Index(fields=['game_type', 'subject']),
            models.Index(fields=['is_active', 'level']),
        ]

    def __str__(self) -> str:
        return f'{self.name} ({self.get_game_type_display()})'

    @property
    def min_level_required(self) -> int:
        if self.game_type_ref_id:
            return self.game_type_ref.min_level_required
        return max(1, self.level.level_number)


class GameAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='game_attempts')
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='attempts')
    submitted_answer = models.JSONField(default=dict, blank=True)
    score = models.PositiveIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)
    token_earned = models.PositiveIntegerField(default=0)
    is_success = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['created_at', 'user'])]

    def __str__(self) -> str:
        return f'{self.user.username} - {self.game.name} ({self.score})'


class UserGameAccess(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='unlocked_games',
    )
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='user_accesses')
    unlocked_by_token = models.BooleanField(default=True)
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'game')
        ordering = ['-unlocked_at']

    def __str__(self) -> str:
        return f'{self.user.username} unlocked {self.game.name}'


class UserGameProgress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='game_progress',
    )
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='progress_records')
    score = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)
    attempts = models.PositiveIntegerField(default=0)
    best_score = models.PositiveIntegerField(default=0)
    last_played_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'game')
        ordering = ['-last_played_at']

    def __str__(self) -> str:
        return f'{self.user.username} progress on {self.game.id}'


class DailyChallenge(models.Model):
    challenge_date = models.DateField(unique=True)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='daily_assignments')
    bonus_xp = models.PositiveIntegerField(default=30)
    bonus_token = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-challenge_date']

    def __str__(self) -> str:
        return f'Daily {self.challenge_date}: {self.game.name}'


class UserDailyChallenge(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='daily_challenge_records',
    )
    daily_challenge = models.ForeignKey(
        DailyChallenge,
        on_delete=models.CASCADE,
        related_name='user_records',
    )
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    bonus_awarded = models.BooleanField(default=False)

    class Meta:
        unique_together = ('user', 'daily_challenge')
        ordering = ['-daily_challenge__challenge_date']

    def __str__(self) -> str:
        return f'{self.user.username} daily {self.daily_challenge.challenge_date}'
