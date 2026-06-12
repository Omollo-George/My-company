from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.db.models import Q
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import json
import base64
import io

# Try to import facial recognition dependencies
try:
    from PIL import Image
    import cv2
    import numpy as np
    FACIAL_RECOGNITION_AVAILABLE = True
except ImportError as e:
    print(f"Facial recognition import failed: {e}")
    FACIAL_RECOGNITION_AVAILABLE = False
    Image = None
    np = None

from .models import Employee, Attendance

if FACIAL_RECOGNITION_AVAILABLE:
    from .facial_recognition import FacialRecognitionEngine, CameraAccessor
    facial_engine = FacialRecognitionEngine()
else:
    FacialRecognitionEngine = None
    CameraAccessor = None
    facial_engine = None


@csrf_exempt
@require_POST
def facial_register(request):
    """
    Register employee facial data
    Expects either:
    - File upload: multipart/form-data with 'image' and 'biometric_id'
    - Base64 image: JSON with 'image_base64' and 'biometric_id'
    """
    if not FACIAL_RECOGNITION_AVAILABLE:
        return JsonResponse({
            'success': False,
            'error': 'Facial recognition dependencies not installed. Please install face_recognition, opencv-python, and Pillow.'
        }, status=503)

    try:
        biometric_id = request.POST.get('biometric_id') or \
                      json.loads(request.body).get('biometric_id')

        if not biometric_id:
            return JsonResponse({
                'success': False,
                'error': 'biometric_id is required'
            }, status=400)

        # Check if employee exists
        try:
            employee = Employee.objects.get(biometric_id=biometric_id)
        except Employee.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Employee not found'
            }, status=404)
        
        # Process image from file upload
        if request.FILES and 'image' in request.FILES:
            image_file = request.FILES['image']
            image = Image.open(image_file)
            image_array = np.array(image)
        else:
            # Support JSON payloads with image_base64
            payload = json.loads(request.body) if request.body else {}
            image_data = payload.get('image_base64') or payload.get('image')
            if not image_data:
                image_data = request.POST.get('image_base64')

            if not image_data:
                return JsonResponse({
                    'success': False,
                    'error': 'No image provided. Send "image" file or "image_base64"'
                }, status=400)

            try:
                image_bytes = base64.b64decode(image_data)
                image = Image.open(io.BytesIO(image_bytes))
                image_array = np.array(image)
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': f'Invalid base64 image: {str(e)}'
                }, status=400)
        
        # Register face
        result = facial_engine.register_face(biometric_id, image_array)
        
        if result['success']:
            # Update employee model
            employee.facial_template = biometric_id  # Mark as registered
            employee.biometric_registered = True
            employee.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Facial data registered for {employee.get_full_name()}',
                'employee': employee.get_full_name()
            })
        else:
            return JsonResponse({
                'success': False,
                'error': result.get('error', 'Unknown error')
            }, status=400)
    
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Server error: {str(e)}'
        }, status=500)


