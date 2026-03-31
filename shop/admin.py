from django.contrib import admin

from shop.models import ShopItem, ShopPurchase, UserShopInventory


@admin.register(ShopItem)
class ShopItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'item_type', 'token_cost', 'is_active')
    list_filter = ('item_type', 'is_active')
    search_fields = ('name', 'description')


@admin.register(UserShopInventory)
class UserShopInventoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'item', 'quantity')
    list_filter = ('item__item_type',)
    search_fields = ('user__username', 'item__name')


@admin.register(ShopPurchase)
class ShopPurchaseAdmin(admin.ModelAdmin):
    list_display = ('user', 'item', 'quantity', 'total_cost', 'purchased_at')
    list_filter = ('item__item_type',)
    search_fields = ('user__username', 'item__name')

# Register your models here.
