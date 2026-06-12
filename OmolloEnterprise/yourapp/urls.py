from django.urls import path

from . import views
from . import biometric_views
from . import facial_views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('sales/create/', views.create_sale, name='create_sale'),
    path('products/create/', views.create_product, name='create_product'),
    path('employees/create/', views.create_employee, name='create_employee'),
    path('expenses/create/', views.create_expense, name='create_expense'),
    path('suppliers/create/', views.create_supplier, name='create_supplier'),
    path('users/create/', views.create_user, name='create_user'),
    path('attendance/create/', views.create_attendance, name='create_attendance'),
    path('products/', views.ProductListView.as_view(), name='product_list'),
    path('sales/', views.SaleListView.as_view(), name='sale_list'),
    path('employees/', views.EmployeeListView.as_view(), name='employee_list'),
    path('attendance/', views.AttendanceListView.as_view(), name='attendance_list'),
    path('suppliers/', views.SupplierListView.as_view(), name='supplier_list'),
    path('expenses/', views.ExpenseListView.as_view(), name='expense_list'),
    path('users/', views.UserListView.as_view(), name='user_list'),

    # Biometric API endpoints
    path('api/biometric/check-in/', biometric_views.biometric_check_in, name='biometric_check_in'),
    path('api/biometric/check-out/', biometric_views.biometric_check_out, name='biometric_check_out'),
    path('api/biometric/status/<str:biometric_id>/', biometric_views.biometric_status, name='biometric_status'),
    path('biometric/dashboard/', biometric_views.biometric_dashboard, name='biometric_dashboard'),

    # Facial Recognition API endpoints
    path('api/facial/register/', facial_views.facial_register, name='facial_register'),
    path('api/facial/recognize/', facial_views.facial_recognize, name='facial_recognize'),
    path('api/facial/camera-health/', facial_views.facial_camera_health, name='facial_camera_health'),
    path('api/facial/available-cameras/', facial_views.facial_available_cameras, name='facial_available_cameras'),
    path('api/facial/registered-count/', facial_views.facial_registered_count, name='facial_registered_count'),
    path('api/facial/capture-register/', facial_views.facial_capture_and_register, name='facial_capture_register'),
    path('api/facial/registration-status/<str:biometric_id>/', facial_views.facial_registration_status, name='facial_registration_status'),
    path('facial/attendance/', facial_views.facial_attendance_interface, name='facial_attendance'),
    path('facial/registration/', facial_views.facial_registration_interface, name='facial_registration'),
]