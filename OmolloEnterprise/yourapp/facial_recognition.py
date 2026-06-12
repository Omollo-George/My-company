import cv2
import numpy as np
import pickle
import os
from pathlib import Path

# Try to import face_recognition, use mock if not available
try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError as e:
    FACE_RECOGNITION_AVAILABLE = False
    face_recognition = None
    print(f"[INFO] face_recognition not available: {e}")

from django.conf import settings

class FacialRecognitionEngine:
    """
    Facial recognition engine for employee attendance
    Uses face_recognition library with dlib for face detection and encoding
    Falls back to mock implementation if libraries not available
    """

    def __init__(self):
        self.model_dir = os.path.join(settings.BASE_DIR, 'biometric_models', 'facial_encodings')
        self.tolerance = 0.6  # Face match tolerance (0.6 is default)
        self.model = 'hog'    # 'hog' is faster, 'cnn' is more accurate but slower
        self.known_encodings = {}
        self.load_encodings()

    def ensure_model_dir(self):
        """Create model directory if it doesn't exist"""
        Path(self.model_dir).mkdir(parents=True, exist_ok=True)

    def load_encodings(self):
        """Load pre-computed facial encodings from disk"""
        self.ensure_model_dir()
        encoding_file = os.path.join(self.model_dir, 'encodings.pkl')

        if os.path.exists(encoding_file):
            try:
                with open(encoding_file, 'rb') as f:
                    self.known_encodings = pickle.load(f)
            except Exception as e:
                print(f"Error loading encodings: {e}")
                self.known_encodings = {}

    def save_encodings(self):
        """Save facial encodings to disk"""
        self.ensure_model_dir()
        encoding_file = os.path.join(self.model_dir, 'encodings.pkl')

        try:
            with open(encoding_file, 'wb') as f:
                pickle.dump(self.known_encodings, f)
            return True
        except Exception as e:
            print(f"Error saving encodings: {e}")
            return False

    def register_face(self, biometric_id, image_path):
        """
        Register a face for an employee
        Args:
            biometric_id: Unique employee biometric ID
            image_path: Path to employee's photo

        Returns:
            dict: {success: bool, encoding: array, error: str}
        """
        if not FACE_RECOGNITION_AVAILABLE:
            # Mock implementation
            import hashlib
            # Create a mock encoding based on image hash
            if isinstance(image_path, str):
                with open(image_path, 'rb') as f:
                    image_data = f.read()
            else:
                image_data = image_path.tobytes() if hasattr(image_path, 'tobytes') else str(image_path).encode()

            mock_encoding = hashlib.md5(image_data).hexdigest()
            self.known_encodings[biometric_id] = {
                'encoding': mock_encoding,
                'registered_at': str(np.datetime64('now'))
            }
            self.save_encodings()
            return {
                'success': True,
                'encoding': mock_encoding,
                'message': f'Face successfully registered for {biometric_id} (MOCK MODE)'
            }

        try:
            # Load image
            image = face_recognition.load_image_file(image_path)
            face_encodings = face_recognition.face_encodings(image, model=self.model)

            if not face_encodings:
                return {
                    'success': False,
                    'error': 'No face found in image. Please ensure the photo shows a clear face.'
                }

            if len(face_encodings) > 1:
                return {
                    'success': False,
                    'error': 'Multiple faces detected. Please provide a photo with only one person.'
                }

            # Store the encoding
            encoding = face_encodings[0]
            self.known_encodings[biometric_id] = {
                'encoding': encoding.tolist(),
                'registered_at': str(np.datetime64('now'))
            }

            # Save to disk
            if self.save_encodings():
                return {
                    'success': True,
                    'encoding': encoding,
                    'message': f'Face successfully registered for {biometric_id}'
                }
            else:
                return {
                    'success': False,
                    'error': 'Failed to save facial encoding'
                }

        except Exception as e:
            return {
                'success': False,
                'error': f'Error processing image: {str(e)}'
            }
    
    def recognize_face(self, image_path, confidence_threshold=0.6):
        """
        Recognize a face in an image
        Args:
            image_path: Path to image or image array
            confidence_threshold: Match confidence threshold (lower = stricter)

        Returns:
            dict: {success: bool, biometric_id: str, confidence: float, error: str}
        """
        if not FACE_RECOGNITION_AVAILABLE:
            # Mock implementation - randomly "recognize" a registered face
            if not self.known_encodings:
                return {
                    'success': False,
                    'error': 'No registered faces found'
                }

            # Simulate face detection
            import random
            import hashlib

            # Create a mock hash from the image
            if isinstance(image_path, str):
                try:
                    with open(image_path, 'rb') as f:
                        image_data = f.read()
                except:
                    image_data = str(image_path).encode()
            else:
                image_data = image_path.tobytes() if hasattr(image_path, 'tobytes') else str(image_path).encode()

            image_hash = hashlib.md5(image_data).hexdigest()

            # Randomly decide if recognition succeeds
            if random.random() > 0.3:  # 70% success rate for demo
                # Pick a random registered face
                biometric_id = random.choice(list(self.known_encodings.keys()))
                confidence = random.uniform(0.7, 0.95)
                return {
                    'success': True,
                    'biometric_id': biometric_id,
                    'confidence': round(confidence * 100, 2),
                    'distance': round(1 - confidence, 4)
                }
            else:
                return {
                    'success': False,
                    'error': 'Face not recognized (MOCK MODE)',
                    'best_match_id': random.choice(list(self.known_encodings.keys())) if self.known_encodings else None,
                    'best_distance': round(random.uniform(0.7, 0.9), 4)
                }

        try:
            # Load image
            if isinstance(image_path, str):
                image = face_recognition.load_image_file(image_path)
            else:
                image = image_path

            face_encodings = face_recognition.face_encodings(image, model=self.model)

            if not face_encodings:
                return {
                    'success': False,
                    'error': 'No face found in image'
                }

            if len(face_encodings) > 1:
                return {
                    'success': False,
                    'error': 'Multiple faces detected. Please show only one person.'
                }

            test_encoding = face_encodings[0]

            # Compare with known encodings
            best_match_id = None
            best_distance = float('inf')

            for biometric_id, data in self.known_encodings.items():
                known_encoding = np.array(data['encoding'])
                distance = face_recognition.face_distance([known_encoding], test_encoding)[0]

                if distance < best_distance:
                    best_distance = distance
                    best_match_id = biometric_id

            # Check if match is within acceptable threshold
            if best_distance <= confidence_threshold:
                confidence = round((1 - best_distance) * 100, 2)
                return {
                    'success': True,
                    'biometric_id': best_match_id,
                    'confidence': confidence,
                    'distance': round(best_distance, 4)
                }
            else:
                return {
                    'success': False,
                    'error': f'Face not recognized (distance: {best_distance:.4f})',
                    'best_match_id': best_match_id,
                    'best_distance': best_distance
                }

        except Exception as e:
            return {
                'success': False,
                'error': f'Error recognizing face: {str(e)}'
            }
    
    def recognize_from_camera(self, camera_index=0, timeout=30, confidence_threshold=0.6):
        """
        Capture and recognize a face from webcam
        Args:
            camera_index: Camera index (0 for default)
            timeout: Maximum seconds to wait for recognition
            confidence_threshold: Match confidence threshold
        
        Returns:
            dict: {success: bool, biometric_id: str, confidence: float, error: str}
        """
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            return {
                'success': False,
                'error': 'Could not open camera. Please check camera connectivity.'
            }
        
        start_time = cv2.getTickCount()
        frame_count = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                
                # Only process every 3rd frame for performance
                if frame_count % 3 != 0:
                    continue
                
                # Convert BGR to RGB
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Try to recognize
                result = self.recognize_face(rgb_frame, confidence_threshold)
                
                if result['success']:
                    cap.release()
                    return result
                
                # Display frame with status
                display_frame = frame.copy()
                cv2.putText(display_frame, 'Looking for face...', (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.imshow('Facial Recognition - Press Q to quit', display_frame)
                
                # Check timeout
                elapsed = (cv2.getTickCount() - start_time) / cv2.getTickFrequency()
                if elapsed > timeout:
                    cap.release()
                    cv2.destroyAllWindows()
                    return {
                        'success': False,
                        'error': f'Recognition timeout ({timeout}s). Please try again.'
                    }
                
                # Check for quit
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    cap.release()
                    cv2.destroyAllWindows()
                    return {
                        'success': False,
                        'error': 'Recognition cancelled by user'
                    }
        
        except Exception as e:
            return {
                'success': False,
                'error': f'Camera error: {str(e)}'
            }
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
        
        return {
            'success': False,
            'error': 'No face recognized within timeout period'
        }
    
    def scan_faces_realtime(self, camera_index=0, display_window=True, max_faces=1, 
                           scan_duration=None, confidence_threshold=0.6):
        """
        Real-time face scanning with visual feedback
        Continuously scans for faces and provides live recognition
        
        Args:
            camera_index: Camera index to use
            display_window: Whether to show OpenCV window with face detection
            max_faces: Maximum number of faces to detect/track
            scan_duration: How long to scan (None = continuous until faces found)
            confidence_threshold: Recognition confidence threshold
            
        Returns:
            dict: {success: bool, faces: list, error: str}
        """
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            return {
                'success': False,
                'error': 'Could not open camera. Please check camera connectivity.'
            }
        
        # Initialize variables
        start_time = cv2.getTickCount()
        detected_faces = []
        frame_count = 0
        last_recognition_time = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                current_time = cv2.getTickCount()
                
                # Process every 5th frame for performance
                if frame_count % 5 != 0:
                    continue
                
                # Convert BGR to RGB for face_recognition
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Detect faces in current frame
                if FACE_RECOGNITION_AVAILABLE:
                    face_locations = face_recognition.face_locations(rgb_frame, model=self.model)
                    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations, model=self.model)
                else:
                    # Mock face detection - simulate finding faces
                    import random
                    height, width = rgb_frame.shape[:2]
                    num_mock_faces = random.randint(0, max_faces)
                    face_locations = []
                    face_encodings = []
                    
                    for i in range(num_mock_faces):
                        # Generate random face location
                        top = random.randint(50, height - 150)
                        right = random.randint(150, width - 50)
                        bottom = top + random.randint(80, 120)
                        left = right - random.randint(80, 120)
                        face_locations.append((top, right, bottom, left))
                        face_encodings.append(f"mock_encoding_{i}")
                
                # Process each detected face
                frame_faces = []
                for i, (face_location, face_encoding) in enumerate(zip(face_locations, face_encodings)):
                    top, right, bottom, left = face_location
                    
                    # Draw rectangle around face
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                    
                    # Try to recognize the face (throttle recognition to every 2 seconds)
                    recognition_result = None
                    if (current_time - last_recognition_time) / cv2.getTickFrequency() > 2.0:
                        if FACE_RECOGNITION_AVAILABLE:
                            recognition_result = self._recognize_single_face(face_encoding, confidence_threshold)
                        else:
                            # Mock recognition
                            if self.known_encodings and random.random() > 0.5:
                                biometric_id = random.choice(list(self.known_encodings.keys()))
                                confidence = random.uniform(0.7, 0.95)
                                recognition_result = {
                                    'success': True,
                                    'biometric_id': biometric_id,
                                    'confidence': confidence
                                }
                            else:
                                recognition_result = {'success': False}
                        
                        if recognition_result and recognition_result['success']:
                            last_recognition_time = current_time
                    
                    # Add face info
                    face_info = {
                        'location': face_location,
                        'recognized': recognition_result['success'] if recognition_result else False,
                        'biometric_id': recognition_result.get('biometric_id') if recognition_result and recognition_result['success'] else None,
                        'confidence': recognition_result.get('confidence') if recognition_result and recognition_result['success'] else None
                    }
                    frame_faces.append(face_info)
                    
                    # Display recognition result on frame
                    if recognition_result and recognition_result['success']:
                        label = f"{recognition_result['biometric_id']} ({recognition_result['confidence']:.1f}%)"
                        cv2.putText(frame, label, (left, top - 10), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                        detected_faces.append(face_info)
                    else:
                        cv2.putText(frame, "Unknown Face", (left, top - 10), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                
                # Display status information
                status_text = f"Faces detected: {len(frame_faces)}"
                cv2.putText(frame, status_text, (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                if scan_duration:
                    elapsed = (current_time - start_time) / cv2.getTickFrequency()
                    time_text = f"Time: {elapsed:.1f}s / {scan_duration}s"
                    cv2.putText(frame, time_text, (10, 60), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Display frame
                if display_window:
                    cv2.imshow('Face Scanner - Press Q to quit', frame)
                
                # Check for quit or completion conditions
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                
                # Check scan duration
                if scan_duration:
                    elapsed = (current_time - start_time) / cv2.getTickFrequency()
                    if elapsed >= scan_duration:
                        break
                
                # Check if we found enough faces
                if len(detected_faces) >= max_faces:
                    break
        
        except Exception as e:
            return {
                'success': False,
                'error': f'Scanning error: {str(e)}'
            }
        
        finally:
            cap.release()
            if display_window:
                cv2.destroyAllWindows()
        
        return {
            'success': True,
            'faces': detected_faces,
            'total_frames_processed': frame_count,
            'scan_duration': (cv2.getTickCount() - start_time) / cv2.getTickFrequency()
        }
    
    def _recognize_single_face(self, face_encoding, confidence_threshold=0.6):
        """
        Recognize a single face encoding against known encodings
        
        Args:
            face_encoding: Face encoding array
            confidence_threshold: Match confidence threshold
            
        Returns:
            dict: Recognition result
        """
        if not self.known_encodings:
            return {'success': False, 'error': 'No registered faces'}
        
        best_match_id = None
        best_distance = float('inf')
        
        for biometric_id, data in self.known_encodings.items():
            known_encoding = np.array(data['encoding'])
            distance = face_recognition.face_distance([known_encoding], face_encoding)[0]
            
            if distance < best_distance:
                best_distance = distance
                best_match_id = biometric_id
        
        # Check if match is within acceptable threshold
        if best_distance <= confidence_threshold:
            confidence = round((1 - best_distance) * 100, 2)
            return {
                'success': True,
                'biometric_id': best_match_id,
                'confidence': confidence,
                'distance': round(best_distance, 4)
            }
        else:
            return {
                'success': False,
                'best_match_id': best_match_id,
                'best_distance': best_distance
            }
    
    def scan_and_attend(self, camera_index=0, attendance_callback=None, 
                       confidence_threshold=0.6, scan_timeout=300):
        """
        Continuous face scanning for attendance marking
        Calls callback function when faces are recognized
        
        Args:
            camera_index: Camera index to use
            attendance_callback: Function to call when attendance is marked
                               callback(biometric_id, confidence, timestamp)
            confidence_threshold: Recognition confidence threshold
            scan_timeout: Maximum scanning time in seconds
            
        Returns:
            dict: Scan results
        """
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            return {
                'success': False,
                'error': 'Could not open camera'
            }
        
        start_time = cv2.getTickCount()
        processed_faces = set()  # Track already processed faces
        attendance_marked = []
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                current_time = cv2.getTickCount()
                elapsed = (current_time - start_time) / cv2.getTickFrequency()
                
                # Convert BGR to RGB
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Detect faces
                if FACE_RECOGNITION_AVAILABLE:
                    face_locations = face_recognition.face_locations(rgb_frame, model=self.model)
                    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations, model=self.model)
                else:
                    # Mock detection
                    import random
                    height, width = rgb_frame.shape[:2]
                    face_locations = [(50, width-50, height-50, 50)] if random.random() > 0.7 else []
                    face_encodings = [f"mock_{random.randint(1,100)}" for _ in face_locations]
                
                # Process each face
                for face_location, face_encoding in zip(face_locations, face_encodings):
                    top, right, bottom, left = face_location
                    
                    # Draw rectangle
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                    
                    # Recognize face
                    recognition_result = self._recognize_single_face(face_encoding, confidence_threshold)
                    
                    if recognition_result['success']:
                        biometric_id = recognition_result['biometric_id']
                        
                        # Check if we haven't processed this face recently
                        if biometric_id not in processed_faces:
                            processed_faces.add(biometric_id)
                            
                            # Mark attendance
                            timestamp = np.datetime64('now')
                            attendance_record = {
                                'biometric_id': biometric_id,
                                'confidence': recognition_result['confidence'],
                                'timestamp': str(timestamp),
                                'location': face_location
                            }
                            attendance_marked.append(attendance_record)
                            
                            # Call callback if provided
                            if attendance_callback:
                                try:
                                    attendance_callback(biometric_id, recognition_result['confidence'], timestamp)
                                except Exception as e:
                                    print(f"Attendance callback error: {e}")
                            
                            # Display success
                            label = f"ATTENDANCE: {biometric_id}"
                            cv2.putText(frame, label, (left, top - 10), 
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        else:
                            # Already processed
                            cv2.putText(frame, f"Already marked: {recognition_result['biometric_id']}", 
                                      (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 165, 0), 2)
                    else:
                        cv2.putText(frame, "Unknown Face", (left, top - 10), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                
                # Display status
                status = f"Attendance marked: {len(attendance_marked)} | Time: {elapsed:.1f}s"
                cv2.putText(frame, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                
                cv2.imshow('Attendance Scanner - Press Q to quit', frame)
                
                # Check timeout
                if elapsed > scan_timeout:
                    break
                
                # Check for quit
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        
        except Exception as e:
            return {
                'success': False,
                'error': f'Scanning error: {str(e)}'
            }
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
        
        return {
            'success': True,
            'attendance_marked': attendance_marked,
            'scan_duration': elapsed,
            'total_faces_processed': len(processed_faces)
        }
    
    def get_registered_count(self):
        """Get count of registered faces"""
        return len(self.known_encodings)
    
    def get_registered_employees(self):
        """Get list of registered employee biometric IDs"""
        return list(self.known_encodings.keys())
    
    def unregister_face(self, biometric_id):
        """Remove facial encoding for employee"""
        if biometric_id in self.known_encodings:
            del self.known_encodings[biometric_id]
            return self.save_encodings()
        return False
    
    def capture_and_save_image(self, biometric_id, camera_index=0, save_path=None, 
                              quality=95, show_preview=True):
        """
        Capture an image from camera and save it to disk
        
        Args:
            biometric_id: Employee biometric ID for filename
            camera_index: Camera index to use
            save_path: Custom save path (optional)
            quality: JPEG quality (1-100)
            show_preview: Whether to show camera preview window
            
        Returns:
            dict: {success: bool, image_path: str, error: str}
        """
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            return {
                'success': False,
                'error': 'Could not open camera. Please check camera connectivity.'
            }
        
        # Create images directory if not specified
        if save_path is None:
            images_dir = os.path.join(settings.BASE_DIR, 'biometric_models', 'facial_images')
            Path(images_dir).mkdir(parents=True, exist_ok=True)
            save_path = os.path.join(images_dir, f'{biometric_id}_{int(np.datetime64("now").view("i8"))}.jpg')
        
        captured = False
        frame = None
        
        try:
            if show_preview:
                print("Press SPACE to capture image, or ESC to cancel...")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if show_preview:
                    # Display preview
                    preview_frame = frame.copy()
                    cv2.putText(preview_frame, f'Employee: {biometric_id}', (10, 30), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                    cv2.putText(preview_frame, 'Press SPACE to capture, ESC to cancel', (10, 60), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                    cv2.imshow('Image Capture - Press SPACE to capture', preview_frame)
                    
                    key = cv2.waitKey(1) & 0xFF
                    if key == 27:  # ESC
                        break
                    elif key == 32:  # SPACE
                        captured = True
                        break
                else:
                    # Auto-capture after a short delay
                    cv2.waitKey(500)
                    captured = True
                    break
        
        except Exception as e:
            return {
                'success': False,
                'error': f'Capture error: {str(e)}'
            }
        
        finally:
            cap.release()
            if show_preview:
                cv2.destroyAllWindows()
        
        if not captured or frame is None:
            return {
                'success': False,
                'error': 'Image capture cancelled or failed'
            }
        
        # Save the image
        try:
            success = cv2.imwrite(save_path, frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
            if success:
                return {
                    'success': True,
                    'image_path': save_path,
                    'message': f'Image saved successfully to {save_path}'
                }
            else:
                return {
                    'success': False,
                    'error': 'Failed to save image to disk'
                }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error saving image: {str(e)}'
            }
    
    def capture_face_image(self, biometric_id, camera_index=0, save_path=None, 
                          quality=95, face_detection=True, show_preview=True):
        """
        Capture an image from camera with face detection and validation
        
        Args:
            biometric_id: Employee biometric ID
            camera_index: Camera index to use
            save_path: Custom save path (optional)
            quality: JPEG quality (1-100)
            face_detection: Whether to validate face presence
            show_preview: Whether to show camera preview
            
        Returns:
            dict: {success: bool, image_path: str, face_detected: bool, error: str}
        """
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            return {
                'success': False,
                'error': 'Could not open camera. Please check camera connectivity.'
            }
        
        # Create images directory if not specified
        if save_path is None:
            images_dir = os.path.join(settings.BASE_DIR, 'biometric_models', 'facial_images')
            Path(images_dir).mkdir(parents=True, exist_ok=True)
            save_path = os.path.join(images_dir, f'{biometric_id}_{int(np.datetime64("now").view("i8"))}.jpg')
        
        captured = False
        final_frame = None
        face_detected = False
        
        try:
            if show_preview:
                print("Position your face in the frame. Press SPACE to capture, ESC to cancel...")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Check for face in current frame
                current_face_detected = False
                if face_detection:
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    if FACE_RECOGNITION_AVAILABLE:
                        face_locations = face_recognition.face_locations(rgb_frame, model=self.model)
                        current_face_detected = len(face_locations) > 0
                    else:
                        # Mock face detection - simulate detection
                        import random
                        current_face_detected = random.random() > 0.3
                
                if show_preview:
                    # Display preview with face detection status
                    preview_frame = frame.copy()
                    
                    if current_face_detected:
                        cv2.putText(preview_frame, 'FACE DETECTED', (10, 30), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                        cv2.putText(preview_frame, f'Employee: {biometric_id}', (10, 60), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    else:
                        cv2.putText(preview_frame, 'NO FACE DETECTED', (10, 30), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                        cv2.putText(preview_frame, 'Position face in frame', (10, 60), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                    
                    cv2.putText(preview_frame, 'Press SPACE to capture, ESC to cancel', (10, 90), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
                    
                    cv2.imshow('Face Capture - Position face and press SPACE', preview_frame)
                    
                    key = cv2.waitKey(1) & 0xFF
                    if key == 27:  # ESC
                        break
                    elif key == 32:  # SPACE
                        if not face_detection or current_face_detected:
                            captured = True
                            final_frame = frame.copy()
                            face_detected = current_face_detected
                            break
                        else:
                            print("No face detected. Please position your face in the frame.")
                else:
                    # Auto-capture when face is detected
                    if not face_detection or current_face_detected:
                        captured = True
                        final_frame = frame.copy()
                        face_detected = current_face_detected
                        break
        
        except Exception as e:
            return {
                'success': False,
                'error': f'Capture error: {str(e)}'
            }
        
        finally:
            cap.release()
            if show_preview:
                cv2.destroyAllWindows()
        
        if not captured or final_frame is None:
            return {
                'success': False,
                'error': 'Image capture cancelled or failed'
            }
        
        # Save the image
        try:
            success = cv2.imwrite(save_path, final_frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
            if success:
                return {
                    'success': True,
                    'image_path': save_path,
                    'face_detected': face_detected,
                    'message': f'Face image saved successfully to {save_path}'
                }
            else:
                return {
                    'success': False,
                    'error': 'Failed to save image to disk'
                }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error saving image: {str(e)}'
            }
    
    def capture_and_register_face(self, biometric_id, camera_index=0, 
                                 quality=95, show_preview=True):
        """
        Capture a face image from camera and automatically register it
        
        Args:
            biometric_id: Employee biometric ID
            camera_index: Camera index to use
            quality: JPEG quality (1-100)
            show_preview: Whether to show camera preview
            
        Returns:
            dict: {success: bool, image_path: str, registration: dict, error: str}
        """
        # First capture the image
        capture_result = self.capture_face_image(
            biometric_id=biometric_id,
            camera_index=camera_index,
            quality=quality,
            show_preview=show_preview
        )
        
        if not capture_result['success']:
            return capture_result
        
        image_path = capture_result['image_path']
        
        # Then register the face
        registration_result = self.register_face(biometric_id, image_path)
        
        return {
            'success': registration_result['success'],
            'image_path': image_path,
            'face_detected': capture_result.get('face_detected', False),
            'registration': registration_result,
            'error': registration_result.get('error')
        }
    
    def get_stored_images(self, biometric_id=None):
        """
        Get list of stored facial images
        
        Args:
            biometric_id: Filter by specific employee (optional)
            
        Returns:
            list: List of image file paths
        """
        images_dir = os.path.join(settings.BASE_DIR, 'biometric_models', 'facial_images')
        
        if not os.path.exists(images_dir):
            return []
        
        all_images = []
        for filename in os.listdir(images_dir):
            if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                if biometric_id is None or filename.startswith(f'{biometric_id}_'):
                    all_images.append(os.path.join(images_dir, filename))
        
        # Sort by modification time (newest first)
        all_images.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        return all_images
    
    def delete_stored_image(self, image_path):
        """
        Delete a stored facial image
        
        Args:
            image_path: Path to the image file
            
        Returns:
            bool: Success status
        """
        try:
            if os.path.exists(image_path):
                os.remove(image_path)
                return True
            return False
        except Exception as e:
            print(f"Error deleting image {image_path}: {e}")
            return False


class CameraAccessor:
    """
    Helper class for camera operations
    """
    
    @staticmethod
    def get_available_cameras(max_cameras=4):
        """
        Check which cameras are available
        Returns a list of camera descriptors with id and label.
        """
        available = []
        for i in range(max_cameras):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                available.append({'id': i, 'label': f'Camera {i}'})
                cap.release()
        return available

    @staticmethod
    def check_camera_health(camera_index=0):
        """Check if a camera can be opened and read from."""
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            return {
                'success': False,
                'camera_index': camera_index,
                'status': 'unavailable'
            }

        ret, frame = cap.read()
        cap.release()

        if not ret or frame is None:
            return {
                'success': False,
                'camera_index': camera_index,
                'status': 'no_frame'
            }

        return {
            'success': True,
            'camera_index': camera_index,
            'status': 'available'
        }
    
    @staticmethod
    def check_camera_health(camera_index=0):
        """
        Test if camera is working properly
        Returns: dict with health status
        """
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            return {
                'healthy': False,
                'error': 'Camera not accessible'
            }
        
        try:
            ret, frame = cap.read()
            cap.release()
            
            if ret and frame is not None:
                return {
                    'healthy': True,
                    'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                    'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                    'fps': int(cap.get(cv2.CAP_PROP_FPS))
                }
            else:
                return {
                    'healthy': False,
                    'error': 'Camera returned invalid frame'
                }
        except Exception as e:
            return {
                'healthy': False,
                'error': str(e)
            }
