from django.db import models


class Supplier(models.Model):
    name = models.CharField(max_length=50)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity_in_stock = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Users(models.Model):
    username = models.CharField(max_length=150, unique=True)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    role = models.CharField(max_length=100, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username


class Employee(models.Model):
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    position = models.CharField(max_length=150)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    hire_date = models.DateField(blank=True, null=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Biometric fields
    biometric_id = models.CharField(max_length=100, unique=True, blank=True, null=True, help_text="Unique biometric identifier")
    fingerprint_template = models.TextField(blank=True, null=True, help_text="Fingerprint template data")
    facial_template = models.TextField(blank=True, null=True, help_text="Facial recognition template data")
    biometric_registered = models.BooleanField(default=False, help_text="Whether biometric data is registered")

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def is_biometric_enabled(self):
        return bool(self.biometric_registered and (self.fingerprint_template or self.facial_template))


class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('leave', 'Leave'),
        ('late', 'Late'),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date = models.DateField()
    check_in = models.TimeField(blank=True, null=True)
    check_out = models.TimeField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='present')

    # Biometric fields
    biometric_check_in = models.BooleanField(default=False, help_text="Whether check-in was done via biometrics")
    biometric_check_out = models.BooleanField(default=False, help_text="Whether check-out was done via biometrics")
    check_in_device = models.CharField(max_length=100, blank=True, null=True, help_text="Device used for check-in")
    check_out_device = models.CharField(max_length=100, blank=True, null=True, help_text="Device used for check-out")
    biometric_confidence = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True, help_text="Biometric match confidence score")

    class Meta:
        unique_together = ('employee', 'date')

    def __str__(self):
        return f"{self.employee} - {self.date}"

    def mark_biometric_check_in(self, device_id=None, confidence=None):
        """Mark biometric check-in"""
        from django.utils import timezone
        self.check_in = timezone.now().time()
        self.biometric_check_in = True
        if device_id:
            self.check_in_device = device_id
        if confidence is not None:
            self.biometric_confidence = confidence
        self.status = 'present'
        self.save()

    def mark_biometric_check_out(self, device_id=None, confidence=None):
        """Mark biometric check-out"""
        from django.utils import timezone
        self.check_out = timezone.now().time()
        self.biometric_check_out = True
        if device_id:
            self.check_out_device = device_id
        if confidence is not None:
            self.biometric_confidence = confidence
        self.save()


class Expense(models.Model):
    title = models.CharField(max_length=250)
    category = models.CharField(max_length=150, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.amount}"


class Sale(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    sale_date = models.DateTimeField()
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        
        # Deduct from stock only on first save (new sale)
        if not self.pk:
            self.product.quantity_in_stock -= self.quantity
            # Update product price to match sale price
            self.product.price = self.unit_price
            self.product.save()
        
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Sale #{self.id or 'NEW'} - {self.product.name} ({self.quantity})"
