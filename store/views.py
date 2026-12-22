
from decimal import Decimal

from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.http import require_POST
from django.db import transaction
from .forms import ReviewForm
from .models import Review
from django.contrib import messages
from .forms import CheckoutForm
from .models import Category, Product, Order, OrderItem, Review, PaymentSettings
from django.core.mail import send_mail
from django.conf import settings


# ---------------- HOME ----------------

def home(request):
    categories = Category.objects.all()

    featured_products = Product.objects.filter(
        is_active=True,
        featured=True
    )[:6]

    new_products = Product.objects.filter(
        is_active=True
    )[:6]

    return render(request, "store/home.html", {
        "categories": categories,
        "featured_products": featured_products,
        "new_products": new_products,
    })


# ---------------- SHOP ----------------

def shop(request):
    products = Product.objects.filter(
        is_active=True
    ).select_related("category")

    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    sort = request.GET.get("sort", "newest")

    if query:
        products = products.filter(name__icontains=query)

    if category_slug:
        products = products.filter(category__slug=category_slug)

    if sort == "price_low":
        products = products.order_by("price")
    elif sort == "price_high":
        products = products.order_by("-price")

    return render(request, "store/shop.html", {
        "products": products,
        "categories": Category.objects.all(),
        "query": query,
        "selected_category": category_slug,
        "selected_sort": sort,
    })


# ---------------- PRODUCT DETAIL ----------------

def product_detail(request, slug):
    product = get_object_or_404(
        Product,
        slug=slug,
        is_active=True
    )

    related_products = Product.objects.filter(
        category=product.category,
        is_active=True
    ).exclude(pk=product.pk)[:4]

    reviews = Review.objects.filter(
        product=product,
        is_approved=True
    )

    if request.method == "POST":
        review_form = ReviewForm(request.POST)

        if review_form.is_valid():
            review = review_form.save(commit=False)
            review.product = product
            review.is_approved = False
            review.save()

            messages.success(
                request,
                "Thank you! Your review has been submitted for approval."
            )

            return redirect("product_detail", slug=product.slug)

    else:
        review_form = ReviewForm()

    return render(request, "store/product_detail.html", {
        "product": product,
        "related_products": related_products,
        "reviews": reviews,
        "review_form": review_form,
    })

# ---------------- CART ----------------

@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id,
        is_active=True
    )

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (ValueError, TypeError):
        quantity = 1

    quantity = max(quantity, 1)

    if product.stock < 1:
        return redirect("cart")

    cart = request.session.get("cart", {})
    product_id = str(product.id)

    try:
        current_quantity = int(cart.get(product_id, 0))
    except (ValueError, TypeError):
        current_quantity = 0

    new_quantity = current_quantity + quantity

    cart[product_id] = min(new_quantity, product.stock)

    request.session["cart"] = cart
    request.session.modified = True

    return redirect("cart")


def cart_view(request):
    cart = request.session.get("cart", {})
    cart_items = []
    total = Decimal("0.00")

    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(
                id=product_id,
                is_active=True
            )
            quantity = int(quantity)

        except (Product.DoesNotExist, ValueError, TypeError):
            continue

        if product.stock < 1 or quantity < 1:
            continue

        quantity = min(quantity, product.stock)
        price = product.display_price
        item_total = price * quantity

        cart_items.append({
            "product": product,
            "quantity": quantity,
            "price": price,
            "item_total": item_total,
        })

        total += item_total

    return render(request, "store/cart.html", {
        "cart_items": cart_items,
        "total": total,
    })


@require_POST
def update_cart(request, product_id):
    cart = request.session.get("cart", {})
    product_id = str(product_id)

    if product_id in cart:

        try:
            quantity = int(request.POST.get("quantity", 1))
        except (ValueError, TypeError):
            quantity = 1

        try:
            product = Product.objects.get(
                id=product_id,
                is_active=True
            )

            if quantity <= 0 or product.stock <= 0:
                del cart[product_id]
            else:
                cart[product_id] = min(quantity, product.stock)

        except Product.DoesNotExist:
            del cart[product_id]

    request.session["cart"] = cart
    request.session.modified = True

    return redirect("cart")


@require_POST
def remove_from_cart(request, product_id):
    cart = request.session.get("cart", {})
    product_id = str(product_id)

    cart.pop(product_id, None)

    request.session["cart"] = cart
    request.session.modified = True

    return redirect("cart")


# ---------------- ABOUT ----------------

def about(request):
    return render(request, "store/about.html")


# ---------------- CHECKOUT ----------------


