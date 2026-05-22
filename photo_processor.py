"""
Passport Photo Processor - Core Image Processing Module

This module handles all image processing operations:
- Auto-rotation using EXIF metadata
- OpenCV-based Smart Auto-Crop (Face Detection)
- Background removal using rembg (trained human segmentation model)
- Blue background addition
- Resizing to passport dimensions (35x45mm at 300 DPI)
- DPI management for printing
"""

import io
from pathlib import Path
import sys
import warnings
from PIL import Image, ImageOps
from rembg import remove, new_session


def get_resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = Path(__file__).parent
        
    return str(Path(base_path) / relative_path)


class PassportPhotoProcessor:
    """
    Process photos for passport printing.
    
    Standard dimensions for Indian passport:
    - Size: 35mm × 45mm
    - Resolution: 300 DPI
    - Pixels: 413 × 531 (calculated: mm * DPI / 25.4)
    """
    
    # Passport photo dimensions
    PASSPORT_WIDTH_MM = 35
    PASSPORT_HEIGHT_MM = 45
    DPI = 300
    
    # Calculate pixel dimensions
    PASSPORT_WIDTH_PX = int((PASSPORT_WIDTH_MM * DPI) / 25.4)  # 413px
    PASSPORT_HEIGHT_PX = int((PASSPORT_HEIGHT_MM * DPI) / 25.4)  # 531px
    
    # Standard passport photo blue
    BLUE_BG = (200, 220, 245)  # Light Blue by default
    
    def __init__(self):
        """Initialize the processor."""
        self.original_image = None
        self.processed_image = None
        self.session = None
        self.face_detected_in_last_run = False
        
        # Pre-initialize specialized human segmentation model session
        try:
            self.session = new_session("u2net_human_seg")
        except Exception as e:
            print(f"Could not load specialized human model: {str(e)}. Falling back to default.")
            self.session = None
        
    def load_image(self, image_path):
        """
        Load an image from file path and handle EXIF auto-rotation.
        """
        try:
            img = Image.open(image_path)
            img = ImageOps.exif_transpose(img)
            
            if img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGB')
            
            self.original_image = img
            
            if img.width < 400 or img.height < 500:
                warnings.warn(
                    f"Warning: Input image is small ({img.width}x{img.height}px)."
                )
                
            return self.original_image
        except FileNotFoundError:
            raise FileNotFoundError(f"Image file not found: {image_path}")
        except Exception as e:
            raise Exception(f"Error loading image: {str(e)}")
            
    def crop_face(self, image):
        """
        Detect face and crop photo to passport specifications (focus on face & shoulders).
        """
        self.face_detected_in_last_run = False
        try:
            import cv2
            import numpy as np
            
            # Load Haar Cascade face classifier using robust resource paths
            cascade_file = "haarcascade_frontalface_default.xml"
            cascade_path = get_resource_path(cascade_file)
            
            # Fallback to standard cv2 package path if local file not found
            if not Path(cascade_path).exists():
                cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                
            face_cascade = cv2.CascadeClassifier(cascade_path)
            
            if face_cascade.empty():
                print("Face Cascade classifier failed to load.")
                return image
                
            # Convert PIL image to BGR numpy array
            np_img = np.array(image)
            if len(np_img.shape) == 3:
                if np_img.shape[2] == 4:
                    bgr = cv2.cvtColor(np_img, cv2.COLOR_RGBA2BGR)
                else:
                    bgr = cv2.cvtColor(np_img, cv2.COLOR_RGB2BGR)
            else:
                bgr = cv2.cvtColor(np_img, cv2.COLOR_GRAY2BGR)
                
            # Detect faces (using minSize=(30, 30) to catch smaller/far away faces in full shots)
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
            )
            
            if len(faces) == 0:
                print("No faces detected in the image.")
                return image
                
            # Pick the largest face (the primary subject)
            faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
            x, y, w, h = faces[0]
            self.face_detected_in_last_run = True
            
            # Math to calculate ideal passport crop box:
            # Face height should be ~50% of the photo height
            # Aspect ratio must match 35:45 (0.777)
            cx = x + w // 2
            cy = y + h // 2
            
            # Passport photo composition:
            crop_h = int(h / 0.48)  # Face takes up ~48% of vertical space
            crop_w = int(crop_h * (self.PASSPORT_WIDTH_PX / self.PASSPORT_HEIGHT_PX))
            
            # Center crop horizontally, offset vertically to leave space for hair/crown
            crop_x = cx - crop_w // 2
            crop_y = y - int(h * 0.45)  # Leave elegant space above head
            
            # Boundary checks and clamping
            if crop_x < 0:
                crop_x = 0
            if crop_y < 0:
                crop_y = 0
            
            # Ensure crop box doesn't go beyond right/bottom
            if crop_x + crop_w > image.width:
                crop_x = max(0, image.width - crop_w)
            if crop_y + crop_h > image.height:
                crop_y = max(0, image.height - crop_h)
                
            # Recalculate if it still exceeds
            crop_w = min(crop_w, image.width - crop_x)
            crop_h = min(crop_h, image.height - crop_y)
            
            # Keep perfect passport aspect ratio
            target_aspect = self.PASSPORT_WIDTH_PX / self.PASSPORT_HEIGHT_PX
            current_aspect = crop_w / crop_h
            
            if current_aspect > target_aspect:
                crop_w = int(crop_h * target_aspect)
            else:
                crop_h = int(crop_w / target_aspect)
                
            # Perform crop using PIL
            cropped = image.crop((crop_x, crop_y, crop_x + crop_w, crop_y + crop_h))
            print(f"Face successfully cropped at: X={crop_x}, Y={crop_y}, W={crop_w}, H={crop_h}")
            return cropped
            
        except Exception as e:
            print(f"Face auto-crop failed: {str(e)}")
            return image
    
    def remove_background(self, image=None):
        """
        Remove background from image using rembg AI model.
        """
        if image is None:
            image = self.original_image
        
        if image is None:
            raise ValueError("No image loaded. Call load_image() first.")
        
        try:
            # Use specialized human model if initialized
            if self.session:
                removed_bg = remove(image, session=self.session)
            else:
                removed_bg = remove(image)
            return removed_bg
        except Exception as e:
            raise Exception(
                f"Failed to remove background: {str(e)}. "
                "Verify internet connection to allow downloading the AI model."
            )
    
    def add_blue_background(self, image, color=None):
        """
        Add a colored background to image with removed background.
        """
        bg_color = color if color is not None else self.BLUE_BG
        
        bg = Image.new('RGB', image.size, bg_color)
        
        if image.mode == 'RGBA':
            bg.paste(image, (0, 0), image)
        else:
            bg.paste(image, (0, 0))
        
        return bg
    
    def resize_to_passport(self, image, mode='fill', color=None):
        """
        Resize image to passport photo dimensions.
        """
        bg_color = color if color is not None else self.BLUE_BG
        
        # Target sizes
        target_w = self.PASSPORT_WIDTH_PX
        target_h = self.PASSPORT_HEIGHT_PX
        target_aspect = target_w / target_h
        
        img_aspect = image.width / image.height
        
        if mode == 'fit':
            if img_aspect > target_aspect:
                new_w = target_w
                new_h = int(target_w / img_aspect)
            else:
                new_h = target_h
                new_w = int(target_h * img_aspect)
                
            resized = image.resize((new_w, new_h), Image.Resampling.LANCZOS)
            
            canvas = Image.new('RGB', (target_w, target_h), bg_color)
            x = (target_w - new_w) // 2
            y = (target_h - new_h) // 2
            canvas.paste(resized, (x, y))
            return canvas
            
        else:
            if img_aspect > target_aspect:
                new_h = target_h
                new_w = int(target_h * img_aspect)
            else:
                new_w = target_w
                new_h = int(target_w / img_aspect)
                
            resized = image.resize((new_w, new_h), Image.Resampling.LANCZOS)
            
            # Center crop the excess
            x = (new_w - target_w) // 2
            y = (new_h - target_h) // 2
            
            cropped = resized.crop((x, y, x + target_w, y + target_h))
            return cropped
            
    def process_photo(self, image_path, resize_mode='fill', bg_color=None, smart_crop=True):
        """
        Complete pipeline: load -> crop face -> remove bg -> add blue bg -> resize.
        """
        try:
            # Step 1: Load image
            self.load_image(image_path)
            
            # Step 2: Auto-crop to face & shoulders if enabled
            work_img = self.original_image
            if smart_crop:
                work_img = self.crop_face(work_img)
            
            # Step 3: Remove background of cropped image
            removed_bg = self.remove_background(work_img)
            
            # Step 4: Add colored background
            with_bg = self.add_blue_background(removed_bg, color=bg_color)
            
            # Step 5: Resize to exact passport dimensions
            self.processed_image = self.resize_to_passport(
                with_bg, mode=resize_mode, color=bg_color
            )
            
            return self.processed_image
            
        except Exception as e:
            raise Exception(f"Error processing photo: {str(e)}")
    
    def save_photo(self, output_path, image=None, quality=95):
        """
        Save processed photo as JPG/PNG with 300 DPI metadata.
        """
        if image is None:
            image = self.processed_image
        
        if image is None:
            raise ValueError("No processed image. Call process_photo() first.")
        
        try:
            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            fmt = 'JPEG' if path.suffix.lower() in ('.jpg', '.jpeg') else 'PNG'
            
            image.save(
                output_path,
                fmt,
                quality=quality if fmt == 'JPEG' else None,
                dpi=(self.DPI, self.DPI)
            )
            return output_path
            
        except Exception as e:
            raise Exception(f"Error saving image: {str(e)}")
            
    def get_preview(self, image=None, size=(200, 256)):
        """
        Get a small preview image for GUI display.
        """
        if image is None:
            image = self.processed_image
        
        if image is None:
            return None
        
        preview = image.copy()
        preview.thumbnail(size, Image.Resampling.LANCZOS)
        return preview
