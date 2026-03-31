from django.urls import path

from adventure.views import (
    adventure_index_view,
    adventure_map_view,
    adventure_play_view,
    adventure_result_view,
    adventure_submit_view,
)

app_name = 'adventure'

urlpatterns = [
    path('', adventure_index_view, name='index'),
    path('map/', adventure_map_view, name='map'),
    path('play/<int:node_id>/', adventure_play_view, name='play'),
    path('submit/<int:node_id>/', adventure_submit_view, name='submit'),
    path('result/<int:result_id>/', adventure_result_view, name='result'),
]