def checkout(request):

    cart = request.session.get("cart", {})

    if not cart:
        return redirect("cart")

    cart_items = []
    subtotal = Decimal("0.00")

    # Prepare cart details for display
    for product_id, quantity in cart.items():

        try:
            product = Product.objects.get(
                id=product_id,
                is_active=True
            )

            quantity = int(quantity)

        except (Product.DoesNotExist, ValueError, TypeError):
            continue

        if quantity < 1 or product.stock < quantity:
            continue

        price = product.display_price
        item_total = price * quantity

        cart_items.append({
            "product": product,
            "quantity": quantity,
            "price": price,
            "item_total": item_total,
        })

        subtotal += item_total

    if not cart_items:
        return redirect("cart")

    delivery_charges = Decimal("0.00")
    total = subtotal + delivery_charges

    if request.method == "POST":

        form = CheckoutForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            with transaction.atomic():

                verified_items = []
                verified_subtotal = Decimal("0.00")

                for product_id, quantity in cart.items():

                    try:
                        quantity = int(quantity)

                        product = Product.objects.select_for_update().get(
                            id=product_id,
                            is_active=True
                        )

                    except (
                        Product.DoesNotExist,
                        ValueError,
                        TypeError
                    ):

                        form.add_error(
                            None,
                            "A product in your cart is no longer available."
                        )
                        break

                    if quantity < 1 or product.stock < quantity:

                        form.add_error(
                            None,
                            f"Not enough stock available for {product.name}."
                        )
                        break

                    price = product.display_price
                    item_total = price * quantity

                    verified_items.append({
                        "product": product,
                        "quantity": quantity,
                        "price": price,
                    })

                    verified_subtotal += item_total

                if not form.errors:

                    data = form.cleaned_data

                    if data["payment_method"] == "cod":
                        payment_status = "pending"
                    else:
                        payment_status = "submitted"

                    verified_total = (
                        verified_subtotal + delivery_charges
                    )

                    order = Order.objects.create(
                        customer_name=data["customer_name"],
                        phone=data["phone"],
                        email=data["email"],
                        address=data["address"],
                        city=data["city"],
                        notes=data["notes"],
                        payment_method=data["payment_method"],
                        payment_status=payment_status,
                        payment_reference=data["payment_reference"],
                        payment_screenshot=data["payment_screenshot"],
                        subtotal=verified_subtotal,
                        delivery_charges=delivery_charges,
                        total=verified_total,
                    )

                    for item in verified_items:

                        OrderItem.objects.create(
                            order=order,
                            product=item["product"],
                            product_name=item["product"].name,
                            price=item["price"],
                            quantity=item["quantity"],
                        )

                    # Prepare order confirmation email

                    if data["email"]:

                        email_items = "\n".join([
                            f"{item['product_name']} x {item['quantity']} - Rs. {item['price'] * item['quantity']}"
                            for item in [
                                {
                                    "product_name": item["product"].name,
                                    "quantity": item["quantity"],
                                    "price": item["price"],
                                }
                                for item in verified_items
                            ]
                        ])

                        subject = f"CADMUS - Order Confirmation {order.order_number}"

                        message = f"""
Dear {order.customer_name},

Thank you for shopping with CADMUS!

Your order has been placed successfully.

Order Number: {order.order_number}

ORDER DETAILS:
{email_items}

Subtotal: Rs. {order.subtotal}
Delivery Charges: Rs. {order.delivery_charges}
Total: Rs. {order.total}

Payment Method: {order.get_payment_method_display()}

We will update you when your order is processed.

Thank you for choosing CADMUS.

CADMUS - A Literary Boutique
"""

                        # Send email after database transaction commits

                        transaction.on_commit(
                            lambda: send_mail(
                                subject,
                                message,
                                settings.DEFAULT_FROM_EMAIL,
                                [data["email"]],
                                fail_silently=False,
                            )
                        )

                    request.session["recent_order_number"] = (
                        order.order_number
                    )

                    request.session["cart"] = {}
                    request.session.modified = True

                    return redirect(
                        "order_success",
                        order_number=order.order_number
                    )

    else:
        form = CheckoutForm()

    payment_settings = PaymentSettings.objects.filter(pk=1).first()

    return render(request, "store/checkout.html", {
        "form": form,
        "cart_items": cart_items,
        "subtotal": subtotal,
        "delivery_charges": delivery_charges,
        "total": total,
        "payment_settings": payment_settings,
    })



# ---------------- ORDER SUCCESS ----------------

def order_success(request, order_number):

    # Only the browser session that placed this order
    # or an authenticated staff member can view this page.

    if (
        request.session.get("recent_order_number") != order_number
        and not (
            request.user.is_authenticated
            and request.user.is_staff
        )
    ):
        return redirect("track_order")

    order = get_object_or_404(
        Order,
        order_number=order_number
    )

    return render(request, "store/order_success.html", {
        "order": order,
    })


# ---------------- TRACK ORDER ----------------

def track_order(request):

    order = None
    error = None

    if request.method == "POST":

        order_number = request.POST.get(
            "order_number", ""
        ).strip().upper()

        phone = request.POST.get(
            "phone", ""
        ).strip()

        if not order_number or not phone:

            error = (
                "Please enter both your order number and phone number."
            )

        else:

            order = Order.objects.filter(
                order_number__iexact=order_number,
                phone=phone
            ).prefetch_related("items").first()

            if order is None:

                error = (
                    "No order found. Please check your order number "
                    "and phone number."
                )

    return render(request, "store/track_order.html", {
        "order": order,
        "error": error,
    })
