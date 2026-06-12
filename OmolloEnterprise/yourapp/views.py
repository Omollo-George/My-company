from django.db import models
from django.shortcuts import render, redirect
from django.views.generic import ListView
from django.utils import timezone
from django.contrib import messages

from .models import Product, Sale, Employee, Attendance, Expense, Supplier, Users
from .forms import SaleForm, ProductForm, EmployeeForm, ExpenseForm, SupplierForm, UsersForm, AttendanceForm


def dashboard(request):
    total_products_sold = Sale.objects.aggregate(total=models.Sum('quantity'))['total'] or 0
    total_stock_remaining = Product.objects.aggregate(total=models.Sum('quantity_in_stock'))['total'] or 0

    return render(request, 'yourapp/dashboard.html', {
        'products_count': Product.objects.count(),
        'sales_count': Sale.objects.count(),
        'employees_count': Employee.objects.count(),
        'attendance_count': Attendance.objects.count(),
        'expense_count': Expense.objects.count(),
        'suppliers_count': Supplier.objects.count(),
        'users_count': Users.objects.count(),
        'total_expenses': Expense.objects.aggregate(total=models.Sum('amount'))['total'] or 0,
        'total_products_sold': total_products_sold,
        'total_stock_remaining': total_stock_remaining,
    })


def create_sale(request):
    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            sale = form.save(commit=False)
            sale.sale_date = timezone.now()
            sale.save()
            messages.success(request, f'Sale recorded successfully! Sales count updated.')
            return redirect('create_sale')
    else:
        form = SaleForm()

    return render(request, 'yourapp/create_sale.html', {
        'form': form,
        'sales_count': Sale.objects.count(),
    })


def create_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product added successfully!')
            return redirect('create_product')
    else:
        form = ProductForm()

    return render(request, 'yourapp/create_form.html', {
        'form': form,
        'title': 'Add Product',
        'entity_name': 'Product',
        'count': Product.objects.count(),
    })


def create_employee(request):
    if request.method == 'POST':
        form = EmployeeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Employee added successfully!')
            return redirect('create_employee')
    else:
        form = EmployeeForm()

    return render(request, 'yourapp/create_form.html', {
        'form': form,
        'title': 'Add Employee',
        'entity_name': 'Employee',
        'count': Employee.objects.count(),
    })


def create_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expense recorded successfully!')
            return redirect('create_expense')
    else:
        form = ExpenseForm()

    return render(request, 'yourapp/create_form.html', {
        'form': form,
        'title': 'Record Expense',
        'entity_name': 'Expense',
        'count': Expense.objects.count(),
    })


def create_supplier(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier added successfully!')
            return redirect('create_supplier')
    else:
        form = SupplierForm()

    return render(request, 'yourapp/create_form.html', {
        'form': form,
        'title': 'Add Supplier',
        'entity_name': 'Supplier',
        'count': Supplier.objects.count(),
    })


def create_user(request):
    if request.method == 'POST':
        form = UsersForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'User added successfully!')
            return redirect('create_user')
    else:
        form = UsersForm()

    return render(request, 'yourapp/create_form.html', {
        'form': form,
        'title': 'Add User',
        'entity_name': 'User',
        'count': Users.objects.count(),
    })


def create_attendance(request):
    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Attendance record added successfully!')
            return redirect('create_attendance')
    else:
        form = AttendanceForm()

    return render(request, 'yourapp/create_form.html', {
        'form': form,
        'title': 'Record Attendance',
        'entity_name': 'Attendance',
        'count': Attendance.objects.count(),
    })


class ProductListView(ListView):
    model = Product
    template_name = 'yourapp/product_list_detail.html'
    context_object_name = 'products'
    paginate_by = 20

    def get_queryset(self):
        return Product.objects.filter(active=True).order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Products'
        context['total_products'] = Product.objects.count()
        context['total_stock'] = Product.objects.aggregate(total=models.Sum('quantity_in_stock'))['total'] or 0
        return context


class SaleListView(ListView):
    model = Sale
    template_name = 'yourapp/model_list.html'
    context_object_name = 'objects'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Sales'
        return context


class EmployeeListView(ListView):
    model = Employee
    template_name = 'yourapp/employee_list.html'
    context_object_name = 'employees'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Employees'
        return context


class SupplierListView(ListView):
    model = Supplier
    template_name = 'yourapp/model_list.html'
    context_object_name = 'objects'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Suppliers'
        return context


class AttendanceListView(ListView):
    model = Attendance
    template_name = 'yourapp/attendance_list.html'
    context_object_name = 'objects'
    paginate_by = 25
    ordering = ['-date', '-check_in']

    def get_queryset(self):
        return Attendance.objects.select_related('employee').order_by('-date', '-check_in')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Attendance'
        return context


class ExpenseListView(ListView):
    model = Expense
    template_name = 'yourapp/model_list.html'
    context_object_name = 'objects'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Expenses'
        return context


class UserListView(ListView):
    model = Users
    template_name = 'yourapp/model_list.html'
    context_object_name = 'objects'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Users'
        return context
