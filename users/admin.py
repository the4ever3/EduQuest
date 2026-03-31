from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from users.models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "Profile",
            {
                'fields': (
                    'middle_name',
                    'birth_date',
                    'profile_image',
                    'avatar',
                    'created_at',
                )
            },
        ),
        (
            "Gamification",
            {
                'fields': (
                    'xp',
                    'level',
                    'token',
                    'streak',
                    'last_activity_date',
                )
            },
        ),
    )
    readonly_fields = ('created_at',)
    list_display = ('username', 'email', 'first_name', 'last_name', 'xp', 'level', 'token', 'streak', 'is_staff')
    list_filter = ('is_staff', 'is_active', 'level')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'middle_name')
