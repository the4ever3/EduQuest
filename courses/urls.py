from django.urls import path

from courses.views import (
    certificate_detail_view,
    certificate_download_view,
    certificate_list_view,
    home_view,
    subject_detail_view,
    subjects_view,
    unlock_level_view,
)

app_name = 'courses'

urlpatterns = [
    path('', home_view, name='home'),
    path('subjects/', subjects_view, name='subject_list'),
    path('subjects/<int:subject_id>/', subject_detail_view, name='subject_detail'),
    path('levels/<int:level_id>/unlock/', unlock_level_view, name='unlock_level'),
    path('certificates/', certificate_list_view, name='certificate_list'),
    path('certificates/<int:certificate_id>/', certificate_detail_view, name='certificate_detail'),
    path('certificates/<int:certificate_id>/download/', certificate_download_view, name='certificate_download'),
]
