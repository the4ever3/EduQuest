from django.conf import settings
from django.db import models


class AdventureMap(models.Model):
    name = models.CharField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    total_nodes = models.PositiveIntegerField(default=6)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class AdventureNode(models.Model):
    class Topic(models.TextChoices):
        ADDITION = 'addition', 'Addition'
        SUBTRACTION = 'subtraction', 'Subtraction'
        MULTIPLICATION = 'multiplication', 'Multiplication'
        DIVISION = 'division', 'Division'
        FRACTIONS = 'fractions', 'Fractions'
        BASIC_ALGEBRA = 'basic_algebra', 'Basic Algebra'

    class Difficulty(models.TextChoices):
        EASY = 'easy', 'Easy'
        MEDIUM = 'medium', 'Medium'
        HARD = 'hard', 'Hard'

    map = models.ForeignKey(AdventureMap, on_delete=models.CASCADE, related_name='nodes')
    node_number = models.PositiveIntegerField()
    topic = models.CharField(max_length=40, choices=Topic.choices)
    is_boss = models.BooleanField(default=False)
    required_xp = models.PositiveIntegerField(default=0)
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.EASY)
    pass_score = models.PositiveIntegerField(default=80)

    class Meta:
        unique_together = ('map', 'node_number')
        ordering = ['map', 'node_number']

    def __str__(self) -> str:
        return f'{self.map.name} - Node {self.node_number}'


class MathQuestion(models.Model):
    topic = models.CharField(max_length=40, choices=AdventureNode.Topic.choices)
    question_text = models.CharField(max_length=255)
    correct_answer = models.CharField(max_length=120)
    wrong_answer1 = models.CharField(max_length=120)
    wrong_answer2 = models.CharField(max_length=120)
    difficulty = models.CharField(max_length=20, choices=AdventureNode.Difficulty.choices)
    xp_reward = models.PositiveIntegerField(default=10)
    token_reward = models.PositiveIntegerField(default=3)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['topic', 'difficulty', 'id']
        indexes = [
            models.Index(fields=['topic', 'difficulty', 'is_active']),
        ]

    def __str__(self) -> str:
        return f'{self.topic}: {self.question_text[:60]}'


class UserAdventureProgress(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='adventure_progress',
    )
    map = models.ForeignKey(
        AdventureMap,
        on_delete=models.SET_NULL,
        related_name='user_progress',
        null=True,
        blank=True,
    )
    current_node = models.ForeignKey(
        AdventureNode,
        on_delete=models.SET_NULL,
        related_name='current_users',
        null=True,
        blank=True,
    )
    completed_nodes = models.JSONField(default=list, blank=True)
    unlocked_topics = models.JSONField(default=list, blank=True)
    total_score = models.PositiveIntegerField(default=0)
    best_score = models.PositiveIntegerField(default=0)
    total_adventure_xp = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self) -> str:
        return f'Adventure progress: {self.user.username}'


class AdventureRunResult(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='adventure_results',
    )
    node = models.ForeignKey(AdventureNode, on_delete=models.CASCADE, related_name='run_results')
    score = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    xp_earned = models.PositiveIntegerField(default=0)
    token_earned = models.PositiveIntegerField(default=0)
    is_passed = models.BooleanField(default=False)
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.user.username} Node {self.node.node_number} ({self.score})'
