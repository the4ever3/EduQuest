from django.urls import path

from leaderboard.views import leaderboard_view

app_name = 'leaderboard'

urlpatterns = [
    path('', leaderboard_view, name='index'),
]
