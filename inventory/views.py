from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_date  # for parsing dates

from .models import Product, Order
from .serializers import ProductSerializer, OrderSerializer


# Product API: Full CRUD
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all().order_by('-created_at')
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all().order_by('-created_at')
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        product = serializer.validated_data['product']
        quantity = serializer.validated_data['quantity']

        if quantity > product.stock:
            raise ValidationError({'error': 'Ordered quantity exceeds available stock.'})

        # Reduce stock
        product.stock -= quantity
        product.save()

        # Calculate total price
        total_price = product.price * quantity
        serializer.save(total_price=total_price)

    def perform_update(self, serializer):
        instance = self.get_object()
        product = serializer.validated_data.get('product', instance.product)
        new_quantity = serializer.validated_data.get('quantity', instance.quantity)
        old_quantity = instance.quantity

        quantity_diff = new_quantity - old_quantity

        if quantity_diff > product.stock:
            raise ValidationError({'error': 'Updated quantity exceeds available stock.'})

        # Adjust stock
        product.stock -= quantity_diff
        product.save()

        total_price = product.price * new_quantity
        serializer.save(total_price=total_price)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        product = instance.product
        quantity = instance.quantity

        # Return stock
        product.stock += quantity
        product.save()

        return super().destroy(request, *args, **kwargs)


# Sales Report API: total products, orders, stock, revenue
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def sales_report(request):
    # Parse optional date filters
    start_date = parse_date(request.GET.get('start_date'))
    end_date = parse_date(request.GET.get('end_date'))

    # Filter orders by date if provided
    orders = Order.objects.all()
    if start_date:
        orders = orders.filter(created_at__date__gte=start_date)
    if end_date:
        orders = orders.filter(created_at__date__lte=end_date)

    total_products = Product.objects.count()
    total_stock = Product.objects.aggregate(Sum('stock'))['stock__sum'] or 0
    total_orders = orders.count()
    total_revenue = orders.aggregate(Sum('total_price'))['total_price__sum'] or 0

    return Response({
        "total_products": total_products,
        "total_stock_left": total_stock,
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "start_date": str(start_date) if start_date else None,
        "end_date": str(end_date) if end_date else None,
    })


