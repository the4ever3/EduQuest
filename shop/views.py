from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from config.translations import translate_request
from rewards.models import RewardTransaction
from shop.models import ShopItem, ShopPurchase, UserShopInventory
from users.services import spend_tokens


@login_required
def shop_view(request):
    items = ShopItem.objects.filter(is_active=True)
    inventory_map = {
        entry.item_id: entry.quantity
        for entry in UserShopInventory.objects.filter(user=request.user).select_related('item')
    }
    purchases = ShopPurchase.objects.filter(user=request.user).select_related('item')[:12]
    return render(
        request,
        'shop/shop.html',
        {
            'items': items,
            'inventory_map': inventory_map,
            'purchases': purchases,
        },
    )


@login_required
@require_POST
def buy_item_view(request, item_id: int):
    item = get_object_or_404(ShopItem, pk=item_id, is_active=True)
    if not spend_tokens(request.user, item.token_cost):
        messages.error(request, translate_request(request, 'msg_not_enough_tokens'))
        return redirect('shop:index')

    purchase = ShopPurchase.objects.create(
        user=request.user,
        item=item,
        quantity=1,
        total_cost=item.token_cost,
    )
    inventory, _ = UserShopInventory.objects.get_or_create(
        user=request.user,
        item=item,
        defaults={'quantity': 0},
    )
    inventory.quantity += 1
    inventory.save(update_fields=['quantity'])

    if item.item_type == ShopItem.ItemType.AVATAR:
        request.user.avatar = item.value or item.name
        request.user.save(update_fields=['avatar'])

    RewardTransaction.objects.create(
        user=request.user,
        source=f'Shop purchase: {purchase.item.name}',
        token_change=-purchase.total_cost,
        xp_change=0,
    )
    messages.success(request, translate_request(request, 'msg_item_purchased', item=item.name))
    return redirect('shop:index')

# Create your views here.
