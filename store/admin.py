
from django.contrib import admin, messages
from django.db import transaction
from django.db.models import F
from django.utils.html import format_html

from .models import Category, Product, Order, OrderItem, Review, PaymentSettings


# ==========================================
# CATEGORY ADMIN
# ==========================================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = ("name", "slug")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


# ==========================================
# PRODUCT ADMIN
# ==========================================

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "category",
        "price",
        "sale_price",
        "stock",
        "is_active",
        "featured",
    )

    list_filter = (
        "category",
        "is_active",
        "featured",
    )

    search_fields = ("name",)

    prepopulated_fields = {
        "slug": ("name",)
    }


# ==========================================
# ORDER ITEMS INLINE
# ==========================================

class OrderItemInline(admin.TabularInline):

    model = OrderItem
    extra = 0
    can_delete = False

    readonly_fields = (
        "product",
        "product_name",
        "price",
        "quantity",
    )


# ==========================================
# ORDER ADMIN
# ==========================================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "order_number",
        "customer_name",
        "phone",
        "total",
        "payment_method",
        "payment_status",
        "order_status",
        "stock_deducted",
        "created_at",
    )

    list_filter = (
        "order_status",
        "payment_status",
        "payment_method",
        "created_at",
    )

    search_fields = (
        "order_number",
        "customer_name",
        "phone",
        "email",
    )

    readonly_fields = (
    "order_number",
    "subtotal",
    "delivery_charges",
    "total",
    "created_at",
    "stock_deducted",
    "payment_proof_preview",
    "order_status",
    "payment_status",
)
    
    fields = (
        "order_number",
        "customer_name",
        "phone",
        "email",
        "address",
        "city",
        "notes",
        "payment_method",
        "payment_status",
        "payment_reference",
        "payment_screenshot",
        "payment_proof_preview",
        "order_status",
        "stock_deducted",
        "subtotal",
        "delivery_charges",
        "total",
        "created_at",
    )

    inlines = [OrderItemInline]

    actions = [
        "verify_payment",
        "reject_payment",
        "confirm_orders",
        "cancel_orders",
        "mark_processing",
        "mark_shipped",
        "mark_delivered",
    ]

    # ==========================================
    # PAYMENT PROOF PREVIEW
    # ==========================================

    def payment_proof_preview(self, obj):

        if obj.payment_screenshot:

            return format_html(
                '<a href="{}" target="_blank">View Payment Screenshot</a>',
                obj.payment_screenshot.url
            )

        return "No screenshot uploaded"

    payment_proof_preview.short_description = "Payment Proof"

    # ==========================================
    # VERIFY PAYMENT
    # ==========================================

    @admin.action(description="Verify selected payments")
    def verify_payment(self, request, queryset):

        updated = 0

        for order in queryset:

            if order.payment_status == "submitted":

                order.payment_status = "paid"

                order.save(
                    update_fields=["payment_status"]
                )

                updated += 1

        self.message_user(
            request,
            f"{updated} payment(s) verified.",
            messages.SUCCESS
        )

    # ==========================================
    # REJECT PAYMENT
    # ==========================================

    @admin.action(description="Reject selected payments")
    def reject_payment(self, request, queryset):

        updated = 0

        for order in queryset:

            if order.payment_status == "submitted":

                order.payment_status = "rejected"

                order.save(
                    update_fields=["payment_status"]
                )

                updated += 1

        self.message_user(
            request,
            f"{updated} payment(s) rejected.",
            messages.WARNING
        )

    # ==========================================
    # CONFIRM ORDER + DEDUCT STOCK
    # ==========================================

    @admin.action(description="Confirm orders and deduct stock")
    def confirm_orders(self, request, queryset):

        confirmed = 0
        errors = []

        for selected_order in queryset:

            try:

                with transaction.atomic():

                    order = Order.objects.select_for_update().get(
                        pk=selected_order.pk
                    )

                    if order.order_status == "cancelled":

                        errors.append(
                            f"{order.order_number}: Order is cancelled."
                        )

                        continue

                    if (
                        order.payment_method != "cod"
                        and order.payment_status != "paid"
                    ):

                        errors.append(
                            f"{order.order_number}: Payment is not verified."
                        )

                        continue

                    if order.stock_deducted:

                        errors.append(
                            f"{order.order_number}: Stock already deducted."
                        )

                        continue

                    items = list(
                        order.items.select_related("product")
                    )

                    # Check all product stock first

                    for item in items:

                        if item.product is None:

                            raise ValueError(
                                f"{item.product_name} no longer exists."
                            )

                        if item.product.stock < item.quantity:

                            raise ValueError(
                                f"Not enough stock for {item.product.name}."
                            )

                    # Deduct product stock

                    for item in items:

                        Product.objects.filter(
                            pk=item.product_id
                        ).update(
                            stock=F("stock") - item.quantity
                        )

                    # Update order status

                    order.order_status = "confirmed"
                    order.stock_deducted = True

                    order.save(
                        update_fields=[
                            "order_status",
                            "stock_deducted",
                        ]
                    )

                    confirmed += 1

            except ValueError as error:

                errors.append(
                    f"{selected_order.order_number}: {error}"
                )

        if confirmed:

            self.message_user(
                request,
                f"{confirmed} order(s) confirmed and stock deducted.",
                messages.SUCCESS
            )

        for error in errors:

            self.message_user(
                request,
                error,
                messages.ERROR
            )

    # ==========================================
    # CANCEL ORDER + RESTORE STOCK
    # ==========================================

    @admin.action(description="Cancel orders and restore stock")
    def cancel_orders(self, request, queryset):

        cancelled = 0

        for selected_order in queryset:

            with transaction.atomic():

                order = Order.objects.select_for_update().get(
                    pk=selected_order.pk
                )

                if order.order_status == "cancelled":
                    continue

                # Restore stock only if previously deducted

                if order.stock_deducted:

                    for item in order.items.all():

                        if item.product_id:

                            Product.objects.filter(
                                pk=item.product_id
                            ).update(
                                stock=F("stock") + item.quantity
                            )

                    order.stock_deducted = False

                order.order_status = "cancelled"

                order.save(
                    update_fields=[
                        "order_status",
                        "stock_deducted",
                    ]
                )

                cancelled += 1

        self.message_user(
            request,
            f"{cancelled} order(s) cancelled. Stock restored where applicable.",
            messages.SUCCESS
        )

    # ==========================================
    # MARK ORDER AS PROCESSING
    # ==========================================

    @admin.action(description="Mark orders as processing")
    def mark_processing(self, request, queryset):

        updated = queryset.filter(
            order_status="confirmed"
        ).update(
            order_status="processing"
        )

        self.message_user(
            request,
            f"{updated} order(s) marked as processing.",
            messages.SUCCESS
        )

    # ==========================================
    # MARK ORDER AS SHIPPED
    # ==========================================

    @admin.action(description="Mark orders as shipped")
    def mark_shipped(self, request, queryset):

        updated = queryset.filter(
            order_status="processing"
        ).update(
            order_status="shipped"
        )

        self.message_user(
            request,
            f"{updated} order(s) marked as shipped.",
            messages.SUCCESS
        )

    # ==========================================
    # MARK ORDER AS DELIVERED
    # ==========================================

    @admin.action(description="Mark orders as delivered")
    def mark_delivered(self, request, queryset):

        updated = queryset.filter(
            order_status="shipped"
        ).update(
            order_status="delivered"
        )

        self.message_user(
            request,
            f"{updated} order(s) marked as delivered.",
            messages.SUCCESS
        )


    @admin.register(Review)
    class ReviewAdmin(admin.ModelAdmin):

        list_display = (
        "reviewer_name",
        "product",
        "rating",
        "is_approved",
        "created_at",
    )

        list_filter = ("rating", "is_approved", "created_at")

        search_fields = (
        "reviewer_name",
        "product__name",
        "comment",
    )

        list_editable = ("is_approved",)

        readonly_fields = ("created_at",) 



    # ==========================================
# PAYMENT SETTINGS ADMIN
# ==========================================

    @admin.register(PaymentSettings)
    class PaymentSettingsAdmin(admin.ModelAdmin):

        fieldsets = (
        ("Bank Transfer Details", {
            "fields": (
                "bank_name",
                "bank_account_title",
                "bank_account_number",
                "bank_iban",
            )
        }),

        ("Easypaisa Details", {
            "fields": (
                "easypaisa_account_title",
                "easypaisa_number",
            )
        }),

        ("JazzCash Details", {
            "fields": (
                "jazzcash_account_title",
                "jazzcash_number",
            )
        }),
    )

        def has_add_permission(self, request):
            return not PaymentSettings.objects.exists()

        def has_delete_permission(self, request, obj=None):
            return False  


    
