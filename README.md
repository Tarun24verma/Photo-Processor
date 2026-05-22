# Passport Photo Processor Pro

An AI-powered desktop application built in Python to automatically process input photos into high-quality, print-ready Indian passport-sized photos. Ideal for quick home printing, this tool automates background removal, applies standard light blue/white backgrounds, and resizes photos precisely to **35mm x 45mm at 300 DPI** without requiring manual Photoshop editing.

---

## 🌟 Features

- **Automatic AI Background Removal**: Powered by `rembg` (U2Net AI model) to cleanly separate the subject from any busy background without manual tracing.
- **Dynamic Background Colors**: Instantly swap background to standard **Light Blue (Recommended)**, **Classic Navy**, **Pure White**, **Light Gray**, or choose any custom color using a color picker.
- **Smart Framing Options**:
  - **Fill Frame (Recommended)**: Dynamically scales and center-crops the image to fill the standard passport box perfectly.
  - **Fit Frame (Letterbox)**: Scales the image while preserving the full original aspect ratio, filling the outer margin with your chosen background color.
- **EXIF Auto-Orientation**: Handles phone photos automatically by checking EXIF tags and rotating them upright.
- **Print-Ready Export**: Saves images as `.jpg` or `.png` with exact **300 DPI metadata** injected, ensuring print shops get precise dimensions instantly.
- **Simple, Responsive GUI**: Built using Python's native Tkinter (`ttk`), providing side-by-side previews of the original and processed photo before saving.

---

## 📐 How Millimeters to Pixels Works (at 300 DPI)

For digital image files to print at exact physical sizes (like passport photos), we use **DPI (Dots Per Inch)** to calculate the correct number of pixels.

```
Formula:  Pixels = (Dimensions in Millimeters * DPI) / 25.4
```
*(Since 1 inch = 25.4 millimeters)*

Applying this to standard Indian Passport dimensions (**35 mm × 45 mm**):
- **Width**: `(35 * 300) / 25.4 = 413.38` &rarr; **413 pixels**
- **Height**: `(45 * 300) / 25.4 = 531.50` &rarr; **531 pixels**

When you save the photo, this application embeds the **300 DPI** resolution metadata into the JPEG/PNG file. When sent to a printer, the hardware reads this metadata and scales **413x531 pixels** back to exactly **35x45mm** on paper!

---

## 📁 Project Folder Structure

```
passport_photo_processor/
├── main.py                  # Main entry point (Tkinter GUI application)
├── photo_processor.py       # Core image processing module (crop, resize, bg removal)
├── requirements.txt         # Project dependencies
├── .gitignore               # Excludes virtual environments and temporary photos
├── LICENSE                  # MIT open-source license
├── README.md                # Documentation and guide (this file)
└── tests/
    └── test_processor.py    # Unit tests for verification and quality control
```

---

## 🚀 Installation Instructions

### 1. Prerequisites
Make sure you have **Python 3.8 to 3.12** installed on your system.
> *Note: Tkinter is bundled by default with Python on Windows and macOS. If you are using Linux, you may need to run `sudo apt-get install python3-tk`.*

### 2. Clone or download the repository
```bash
git clone https://github.com/YOUR_USERNAME/passport_photo_processor.git
cd passport_photo_processor
```

### 3. Create a Virtual Environment (Recommended)
This isolates the project dependencies.
```bash
# Create a virtual environment named 'venv'
python -m venv venv

# Activate on Windows:
venv\Scripts\activate

# Activate on macOS/Linux:
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 🖥️ How to Run the Tool

With your virtual environment active, start the application:

```bash
python main.py
```

### Step-by-Step Usage:
1. Click **📁 Select Input Photo** and choose an image.
2. Select your desired **Background Color** and **Framing Style** from the right control panel.
3. Click **⚙️ Process Passport Photo**.
   - *On the very first run, `rembg` will download its trained AI model (~180MB). This is normal and may take 1-2 minutes depending on your internet speed. Subsequent runs are instantaneous.*
4. Review the preview in the **Processed Preview** panel.
5. Click **💾 Save Print-Ready File** to export your high-quality, 300 DPI passport image!

---

## 🧪 How to Run Tests

This project includes automated unit tests to verify sizing logic, pixel-to-millimeter math, background coloring, and DPI injection correctness.

Install `pytest`:
```bash
pip install pytest
```

Run tests from the root directory:
```bash
pytest tests/ -v
```

---

## 💡 Troubleshooting

- **First-run hangs or fails**: The background model download (`u2net.onnx`) requires an active internet connection. If the download fails, check your connection and retry processing. The model is saved to your home directory (`~/.u2net/`) so you only need to download it once.
- **Low resolution output**: If your original photo is very small (less than 400x500px), the output quality might be slightly pixelated. Try using a standard phone photo or camera capture for best results.
- **Subject's face cut off in 'Fill' mode**: If the subject's face is positioned very close to the top or bottom of the original frame, try using **Fit Frame** mode, or crop the photo manually to center the subject before using the tool.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
