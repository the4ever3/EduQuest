from django.urls import path

from rewards.views import transaction_history_view

app_name = 'rewards'

urlpatterns = [
    path('transactions/', transaction_history_view, name='transactions'),
]
