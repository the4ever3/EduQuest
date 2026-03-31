from django.contrib import admin

from games.models import (
    DailyChallenge,
    Game,
    GameAttempt,
    GameType,
    UserDailyChallenge,
    UserGameAccess,
    UserGameProgress,
)


@admin.register(GameType)
class GameTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'min_level_required', 'default_xp_reward', 'default_token_reward', 'is_active')
    list_filter = ('is_active', 'min_level_required')
    search_fields = ('name', 'code', 'description')


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'game_type', 'subject', 'level', 'xp_reward', 'token_reward', 'is_active')
    list_filter = ('game_type', 'subject', 'is_active')
    search_fields = ('name', 'description', 'correct_answer')


@admin.register(GameAttempt)
class GameAttemptAdmin(admin.ModelAdmin):
    list_display = ('user', 'game', 'score', 'xp_earned', 'token_earned', 'is_success', 'created_at')
    list_filter = ('is_success', 'game__game_type', 'game__subject')
    search_fields = ('user__username', 'game__name')


@admin.register(UserGameProgress)
class UserGameProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'game', 'score', 'completed', 'attempts', 'best_score', 'last_played_at')
    list_filter = ('completed', 'game__game_type', 'game__subject')
    search_fields = ('user__username', 'game__name')


@admin.register(UserGameAccess)
class UserGameAccessAdmin(admin.ModelAdmin):
    list_display = ('user', 'game', 'unlocked_by_token', 'unlocked_at')
    list_filter = ('unlocked_by_token', 'game__subject')
    search_fields = ('user__username', 'game__name')


@admin.register(DailyChallenge)
class DailyChallengeAdmin(admin.ModelAdmin):
    list_display = ('challenge_date', 'game', 'bonus_xp', 'bonus_token', 'created_at')
    list_filter = ('challenge_date',)
    search_fields = ('game__name',)


@admin.register(UserDailyChallenge)
class UserDailyChallengeAdmin(admin.ModelAdmin):
    list_display = ('user', 'daily_challenge', 'completed', 'bonus_awarded', 'completed_at')
    list_filter = ('completed', 'bonus_awarded')
    search_fields = ('user__username', 'daily_challenge__game__name')
