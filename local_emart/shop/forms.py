from django import forms
from django.core.validators import RegexValidator
from .models import Order

class AddressForm(forms.ModelForm):
    phone = forms.CharField(validators=[RegexValidator(r"^[6-9]\d{9}$", "Enter a 10-digit mobile number.")])
    pincode = forms.CharField(validators=[RegexValidator(r"^[1-9]\d{5}$", "Enter a 6-digit PIN code.")])
    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "city", "pincode"]
