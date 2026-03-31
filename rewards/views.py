from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from rewards.models import RewardTransaction


@login_required
def transaction_history_view(request):
    transactions = RewardTransaction.objects.filter(user=request.user)[:50]
    return render(
        request,
        'rewards/transactions.html',
        {
            'transactions': transactions,
        },
    )
