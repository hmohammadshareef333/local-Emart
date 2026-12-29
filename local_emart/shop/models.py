from django.conf import settings
from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    class Meta:
        verbose_name_plural = "categories"
    def __str__(self):
        return self.name

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/", blank=True)
    active = models.BooleanField(default=True)
    def __str__(self):
        return self.name

class Order(models.Model):
    STATUS = [(s, s.replace("_", " ").title()) for s in ("pending", "paid", "shipped", "delivered", "needs_refund")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    city = models.CharField(max_length=60)
    pincode = models.CharField(max_length=6)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    razorpay_order_id = models.CharField(max_length=60, blank=True, db_index=True)
    payment_id = models.CharField(max_length=60, blank=True)
    created = models.DateTimeField(auto_now_add=True)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
