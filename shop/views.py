from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Order, OrderItem, Product


@login_required
def home(request):
    categories = Product.objects.values_list("category", flat=True).distinct().order_by("category")
    return render(request, "shop/home.html", {"categories": categories})


@login_required
def products(request):
    query = request.GET.get("q", "")
    category = request.GET.get("category", "")
    products = Product.objects.all()
    if query:
        products = products.filter(name__icontains=query)
    if category:
        products = products.filter(category=category)
    categories = Product.objects.values_list("category", flat=True).distinct().order_by("category")
    return render(request, "shop/products.html",
                  {"products": products, "categories": categories, "q": query})


@login_required
def detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "shop/detail.html", {"product": product})


def cart_lines(request):
    cart = request.session.get("cart", {})
    lines = [{"product": p, "quantity": cart[str(p.pk)], "subtotal": p.price * cart[str(p.pk)]}
             for p in Product.objects.filter(pk__in=cart.keys())]
    return lines, sum(line["subtotal"] for line in lines)


@login_required
def cart_view(request):
    lines, total = cart_lines(request)
    return render(request, "shop/cart.html", {"lines": lines, "total": total})


@require_POST
def cart_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get("cart", {})
    try:
        quantity = int(request.POST.get("quantity", 1))
    except ValueError:
        quantity = 1
    quantity = max(0, min(quantity, product.stock))
    if quantity:
        cart[str(pk)] = quantity
    else:
        cart.pop(str(pk), None)
    request.session["cart"] = cart
    messages.success(request, "Cart-ka waa la cusboonaysiiyay.")
    return redirect("cart")


@login_required
def checkout(request):
    lines, total = cart_lines(request)
    if not lines:
        return redirect("cart")
    if request.method == "POST":
        address = request.POST.get("address", "").strip()
        phone = request.POST.get("phone", "").strip()
        short = [l["product"].name for l in lines if l["quantity"] > l["product"].stock]
        if short:
            messages.error(request, "Kayd kugu filan ma jiro: " + ", ".join(short))
            return redirect("cart")
        if address and phone:
            with transaction.atomic():
                order = Order.objects.create(user=request.user, address=address,
                                             phone=phone, total=total)
                for line in lines:
                    product = line["product"]
                    OrderItem.objects.create(order=order, product=product,
                                             quantity=line["quantity"], price=product.price)
                    product.stock -= line["quantity"]
                    product.save()
            request.session["cart"] = {}
            messages.success(request, f"Dalabkaaga #{order.pk} waa la diiwaangeliyay.")
            return redirect("orders")
        messages.error(request, "Buuxi cinwaanka iyo telefoonka.")
    return render(request, "shop/checkout.html", {"lines": lines, "total": total})


@login_required
def orders(request):
    items = Order.objects.filter(user=request.user).order_by("-created")
    return render(request, "shop/orders.html", {"orders": items})


def register(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect("home")
    return render(request, "registration/register.html", {"form": form})
