from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CheckoutForm
from .models import Category, Customer, OrderItem, Product


def home(request):
    best = Product.objects.annotate(sold=Sum("orderitem__quantity")).filter(sold__gt=0).order_by("-sold")[:4]
    return render(request, "hub/home.html", {
        "categories": Category.objects.all(),
        "sections": [("Featured products", Product.objects.filter(featured=True)[:4]),
                     ("New arrivals", Product.objects.order_by("-created")[:4]),
                     ("Best sellers", best)],
    })


@login_required
def shop(request):
    get = request.GET
    products = Product.objects.order_by({"low": "price", "high": "-price"}.get(get.get("sort"), "-created"))
    if get.get("q"):
        products = products.filter(name__icontains=get["q"])
    if get.get("category", "").isdigit():
        products = products.filter(category_id=get["category"])
    if get.get("gender"):
        products = products.filter(gender=get["gender"])
    for key, lookup in (("min", "price__gte"), ("max", "price__lte")):
        if get.get(key, "").isdigit():
            products = products.filter(**{lookup: get[key]})
    return render(request, "hub/shop.html", {"products": products, "categories": Category.objects.all()})


@login_required
def detail(request, pk):
    return render(request, "hub/detail.html", {"p": get_object_or_404(Product, pk=pk)})


def cart_lines(request):
    cart = request.session.get("hubcart", {})
    lines = [{"p": p, "qty": cart[str(p.pk)], "subtotal": p.price * cart[str(p.pk)]}
             for p in Product.objects.filter(pk__in=cart.keys())]
    return lines, sum(line["subtotal"] for line in lines)


@login_required
def cart(request):
    lines, total = cart_lines(request)
    return render(request, "hub/cart.html", {"lines": lines, "total": total})


@login_required
@require_POST
def cart_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    items = request.session.get("hubcart", {})
    value = request.POST.get("quantity", "1")
    quantity = min(int(value) if value.isdigit() else 1, product.stock)
    if quantity:
        items[str(pk)] = quantity
    else:
        items.pop(str(pk), None)
    request.session["hubcart"] = items
    messages.success(request, "Your cart was updated.")
    return redirect("cart")


@login_required
def checkout(request):
    lines, total = cart_lines(request)
    if not lines:
        return redirect("cart")
    customer, _ = Customer.objects.get_or_create(user=request.user)
    form = CheckoutForm(request.POST or None, initial={
        "full_name": customer.full_name, "phone": customer.phone, "address": customer.address})
    if form.is_valid():
        with transaction.atomic():
            for line in lines:
                taken = Product.objects.filter(pk=line["p"].pk, stock__gte=line["qty"]).update(stock=F("stock") - line["qty"])
                if not taken:
                    transaction.set_rollback(True)
                    messages.error(request, "Not enough stock: " + line["p"].name)
                    return redirect("cart")
            order = form.save(commit=False)
            order.customer, order.total = customer, total
            order.save()
            for line in lines:
                OrderItem.objects.create(order=order, product=line["p"], price=line["p"].price, quantity=line["qty"])
            for field in ("full_name", "phone", "address"):
                setattr(customer, field, getattr(order, field))
            customer.save()
        request.session["hubcart"] = {}
        messages.success(request, f"Thank you! Order #{order.pk} was placed.")
        return redirect("orders")
    return render(request, "hub/checkout.html", {"form": form, "lines": lines, "total": total})


@login_required
def orders(request):
    items = request.user.customer.order_set.order_by("-created") if hasattr(request.user, "customer") else []
    return render(request, "hub/orders.html", {"orders": items})


def register(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect("home")
    return render(request, "registration/register.html", {"form": form})
