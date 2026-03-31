from django.db import models
from django.conf import settings


class ShopItem(models.Model):
    class ItemType(models.TextChoices):
        HINT = 'hint', 'Hint'
        EXTRA_LIFE = 'extra_life', 'Extra Life'
        AVATAR = 'avatar', 'Avatar'
        THEME = 'theme', 'Theme'
        EXTRA_TIME = 'extra_time', 'Extra Time'

    name = models.CharField(max_length=120)
    item_type = models.CharField(max_length=30, choices=ItemType.choices)
    description = models.TextField()
    token_cost = models.PositiveIntegerField()
    value = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['token_cost', 'name']

    def __str__(self) -> str:
        return f'{self.name} ({self.token_cost} token)'


class UserShopInventory(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='shop_inventory',
    )
    item = models.ForeignKey(ShopItem, on_delete=models.CASCADE, related_name='inventory_entries')
    quantity = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('user', 'item')

    def __str__(self) -> str:
        return f'{self.user.username} {self.item.name} x{self.quantity}'


class ShopPurchase(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='shop_purchases',
    )
    item = models.ForeignKey(ShopItem, on_delete=models.CASCADE, related_name='purchases')
    quantity = models.PositiveIntegerField(default=1)
    total_cost = models.PositiveIntegerField(default=0)
    purchased_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-purchased_at']

    def __str__(self) -> str:
        return f'{self.user.username} bought {self.item.name}'

# Create your models here.
