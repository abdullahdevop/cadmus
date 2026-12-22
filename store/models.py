
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products"
    )

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()

    price = models.DecimalField(max_digits=10, decimal_places=2)
    sale_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True
    )

    stock = models.PositiveIntegerField(default=0)
    featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def display_price(self):
        if self.sale_price is not None:
            return self.sale_price
        return self.price

    @property
    def is_in_stock(self):
        return self.stock > 0

    def __str__(self):
        return self.name


# =================================
# ORDERS
# =================================

class Order(models.Model):

    PAYMENT_CHOICES = [
        ("cod", "Cash on Delivery"),
        ("bank", "Direct Bank Transfer"),
        ("easypaisa", "Easypaisa"),
        ("jazzcash", "JazzCash"),
    ]

    PAYMENT_STATUS = [
        ("pending", "Payment Pending"),
        ("submitted", "Proof Submitted"),
        ("paid", "Payment Verified"),
        ("rejected", "Payment Rejected"),
    ]

    ORDER_STATUS = [
        ("pending", "Pending"),
        ("confirmed", "Confirmed"),
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    order_number = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )

    customer_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)

    address = models.TextField()
    city = models.CharField(max_length=100)
    notes = models.TextField(blank=True)

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default="pending"
    )

    payment_reference = models.CharField(
        max_length=100,
        blank=True
    )

    payment_screenshot = models.ImageField(
        upload_to="payment_proofs/",
        blank=True,
        null=True
    )

    order_status = models.CharField(
        max_length=20,
        choices=ORDER_STATUS,
        default="pending"
    )

    # Tracks whether product stock has been deducted
    stock_deducted = models.BooleanField(default=False)

    subtotal = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    delivery_charges = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    total = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.order_number:
            import uuid
            self.order_number = "CAD-" + uuid.uuid4().hex[:10].upper()

        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items"
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True
    )

    product_name = models.CharField(max_length=200)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    quantity = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"

class Review(models.Model):

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews"
    )

    reviewer_name = models.CharField(max_length=100)

    rating = models.PositiveSmallIntegerField(
        choices=[
            (1, "1 Star"),
            (2, "2 Stars"),
            (3, "3 Stars"),
            (4, "4 Stars"),
            (5, "5 Stars"),
        ]
    )

    comment = models.TextField()

    is_approved = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reviewer_name} - {self.product.name}"



class PaymentSettings(models.Model):

    bank_name = models.CharField(max_length=100, blank=True)
    bank_account_title = models.CharField(max_length=150, blank=True)
    bank_account_number = models.CharField(max_length=100, blank=True)
    bank_iban = models.CharField(max_length=100, blank=True)

    easypaisa_account_title = models.CharField(max_length=150, blank=True)
    easypaisa_number = models.CharField(max_length=30, blank=True)

    jazzcash_account_title = models.CharField(max_length=150, blank=True)
    jazzcash_number = models.CharField(max_length=30, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "CADMUS Payment Details"

    class Meta:
        verbose_name = "Payment Settings"
        verbose_name_plural = "Payment Settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
