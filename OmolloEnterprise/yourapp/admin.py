from django.contrib import admin
from .models import Product, Sale, Employee, Attendance, Expense, Supplier, Users

admin.site.register(Product)
admin.site.register(Sale)
admin.site.register(Employee)
admin.site.register(Attendance)
admin.site.register(Expense)
admin.site.register(Supplier)
admin.site.register(Users)
