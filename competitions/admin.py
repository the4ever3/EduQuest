from django.contrib import admin

from competitions.models import (
    Competition,
    CompetitionAttempt,
    CompetitionQuestion,
    CompetitionRegistration,
    CompetitionResult,
)


class CompetitionQuestionInline(admin.TabularInline):
    model = CompetitionQuestion
    extra = 1


@admin.register(Competition)
class CompetitionAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'subject',
        'start_at',
        'end_at',
        'registration_token_cost',
        'prize_token_pool',
        'is_active',
        'results_published',
    )
    list_filter = ('subject', 'is_active', 'results_published')
    search_fields = ('title', 'subject__name', 'description')
    inlines = [CompetitionQuestionInline]

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(CompetitionQuestion)
class CompetitionQuestionAdmin(admin.ModelAdmin):
    list_display = ('competition', 'order', 'question', 'correct_answer', 'points')
    list_filter = ('competition__subject', 'competition')
    search_fields = ('question', 'competition__title')


@admin.register(CompetitionRegistration)
class CompetitionRegistrationAdmin(admin.ModelAdmin):
    list_display = ('competition', 'user', 'token_paid', 'registered_at')
    list_filter = ('competition__subject', 'competition')
    search_fields = ('user__username', 'competition__title')


@admin.register(CompetitionAttempt)
class CompetitionAttemptAdmin(admin.ModelAdmin):
    list_display = ('competition', 'user', 'score', 'correct_count', 'total_questions', 'started_at', 'submitted_at', 'is_submitted')
    list_filter = ('competition__subject', 'competition', 'is_submitted')
    search_fields = ('user__username', 'competition__title')


@admin.register(CompetitionResult)
class CompetitionResultAdmin(admin.ModelAdmin):
    list_display = ('competition', 'position', 'user', 'score', 'correct_count', 'token_reward', 'generated_at')
    list_filter = ('competition__subject', 'competition')
    search_fields = ('user__username', 'competition__title')
