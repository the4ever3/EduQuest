from django.contrib import admin

from rewards.models import RewardTransaction


@admin.register(RewardTransaction)
class RewardTransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'source', 'token_change', 'xp_change', 'created_at')
    search_fields = ('user__username', 'source')
