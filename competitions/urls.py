from django.urls import path

from competitions.views import (
    competition_detail_view,
    competition_enter_view,
    competition_list_view,
    competition_my_result_view,
    competition_register_view,
    competition_results_pdf_view,
    competition_results_view,
    competition_submit_view,
)

app_name = 'competitions'

urlpatterns = [
    path('', competition_list_view, name='list'),
    path('<int:competition_id>/', competition_detail_view, name='detail'),
    path('<int:competition_id>/register/', competition_register_view, name='register'),
    path('<int:competition_id>/enter/', competition_enter_view, name='enter'),
    path('<int:competition_id>/submit/', competition_submit_view, name='submit'),
    path('<int:competition_id>/my-result/', competition_my_result_view, name='my_result'),
    path('<int:competition_id>/results/', competition_results_view, name='results'),
    path('<int:competition_id>/results/pdf/', competition_results_pdf_view, name='results_pdf'),
]
