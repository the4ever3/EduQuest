from django.urls import path

from games.views import daily_challenge_view, game_list_view, game_result_view, game_type_view, play_game_view, unlock_game_view

app_name = 'games'

urlpatterns = [
    path('', game_list_view, name='game_list'),
    path('type/<slug:game_type_code>/', game_type_view, name='type_play'),
    path('play/<int:game_id>/', play_game_view, name='play_game'),
    path('unlock/<int:game_id>/', unlock_game_view, name='unlock'),
    path('daily/', daily_challenge_view, name='daily'),
    path('result/<int:attempt_id>/', game_result_view, name='result'),
]
