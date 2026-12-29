from django import forms
from django.core.validators import RegexValidator

from .models import Order


class CheckoutForm(forms.ModelForm):
    phone = forms.CharField(max_length=20, validators=[RegexValidator(r"^\+?[0-9 ]{7,}$", "Enter a valid phone number.")])

    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "payment"]