@csrf_exempt
@require_POST
def facial_recognize(request):
    """
    Recognize face and mark attendance
    Expects base64 image and optional confidence threshold
    """
    if not FACIAL_RECOGNITION_AVAILABLE:
        return JsonResponse({
            'success': False,
            'error': 'Facial recognition dependencies not installed. Please install face_recognition, opencv-python, and Pillow.'
        }, status=503)

    try:
        # Support multipart form data and JSON payloads
        if request.FILES and 'image' in request.FILES:
            image_file = request.FILES['image']
            image = Image.open(image_file)
            image_array = np.array(image)
            confidence_threshold = float(request.POST.get('confidence_threshold', 0.6))
        else:
            data = json.loads(request.body) if isinstance(request.body, bytes) else request.POST
            image_base64 = data.get('image_base64') or data.get('image')
            if not image_base64:
                return JsonResponse({
                    'success': False,
                    'error': 'image_base64 or image file is required'
                }, status=400)

            confidence_threshold = float(data.get('confidence_threshold', 0.6))

            # Decode image
            try:
                image_bytes = base64.b64decode(image_base64)
                image = Image.open(io.BytesIO(image_bytes))
                image_array = np.array(image)
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': f'Invalid image format: {str(e)}'
                }, status=400)
        
        # Recognize face
        result = facial_engine.recognize_face(image_array, confidence_threshold)
        
        if not result['success']:
            return JsonResponse({
                'success': False,
                'error': result.get('error', 'Face not recognized'),
                'best_match': result.get('best_match_id')
            }, status=401)
        
        # Get employee
        try:
            employee = Employee.objects.get(
                biometric_id=result['biometric_id'],
                active=True
            )
        except Employee.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Employee not found or inactive'
            }, status=404)
        
        # Mark attendance
        today = timezone.now().date()
        attendance, created = Attendance.objects.get_or_create(
            employee=employee,
            date=today,
            defaults={'status': 'present'}
        )
        
        # Check if already checked in
        if not created and attendance.check_in:
            if not attendance.check_out:
                # Mark check-out
                attendance.mark_biometric_check_out(
                    device_id='FACIAL_RECOGNITION',
                    confidence=result['confidence']
                )
                return JsonResponse({
                    'success': True,
                    'message': f'Check-out successful for {employee.get_full_name()}',
                    'employee': employee.get_full_name(),
                    'action': 'check_out',
                    'time': attendance.check_out.strftime('%H:%M:%S'),
                    'confidence': result['confidence']
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Already checked out today'
                }, status=409)
        else:
            # Mark check-in
            attendance.mark_biometric_check_in(
                device_id='FACIAL_RECOGNITION',
                confidence=result['confidence']
            )
            return JsonResponse({
                'success': True,
                'message': f'Check-in successful for {employee.get_full_name()}',
                'employee': employee.get_full_name(),
                'action': 'check_in',
                'time': attendance.check_in.strftime('%H:%M:%S'),
                'confidence': result['confidence']
            })
    
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Server error: {str(e)}'
        }, status=500)


@require_GET
def facial_camera_health(request):
    """Check camera health status"""
    if not FACIAL_RECOGNITION_AVAILABLE:
        return JsonResponse({
            'success': False,
            'error': 'Facial recognition dependencies not installed.'
        }, status=503)

    camera_index = int(request.GET.get('camera_index', 0))
    health = CameraAccessor.check_camera_health(camera_index)
    return JsonResponse(health)


@require_GET
def facial_available_cameras(request):
    """Get list of available cameras"""
    if not FACIAL_RECOGNITION_AVAILABLE:
        return JsonResponse({
            'success': False,
            'available_cameras': [],
            'count': 0,
            'error': 'Facial recognition dependencies not installed.'
        }, status=503)

    cameras = CameraAccessor.get_available_cameras()
    return JsonResponse({
        'success': True,
        'available_cameras': cameras,
        'count': len(cameras)
    })


@require_GET
def facial_registered_count(request):
    """Get count of registered faces"""
    if not FACIAL_RECOGNITION_AVAILABLE:
        return JsonResponse({
            'success': False,
            'registered_count': 0,
            'registered_employees': [],
            'error': 'Facial recognition dependencies not installed.'
        }, status=503)

    count = facial_engine.get_registered_count()
    employees = facial_engine.get_registered_employees()
    return JsonResponse({
        'success': True,
        'registered_count': count,
        'registered_employees': employees
    })


def facial_attendance_interface(request):
    """
    Web interface for facial recognition attendance
    Interactive page for live camera feed and face recognition
    """
    if FACIAL_RECOGNITION_AVAILABLE:
        cameras = CameraAccessor.get_available_cameras()
        registered_count = facial_engine.get_registered_count()
    else:
        cameras = []
        registered_count = 0

    today = timezone.now().date()
    facial_check_ins = Attendance.objects.filter(
        date=today,
        check_in_device='FACIAL_RECOGNITION'
    ).count()
    facial_check_outs = Attendance.objects.filter(
        date=today,
        check_out_device='FACIAL_RECOGNITION'
    ).count()
    recent_activities = Attendance.objects.filter(
        date=today
    ).filter(
        Q(check_in_device='FACIAL_RECOGNITION') | Q(check_out_device='FACIAL_RECOGNITION')
    ).order_by('-id')[:10]

    context = {
        'registered_faces': registered_count,
        'available_cameras': len(cameras),
        'default_camera': 0,
        'confidence_threshold': 0.6,
        'facial_recognition_available': FACIAL_RECOGNITION_AVAILABLE,
        'facial_check_ins': facial_check_ins,
        'facial_check_outs': facial_check_outs,
        'recent_activities': recent_activities
    }
    
    return render(request, 'yourapp/facial_attendance.html', context)


