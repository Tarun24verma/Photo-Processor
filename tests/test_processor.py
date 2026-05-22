"""
Unit tests for the Passport Photo Processor core logic.
Uses pytest to verify dimensions, scaling modes, color fills, and DPI configurations.
"""

from pathlib import Path
import pytest
from PIL import Image

from photo_processor import PassportPhotoProcessor


@pytest.fixture
def temp_image_path(tmp_path):
    """Fixture to create a temporary test image."""
    img_path = tmp_path / "test_input.jpg"
    # Create a simple portrait-oriented red image (width=800, height=1000)
    img = Image.new("RGB", (800, 1000), color=(255, 0, 0))
    img.save(img_path)
    return str(img_path)


def test_dimensions_calculation():
    """Verify that millimeter to pixel calculation at 300 DPI is mathematically correct."""
    processor = PassportPhotoProcessor()
    
    # Standard Indian Passport: 35mm x 45mm at 300 DPI
    # Width = (35 * 300) / 25.4 = 413.38 -> 413 pixels
    # Height = (45 * 300) / 25.4 = 531.50 -> 531 pixels
    assert processor.PASSPORT_WIDTH_PX == 413
    assert processor.PASSPORT_HEIGHT_PX == 531


def test_load_image(temp_image_path):
    """Verify image loading converts different modes correctly to RGB."""
    processor = PassportPhotoProcessor()
    
    img = processor.load_image(temp_image_path)
    assert img.mode == "RGB"
    assert img.width == 800
    assert img.height == 1000


def test_add_blue_background():
    """Verify adding solid color backgrounds to transparent image works."""
    processor = PassportPhotoProcessor()
    
    # Create a dummy RGBA image with transparency
    rgba_img = Image.new("RGBA", (100, 100), color=(0, 255, 0, 128))
    
    # Custom color (blue background)
    custom_blue = (25, 103, 210)
    rgb_img = processor.add_blue_background(rgba_img, color=custom_blue)
    
    assert rgb_img.mode == "RGB"
    assert rgb_img.size == (100, 100)
    # Check that pixel values changed because alpha background composite took place
    assert rgb_img.getpixel((0, 0)) != (0, 255, 0)


def test_resize_modes_fill(temp_image_path):
    """Verify that resize_to_passport in 'fill' mode outputs precise passport dimensions."""
    processor = PassportPhotoProcessor()
    img = processor.load_image(temp_image_path)
    
    # In 'fill' mode, we center crop to standard passport size
    resized = processor.resize_to_passport(img, mode="fill")
    
    assert resized.size == (413, 531)
    assert resized.mode == "RGB"


def test_resize_modes_fit(temp_image_path):
    """Verify that resize_to_passport in 'fit' mode outputs precise passport dimensions with padding."""
    processor = PassportPhotoProcessor()
    img = processor.load_image(temp_image_path)
    
    # In 'fit' mode, we scale with margins
    resized = processor.resize_to_passport(img, mode="fit")
    
    assert resized.size == (413, 531)
    assert resized.mode == "RGB"


def test_save_photo(tmp_path):
    """Verify that saving output photo injects 300 DPI metadata correctly."""
    processor = PassportPhotoProcessor()
    
    # Create sample processed image
    test_img = Image.new("RGB", (413, 531), color=(200, 220, 245))
    output_path = tmp_path / "test_passport_output.jpg"
    
    processor.save_photo(str(output_path), image=test_img, quality=95)
    
    assert output_path.exists()
    
    # Reload and check resolution metadata
    saved_img = Image.open(output_path)
    assert saved_img.info.get("dpi") == (300, 300)
    assert saved_img.size == (413, 531)
