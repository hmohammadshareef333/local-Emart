import json
from decimal import Decimal, InvalidOperation
import razorpay
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .forms import AddressForm
from .models import Category, Order, OrderItem, Product

def client():
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

def cart_count(request):
    return {"cart_count": sum(request.session.get("cart", {}).values())}

def cart_lines(request):
    cart = request.session.get("cart", {})
    lines = [(p, cart[str(p.pk)]) for p in Product.objects.filter(pk__in=cart, active=True)]
    rows = [{"product": p, "qty": q, "subtotal": p.price * q} for p, q in lines]
    return rows, sum((r["subtotal"] for r in rows), Decimal(0))

def home(request):
    items = Product.objects.filter(active=True).order_by("-pk")
    g = request.GET
    if g.get("q"):
        items = items.filter(name__icontains=g["q"])
    if g.get("category", "").isdigit():
        items = items.filter(category_id=g["category"])
    for key, lookup in (("min", "price__gte"), ("max", "price__lte")):
        try:
            value = Decimal(g.get(key, ""))
            if value.is_finite():
                items = items.filter(**{lookup: value})
        except InvalidOperation:
            pass
    return render(request, "home.html", {"products": items, "categories": Category.objects.all()})

def product(request, pk):
    return render(request, "product.html", {"p": get_object_or_404(Product, pk=pk, active=True)})

def cart(request):
    rows, total = cart_lines(request)
    return render(request, "cart.html", {"rows": rows, "total": total})

@require_POST
def cart_update(request, pk):
    p = get_object_or_404(Product, pk=pk, active=True)
    data = request.session.get("cart", {})
    qty, action = data.get(str(pk), 0), request.POST.get("action")
    qty = {"add": qty + 1, "minus": qty - 1}.get(action, 0)
    if qty > p.stock:
        messages.warning(request, f"Only {p.stock} of {p.name} in stock.")
        qty = p.stock
    if qty > 0:
        data[str(pk)] = qty
    else:
        data.pop(str(pk), None)
    request.session["cart"] = data
    return redirect("cart")

def register(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect("cart")
    return render(request, "form.html", {"form": form, "title": "Create your account", "button": "Register"})

@login_required
def checkout(request):
    rows, total = cart_lines(request)
    if not rows:
        return redirect("cart")
    form = AddressForm(request.POST or None)
    if form.is_valid():
        if any(r["qty"] > r["product"].stock for r in rows):
            messages.warning(request, "Some items exceed available stock. Update your cart.")
            return redirect("cart")
        with transaction.atomic():
            order = form.save(commit=False)
            order.user, order.total = request.user, total
            order.save()
            for r in rows:
                OrderItem.objects.create(order=order, product=r["product"], price=r["product"].price, quantity=r["qty"])
        return redirect("pay", order.pk)
    return render(request, "form.html", {"form": form, "title": "Delivery address", "button": "Review order", "total": total})

@login_required
def orders(request):
    qs = Order.objects.filter(user=request.user).prefetch_related("items__product").order_by("-pk")
    return render(request, "orders.html", {"orders": qs})

@login_required
def pay(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user, status="pending")
    ready = bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)
    if ready and not order.razorpay_order_id:
        try:
            created = client().order.create({"amount": int(order.total * 100), "currency": "INR",
                                             "receipt": str(order.pk), "payment_capture": 1})
            order.razorpay_order_id = created["id"]
            order.save(update_fields=["razorpay_order_id"])
        except Exception:
            ready = False
    return render(request, "pay.html", {"order": order, "ready": ready, "key": settings.RAZORPAY_KEY_ID,
                                        "amount": int(order.total * 100)})

@transaction.atomic
def mark_paid(order_id, payment_id):
    """Safe to call twice: only a pending order is processed."""
    order = Order.objects.select_for_update().get(razorpay_order_id=order_id)
    if order.status != "pending":
        return
    items = list(order.items.all())
    stock = {p.pk: p for p in Product.objects.select_for_update().filter(pk__in=[i.product_id for i in items]).order_by("pk")}
    if all(stock[i.product_id].stock >= i.quantity for i in items):
        for i in items:
            stock[i.product_id].stock -= i.quantity
            stock[i.product_id].save(update_fields=["stock"])
        order.status = "paid"
    else:
        order.status = "needs_refund"
    order.payment_id = payment_id
    order.save(update_fields=["status", "payment_id"])

@require_POST
@login_required
def verify(request):
    data = {k: request.POST.get(k, "") for k in ("razorpay_order_id", "razorpay_payment_id", "razorpay_signature")}
    get_object_or_404(Order, razorpay_order_id=data["razorpay_order_id"] or None, user=request.user)
    try:
        client().utility.verify_payment_signature(data)
    except razorpay.errors.SignatureVerificationError:
        return HttpResponseBadRequest("Payment could not be verified.")
    mark_paid(data["razorpay_order_id"], data["razorpay_payment_id"])
    request.session.pop("cart", None)
    return redirect("orders")

@csrf_exempt
@require_POST
def webhook(request):
    if not settings.RAZORPAY_WEBHOOK_SECRET:
        return HttpResponseBadRequest()
    try:
        body = request.body.decode()
        client().utility.verify_webhook_signature(body, request.headers.get("X-Razorpay-Signature", ""), settings.RAZORPAY_WEBHOOK_SECRET)
        event = json.loads(body)
        if event["event"] == "payment.captured":
            payment = event["payload"]["payment"]["entity"]
            mark_paid(payment["order_id"], payment["id"])
    except (razorpay.errors.SignatureVerificationError, ValueError, KeyError, Order.DoesNotExist):
        return HttpResponseBadRequest()
    return HttpResponse("ok")
