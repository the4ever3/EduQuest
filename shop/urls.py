from django.urls import path

from shop.views import buy_item_view, shop_view

app_name = 'shop'

urlpatterns = [
    path('', shop_view, name='index'),
    path('buy/<int:item_id>/', buy_item_view, name='buy'),
]
