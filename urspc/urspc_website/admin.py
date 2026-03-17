from django.contrib import admin
from .models import Product, Category, Service, AboutPage, ContactInfo

# Register your models here.
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'category', 'is_featured')
    list_filter = ('category', 'is_featured')
    search_fields = ('name',)
admin.site.register(Product, ProductAdmin)
admin.site.register(Category)
admin.site.register(Service)
admin.site.register(AboutPage)
admin.site.register(ContactInfo)