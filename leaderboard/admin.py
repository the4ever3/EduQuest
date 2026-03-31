from django.contrib import admin

from leaderboard.models import LeaderboardSnapshot


@admin.register(LeaderboardSnapshot)
class LeaderboardSnapshotAdmin(admin.ModelAdmin):
    list_display = ('user', 'xp_rank', 'token_rank', 'level_rank', 'captured_at')
    search_fields = ('user__username',)

# Register your models here.
