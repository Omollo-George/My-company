from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from django.utils import timezone
import json

from .models import Employee, Attendance


@csrf_exempt
@require_POST
def biometric_check_in(request):
    """
    API endpoint for biometric check-in
    Expected POST data: {"biometric_id": "employee_biometric_id", "device_id": "device_identifier", "confidence": 95.5}
    """
    try:
        data = json.loads(request.body)
        biometric_id = data.get('biometric_id')
        device_id = data.get('device_id', 'unknown')
        confidence = data.get('confidence', None)

        if not biometric_id:
            return JsonResponse({'success': False, 'error': 'Biometric ID is required'}, status=400)

        # Find employee by biometric ID
        try:
            employee = Employee.objects.get(biometric_id=biometric_id, active=True)
        except Employee.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Employee not found or not active'}, status=404)

        # Check if employee has biometric enabled
        if not employee.is_biometric_enabled():
            return JsonResponse({'success': False, 'error': 'Biometric authentication not enabled for this employee'}, status=403)

        # Get or create attendance record for today
        today = timezone.now().date()
        attendance, created = Attendance.objects.get_or_create(
            employee=employee,
            date=today,
            defaults={'status': 'present'}
        )

        # Check if already checked in
        if attendance.check_in:
            return JsonResponse({
                'success': False,
                'error': 'Already checked in today',
                'check_in_time': attendance.check_in.strftime('%H:%M:%S') if attendance.check_in else None
            }, status=409)

        # Mark biometric check-in
        attendance.mark_biometric_check_in(device_id=device_id, confidence=confidence)

        return JsonResponse({
            'success': True,
            'message': f'Check-in successful for {employee.get_full_name()}',
            'employee': employee.get_full_name(),
            'check_in_time': attendance.check_in.strftime('%H:%M:%S'),
            'device': device_id
        })

    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_POST
def biometric_check_out(request):
    """
    API endpoint for biometric check-out
    Expected POST data: {"biometric_id": "employee_biometric_id", "device_id": "device_identifier", "confidence": 95.5}
    """
    try:
        data = json.loads(request.body)
        biometric_id = data.get('biometric_id')
        device_id = data.get('device_id', 'unknown')
        confidence = data.get('confidence', None)

        if not biometric_id:
            return JsonResponse({'success': False, 'error': 'Biometric ID is required'}, status=400)

        # Find employee by biometric ID
        try:
            employee = Employee.objects.get(biometric_id=biometric_id, active=True)
        except Employee.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Employee not found or not active'}, status=404)

        # Check if employee has biometric enabled
        if not employee.is_biometric_enabled():
            return JsonResponse({'success': False, 'error': 'Biometric authentication not enabled for this employee'}, status=403)

        # Get attendance record for today
        today = timezone.now().date()
        try:
            attendance = Attendance.objects.get(employee=employee, date=today)
        except Attendance.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'No attendance record found for today. Please check in first.'}, status=404)

        # Check if already checked out
        if attendance.check_out:
            return JsonResponse({
                'success': False,
                'error': 'Already checked out today',
                'check_out_time': attendance.check_out.strftime('%H:%M:%S') if attendance.check_out else None
            }, status=409)

        # Mark biometric check-out
        attendance.mark_biometric_check_out(device_id=device_id, confidence=confidence)

        return JsonResponse({
            'success': True,
            'message': f'Check-out successful for {employee.get_full_name()}',
            'employee': employee.get_full_name(),
            'check_out_time': attendance.check_out.strftime('%H:%M:%S'),
            'device': device_id
        })

    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@require_GET
def biometric_status(request, biometric_id):
    """
    Get attendance status for an employee by biometric ID
    """
    try:
        employee = Employee.objects.get(biometric_id=biometric_id, active=True)
    except Employee.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Employee not found'}, status=404)

    today = timezone.now().date()
    try:
        attendance = Attendance.objects.get(employee=employee, date=today)
        status = {
            'employee': employee.get_full_name(),
            'date': today.strftime('%Y-%m-%d'),
            'status': attendance.status,
            'check_in': attendance.check_in.strftime('%H:%M:%S') if attendance.check_in else None,
            'check_out': attendance.check_out.strftime('%H:%M:%S') if attendance.check_out else None,
            'biometric_check_in': attendance.biometric_check_in,
            'biometric_check_out': attendance.biometric_check_out,
            'check_in_device': attendance.check_in_device,
            'check_out_device': attendance.check_out_device
        }
    except Attendance.DoesNotExist:
        status = {
            'employee': employee.get_full_name(),
            'date': today.strftime('%Y-%m-%d'),
            'status': 'not_checked_in',
            'check_in': None,
            'check_out': None,
            'biometric_check_in': False,
            'biometric_check_out': False,
            'check_in_device': None,
            'check_out_device': None
        }

    return JsonResponse({'success': True, 'data': status})


def biometric_dashboard(request):
    """
    Web interface for biometric attendance management
    """
    from django.db.models import Count, Q
    from datetime import datetime

    today = timezone.now().date()

    # Get today's biometric attendance stats
    today_attendance = Attendance.objects.filter(date=today)

    biometric_check_ins = today_attendance.filter(biometric_check_in=True).count()
    biometric_check_outs = today_attendance.filter(biometric_check_out=True).count()
    total_present = today_attendance.filter(status='present').count()

    # Get employees with biometric enabled
    biometric_employees = Employee.objects.filter(biometric_registered=True, active=True)

    # Recent biometric activities
    recent_activities = Attendance.objects.filter(
        Q(biometric_check_in=True) | Q(biometric_check_out=True),
        date=today
    ).select_related('employee').order_by('-id')[:10]

    context = {
        'biometric_check_ins': biometric_check_ins,
        'biometric_check_outs': biometric_check_outs,
        'total_present': total_present,
        'biometric_employees': biometric_employees,
        'recent_activities': recent_activities,
        'today': today,
    }

    return render(request, 'yourapp/biometric_dashboard.html', context)