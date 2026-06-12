# Biometric Attendance System - Integration Guide

## Overview
The OmolloEnterprise system now includes a complete biometric attendance system that allows employees to mark in/out using fingerprint and facial recognition.

## Features

### 1. **Employee Biometric Registration**
- Each employee can be assigned a unique `biometric_id`
- Support for fingerprint templates and facial recognition templates
- `biometric_registered` flag to enable/disable biometric features
- Track confidence scores for biometric matches

### 2. **Attendance Tracking**
- Automatic attendance record creation with biometric check-in
- Track check-in and check-out times with device information
- Confidence scores for biometric authentication
- Support for "late" status in addition to present/absent/leave

### 3. **REST API Endpoints**

#### Check-In Endpoint
```http
POST /api/biometric/check-in/
Content-Type: application/json

{
    "biometric_id": "EMP001",
    "device_id": "FP_DEVICE_01",
    "confidence": 99.2
}

Response:
{
    "success": true,
    "message": "Check-in successful for Jane Smith",
    "employee": "Jane Smith",
    "check_in_time": "18:29:17",
    "device": "FP_DEVICE_01"
}
```

#### Check-Out Endpoint
```http
POST /api/biometric/check-out/
Content-Type: application/json

{
    "biometric_id": "EMP001",
    "device_id": "FP_DEVICE_01",
    "confidence": 98.5
}

Response:
{
    "success": true,
    "message": "Check-out successful for Jane Smith",
    "employee": "Jane Smith",
    "check_out_time": "18:29:23",
    "device": "FP_DEVICE_01"
}
```

#### Status Endpoint
```http
GET /api/biometric/status/<biometric_id>/

Response:
{
    "success": true,
    "data": {
        "employee": "Jane Smith",
        "date": "2026-04-06",
        "status": "present",
        "check_in": "18:29:17",
        "check_out": "18:29:23",
        "biometric_check_in": true,
        "biometric_check_out": true,
        "check_in_device": "FP_DEVICE_01",
        "check_out_device": "FP_DEVICE_01"
    }
}
```

### 4. **Biometric Dashboard**
- Web interface at `/biometric/dashboard/`
- Real-time statistics:
  - Biometric check-ins today
  - Biometric check-outs today
  - Employees with biometric enabled
  - Total present count
- Recent activities log with device information
- List of biometric-enabled employees by authentication type

## Database Schema

### Employee Model Extensions
```python
biometric_id: CharField(unique=True)           # Unique identifier for biometric devices
fingerprint_template: TextField()              # Fingerprint template data
facial_template: TextField()                   # Facial recognition template data
biometric_registered: BooleanField()           # Enable/disable biometric features
```

### Attendance Model Extensions
```python
biometric_check_in: BooleanField()            # Whether check-in was via biometrics
biometric_check_out: BooleanField()           # Whether check-out was via biometrics
check_in_device: CharField()                  # Device ID used for check-in
check_out_device: CharField()                 # Device ID used for check-out
biometric_confidence: DecimalField()          # Match confidence score
status: CharField()                           # Added 'late' option
```

## Integration Steps

### 1. **Register Employee with Biometrics**
Via web form:
1. Go to "Add Employee" page
2. Fill in basic employee details
3. Enter a unique "Biometric ID" (e.g., "EMP001")
4. Check "Biometric Registered" checkbox
5. Save the employee record

### 2. **Connect Biometric Device**
Your biometric device (fingerprint reader, facial scanner, etc.) should:
1. Capture employee biometric data
2. Send POST request to `/api/biometric/check-in/` with:
   - Unique biometric_id matching the employee record
   - Device ID to track which device was used
   - Confidence score (0-100) for the match

### 3. **Monitor Attendance**
- View live dashboard at `/biometric/dashboard/`
- Check API for current attendance status
- Review attendance records in `/attendance/` list

## Error Handling

The API includes comprehensive error handling:

```json
{
    "success": false,
    "error": "Employee not found or not active"
}
```

Common errors:
- `"Biometric ID is required"` - Missing biometric_id in request
- `"Employee not found or not active"` - Employee doesn't exist or inactive
- `"Biometric authentication not enabled"` - Employee has no biometrics setup
- `"Already checked in today"` - Employee already has check-in record
- `"No attendance record found"` - Must check-in before check-out
- `"Invalid JSON data"` - Request body is not valid JSON

## Device Integration Example

### Python Integration
```python
import requests
import json

def send_biometric_check_in(biometric_id, device_id, confidence):
    url = "http://yourserver.com/api/biometric/check-in/"
    payload = {
        "biometric_id": biometric_id,
        "device_id": device_id,
        "confidence": confidence
    }
    
    response = requests.post(url, json=payload)
    return response.json()

# Usage
result = send_biometric_check_in("EMP001", "FP_DEVICE_01", 99.2)
if result["success"]:
    print(f"Check-in successful: {result['message']}")
else:
    print(f"Error: {result['error']}")
```

### cURL Integration
```bash
# Check-in
curl -X POST http://localhost:8000/api/biometric/check-in/ \
  -H "Content-Type: application/json" \
  -d '{
    "biometric_id": "EMP001",
    "device_id": "FP_DEVICE_01",
    "confidence": 99.2
  }'

# Check status
curl http://localhost:8000/api/biometric/status/EMP001/

# Check-out
curl -X POST http://localhost:8000/api/biometric/check-out/ \
  -H "Content-Type: application/json" \
  -d '{
    "biometric_id": "EMP001",
    "device_id": "FP_DEVICE_01",
    "confidence": 98.5
  }'
```

## Security Considerations

1. **API Access**: The biometric APIs are currently open (csrf_exempt for device compatibility)
   - Consider adding API key authentication for production
   - Implement rate limiting to prevent abuse
   - Use HTTPS only in production

2. **Biometric Data**: 
   - Store template data securely (encrypted at rest)
   - Never store raw biometric samples, only templates
   - Implement access controls for biometric records

3. **Attendance Records**:
   - Audit trails for all modifications
   - Employee verification for their own records
   - Manager approval workflows for time adjustments

## Future Enhancements

- [ ] Support for iris recognition
- [ ] Multi-modal biometric fusion (fingerprint + facial)
- [ ] Liveness detection for anti-spoofing
- [ ] Geolocation tracking with check-in/out
- [ ] Integration with payroll systems
- [ ] Mobile app for on-the-go biometric scanning
- [ ] Compliance reporting (GDPR, CCPA, etc.)
- [ ] Blockchain-based audit trails

## Testing

The system includes test data with employee "Jane Smith" (ID: EMP001) registered with biometrics.

### Quick Test
```bash
# 1. Check biometric dashboard
http://localhost:8000/biometric/dashboard/

# 2. Test check-in API
curl -X POST http://localhost:8000/api/biometric/check-in/ \
  -H "Content-Type: application/json" \
  -d '{"biometric_id": "EMP001", "device_id": "TEST_DEVICE", "confidence": 99}'

# 3. Verify status
curl http://localhost:8000/api/biometric/status/EMP001/

# 4. Test check-out
curl -X POST http://localhost:8000/api/biometric/check-out/ \
  -H "Content-Type: application/json" \
  -d '{"biometric_id": "EMP001", "device_id": "TEST_DEVICE", "confidence": 98}'
```

## Support

For issues or questions about the biometric system, refer to:
- Biometric views: `yourapp/biometric_views.py`
- Templates: `yourapp/templates/yourapp/biometric_dashboard.html`
- Models: Extended `Employee` and `Attendance` models
- URLs: `/api/biometric/*` and `/biometric/dashboard/`
