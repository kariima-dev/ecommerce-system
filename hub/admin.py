from django.contrib import admin

from .models import Category, Customer, Order, OrderItem, Product

admin.site.site_header = "EVERYDAY HUB Admin"
admin.site.register(Category)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "gender", "price", "stock", "featured")
    list_editable = ("price", "stock", "featured")
    list_filter = ("category", "gender")
    search_fields = ("name",)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "phone", "address")


class Items(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "phone", "total", "status", "created")
    list_editable = ("status",)
    inlines = [Items]
