
from django import forms
from .models import Order


class CheckoutForm(forms.Form):

    customer_name = forms.CharField(
        max_length=150,
        label="Full Name"
    )

    phone = forms.CharField(
        max_length=20,
        label="Phone Number"
    )

    email = forms.EmailField(
        required=False,
        label="Email (Optional)"
    )

    address = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}),
        label="Complete Delivery Address"
    )

    city = forms.CharField(
        max_length=100,
        label="City"
    )

    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
        label="Order Notes (Optional)"
    )

    payment_method = forms.ChoiceField(
        choices=Order.PAYMENT_CHOICES,
        label="Payment Method"
    )

    payment_reference = forms.CharField(
        max_length=100,
        required=False,
        label="Transaction ID / Reference"
    )

    payment_screenshot = forms.ImageField(
        required=False,
        label="Payment Screenshot"
    )

    def clean_payment_screenshot(self):

        screenshot = self.cleaned_data.get("payment_screenshot")

        if screenshot:

            # Maximum upload size: 5 MB
            max_size = 5 * 1024 * 1024

            if screenshot.size > max_size:
                raise forms.ValidationError(
                    "Image size must not exceed 5 MB."
                )

            # Allow only selected image formats
            allowed_formats = ["JPEG", "PNG", "WEBP"]

            image_format = getattr(
                getattr(screenshot, "image", None),
                "format",
                None
            )

            if image_format not in allowed_formats:
                raise forms.ValidationError(
                    "Only JPG, PNG and WebP images are allowed."
                )

        return screenshot

    def clean(self):

        cleaned_data = super().clean()

        payment_method = cleaned_data.get("payment_method")

        if payment_method in ["bank", "easypaisa", "jazzcash"]:

            if not cleaned_data.get("payment_reference"):
                self.add_error(
                    "payment_reference",
                    "Please enter your transaction ID."
                )

            if not cleaned_data.get("payment_screenshot"):
                self.add_error(
                    "payment_screenshot",
                    "Please upload your payment screenshot."
                )

        return cleaned_data


from .models import Review


class ReviewForm(forms.ModelForm):

    class Meta:
        model = Review

        fields = [
            "reviewer_name",
            "rating",
            "comment",
        ]

        widgets = {
            "comment": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Share your thoughts about this product..."
            }),
        }

        labels = {
            "reviewer_name": "Your Name",
            "rating": "Your Rating",
            "comment": "Your Review",
        }