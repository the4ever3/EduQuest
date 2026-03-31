from django.contrib import admin

from adventure.models import (
    AdventureMap,
    AdventureNode,
    AdventureRunResult,
    MathQuestion,
    UserAdventureProgress,
)


class AdventureNodeInline(admin.TabularInline):
    model = AdventureNode
    extra = 0


@admin.register(AdventureMap)
class AdventureMapAdmin(admin.ModelAdmin):
    list_display = ('name', 'total_nodes', 'created_at')
    search_fields = ('name', 'description')
    inlines = [AdventureNodeInline]


@admin.register(AdventureNode)
class AdventureNodeAdmin(admin.ModelAdmin):
    list_display = ('map', 'node_number', 'topic', 'difficulty', 'is_boss', 'required_xp', 'pass_score')
    list_filter = ('map', 'topic', 'difficulty', 'is_boss')
    search_fields = ('map__name', 'topic')


@admin.register(MathQuestion)
class MathQuestionAdmin(admin.ModelAdmin):
    list_display = ('topic', 'difficulty', 'question_text', 'correct_answer', 'xp_reward', 'token_reward', 'is_active')
    list_filter = ('topic', 'difficulty', 'is_active')
    search_fields = ('question_text', 'correct_answer')
    list_editable = ('is_active',)


@admin.register(UserAdventureProgress)
class UserAdventureProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'map', 'current_node', 'total_score', 'best_score', 'total_adventure_xp', 'updated_at')
    list_filter = ('map',)
    search_fields = ('user__username', 'user__email')


@admin.register(AdventureRunResult)
class AdventureRunResultAdmin(admin.ModelAdmin):
    list_display = ('user', 'node', 'score', 'correct_answers', 'total_questions', 'xp_earned', 'token_earned', 'is_passed', 'created_at')
    list_filter = ('node__map', 'node__topic', 'node__difficulty', 'is_passed')
    search_fields = ('user__username', 'node__map__name')
    readonly_fields = ('payload', 'created_at')