def facial_registration_interface(request):
    """
    Web interface for facial registration
    Interactive page for capturing and registering employee faces
    """
    if not FACIAL_RECOGNITION_AVAILABLE:
        return render(request, 'yourapp/facial_registration.html', {
            'facial_recognition_available': False,
            'error_message': 'Facial recognition dependencies not installed. Please install face_recognition, opencv-python, and Pillow.'
        })

    # Get employees who don't have facial data registered
    employees_without_faces = Employee.objects.filter(
        Q(facial_template__isnull=True) | Q(facial_template='')
    ).filter(active=True)

    # Get employees who have facial data
    employees_with_faces = Employee.objects.exclude(
        Q(facial_template__isnull=True) | Q(facial_template='')
    ).filter(active=True)

    cameras = CameraAccessor.get_available_cameras()
    registered_count = facial_engine.get_registered_count()

    context = {
        'employees_without_faces': employees_without_faces,
        'employees_with_faces': employees_with_faces,
        'available_cameras': cameras,
        'default_camera': 0,
        'registered_count': registered_count,
        'facial_recognition_available': True,
        'capture_quality': 95,
        'face_detection_enabled': True
    }

    return render(request, 'yourapp/facial_registration.html', context)


@csrf_exempt
@require_POST
def facial_capture_and_register(request):
    """
    Capture face image from camera and register it
    Expects JSON payload with biometric_id and camera_index
    """
    if not FACIAL_RECOGNITION_AVAILABLE:
        return JsonResponse({
            'success': False,
            'error': 'Facial recognition dependencies not installed.'
        }, status=503)

    try:
        data = json.loads(request.body)
        biometric_id = data.get('biometric_id')
        camera_index = int(data.get('camera_index', 0))
        quality = int(data.get('quality', 95))

        if not biometric_id:
            return JsonResponse({
                'success': False,
                'error': 'biometric_id is required'
            }, status=400)

        # Check if employee exists
        try:
            employee = Employee.objects.get(biometric_id=biometric_id, active=True)
        except Employee.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Employee not found or not active'
            }, status=404)

        # Capture and register face
        result = facial_engine.capture_and_register_face(
            biometric_id=biometric_id,
            camera_index=camera_index,
            quality=quality,
            show_preview=False  # No preview for API calls
        )

        if result['success']:
            # Update employee model
            employee.facial_template = biometric_id
            employee.biometric_registered = True
            employee.save()

            return JsonResponse({
                'success': True,
                'message': f'Face successfully registered for {employee.get_full_name()}',
                'employee': employee.get_full_name(),
                'image_path': result.get('image_path'),
                'face_detected': result.get('face_detected', False)
            })
        else:
            return JsonResponse({
                'success': False,
                'error': result.get('registration', {}).get('error', 'Registration failed')
            }, status=400)

    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON format'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Server error: {str(e)}'
        }, status=500)


@require_GET
def facial_registration_status(request, biometric_id):
    """
    Get registration status for a specific employee
    """
    try:
        employee = Employee.objects.get(biometric_id=biometric_id, active=True)

        is_registered = bool(employee.facial_template and employee.biometric_registered)
        stored_images = facial_engine.get_stored_images(biometric_id) if FACIAL_RECOGNITION_AVAILABLE else []

        return JsonResponse({
            'success': True,
            'biometric_id': biometric_id,
            'employee_name': employee.get_full_name(),
            'is_registered': is_registered,
            'stored_images_count': len(stored_images),
            'stored_images': [os.path.basename(img) for img in stored_images[:5]]  # Last 5 images
        })

    except Employee.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Employee not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Server error: {str(e)}'
        }, status=500)
