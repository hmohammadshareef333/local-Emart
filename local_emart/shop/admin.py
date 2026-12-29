from django.contrib import admin
from .models import Category, Order, OrderItem, Product

admin.site.register(Category)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "active")
    list_editable = ("price", "stock", "active")
    search_fields = ("name",)

class ItemInline(admin.TabularInline):
    model, extra, can_delete = OrderItem, 0, False
    readonly_fields = ("product", "price", "quantity")
    def has_add_permission(self, *args):
        return False

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "total", "status", "created")
    list_filter = ("status",)
    inlines = [ItemInline]
    readonly_fields = ("user", "total", "razorpay_order_id", "payment_id")
