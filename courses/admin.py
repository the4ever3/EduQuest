from django.contrib import admin

from courses.models import Level, Subject, SubjectCertificate, UserLevelAccess


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'created_at')
    search_fields = ('name',)


@admin.register(Level)
class LevelAdmin(admin.ModelAdmin):
    list_display = ('subject', 'level_number', 'required_xp', 'token_unlock_cost', 'is_locked')
    list_filter = ('subject', 'is_locked')
    search_fields = ('subject__name',)


@admin.register(UserLevelAccess)
class UserLevelAccessAdmin(admin.ModelAdmin):
    list_display = ('user', 'level', 'unlocked_by_token', 'unlocked_at')
    list_filter = ('unlocked_by_token', 'level__subject')
    search_fields = ('user__username', 'level__subject__name')


@admin.register(SubjectCertificate)
class SubjectCertificateAdmin(admin.ModelAdmin):
    list_display = ('certificate_code', 'user', 'subject', 'full_name', 'birth_date', 'issued_at')
    list_filter = ('subject', 'issued_at')
    search_fields = ('certificate_code', 'user__username', 'full_name', 'subject__name')

# Register your models here.
