from django.db import models
from django.core.exceptions import ValidationError

class Product(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Order(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='orders')
    quantity = models.PositiveIntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk is None:  # Only reduce stock on new orders
            if self.quantity > self.product.stock:
                raise ValidationError("Not enough stock available.")

            self.total_price = self.product.price * self.quantity
            self.product.stock -= self.quantity
            self.product.save()

        super(Order, self).save(*args, **kwargs)

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

