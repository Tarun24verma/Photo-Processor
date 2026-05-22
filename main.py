"""
Passport Photo Processor - Main GUI Application

A desktop application to process photos for passport printing.
Features:
- Side-by-side comparison (Before / After) on dark background for clarity
- Smart Face Detection & Auto-Crop (focus on face & shoulders)
- Crop options (Fill frame / Fit with padding)
- Predefined background colors (Light Blue, White, Classic Blue, etc.)
- Asynchronous background thread processing with clean user feedback
"""

from datetime import datetime
from pathlib import Path
import threading
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk
import traceback
from PIL import Image, ImageOps, ImageTk

from photo_processor import PassportPhotoProcessor


class PassportPhotoApp:
    """Main application class for the Passport Photo Processor GUI."""
    
    # Predefined background colors
    COLORS = {
        "Light Blue (Recommended)": (200, 220, 245),
        "Classic Navy Blue": (25, 103, 210),
        "Pure White": (255, 255, 255),
        "Light Gray": (240, 240, 240)
    }
    
    def __init__(self, root):
        """
        Initialize the application.
        
        Args:
            root (tk.Tk): Root tkinter window
        """
        self.root = root
        self.root.title("Passport Photo Processor Pro")
        self.root.geometry("1100x780")
        self.root.minsize(950, 680)
        
        # Configure overall window theme / look
        self.style = ttk.Style()
        self.style.theme_use('clam')  # Better default styling
        self.configure_styles()
        
        # Initialize processor
        self.processor = PassportPhotoProcessor()
        
        # Image state variables
        self.current_image_path = None
        self.processed_image = None
        
        # Tkinter references to prevent garbage collection
        self.original_tk = None
        self.processed_tk = None
        
        # Selected options
        self.selected_color_name = tk.StringVar(value="Light Blue (Recommended)")
        self.crop_mode = tk.StringVar(value="fill")  # 'fill' or 'fit'
        self.smart_crop = tk.BooleanVar(value=True)  # Face auto-detect enabled by default
        self.custom_color_rgb = None
        
        self.create_ui()
        
    def configure_styles(self):
        """Define custom styles for widgets."""
        self.style.configure('.', font=('Segoe UI', 10))
        self.style.configure('TFrame', background='#f5f6f8')
        self.root.configure(bg='#f5f6f8')
        
        # Header / title styles
        self.style.configure('Title.TLabel', font=('Segoe UI', 18, 'bold'), foreground='#1e293b', background='#f5f6f8')
        self.style.configure('Subtitle.TLabel', font=('Segoe UI', 10), foreground='#64748b', background='#f5f6f8')
        
        # Group styling
        self.style.configure('TLabelframe', background='#f5f6f8', relief='flat', borderwidth=1)
        self.style.configure('TLabelframe.Label', font=('Segoe UI', 10, 'bold'), foreground='#334155', background='#f5f6f8')
        
        # Action Buttons
        self.style.configure('Action.TButton', font=('Segoe UI', 10, 'bold'), padding=8)
        self.style.configure('Primary.TButton', font=('Segoe UI', 10, 'bold'), background='#0284c7', foreground='white', padding=8)
        self.style.map('Primary.TButton',
                       background=[('active', '#0369a1'), ('disabled', '#cbd5e1')],
                       foreground=[('disabled', '#94a3b8')])
                       
        self.style.configure('Status.TLabel', font=('Segoe UI', 10), background='#e2e8f0', anchor='center')
        
    def create_ui(self):
        """Create the user interface."""
        # Top-level container
        container = ttk.Frame(self.root, padding="15")
        container.pack(fill=tk.BOTH, expand=True)
        
        # Configure layout grids
        container.columnconfigure(0, weight=3)  # Preview panel (takes more space)
        container.columnconfigure(1, weight=1)  # Controls panel
        container.rowconfigure(1, weight=1)
        
        # ===== HEADER =====
        header_frame = ttk.Frame(container)
        header_frame.grid(row=0, column=0, columnspan=2, sticky='ew', pady=(0, 15))
        
        title = ttk.Label(header_frame, text="Passport Photo Processor Pro", style='Title.TLabel')
        title.pack(anchor='w')
        
        subtitle = ttk.Label(
            header_frame, 
            text="AI human segmentation & intelligent face-centered cropping", 
            style='Subtitle.TLabel'
        )
        subtitle.pack(anchor='w', pady=(2, 0))
        
        # ===== LEFT SIDE: PREVIEWS =====
        previews_frame = ttk.Frame(container)
        previews_frame.grid(row=1, column=0, sticky='nsew', padx=(0, 10))
        previews_frame.columnconfigure(0, weight=1)
        previews_frame.columnconfigure(1, weight=1)
        previews_frame.rowconfigure(0, weight=1)
        
        # Original Image Panel
        self.original_box = ttk.LabelFrame(previews_frame, text="1. Original Photo")
        self.original_box.grid(row=0, column=0, sticky='nsew', padx=5)
        
        self.original_label = tk.Label(
            self.original_box, 
            text="No photo selected.\nClick 'Select Image' to begin.",
            justify=tk.CENTER,
            anchor=tk.CENTER,
            bg='#0f172a',  # Elegant dark slate background
            relief='solid',
            borderwidth=1,
            fg='#94a3b8',
            font=('Segoe UI', 10)
        )
        self.original_label.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        # Processed Image Panel
        self.processed_box = ttk.LabelFrame(previews_frame, text="2. Processed Preview")
        self.processed_box.grid(row=0, column=1, sticky='nsew', padx=5)
        
        self.processed_label = tk.Label(
            self.processed_box, 
            text="Processed photo will appear here.",
            justify=tk.CENTER,
            anchor=tk.CENTER,
            bg='#0f172a',  # Elegant dark slate background
            relief='solid',
            borderwidth=1,
            fg='#94a3b8',
            font=('Segoe UI', 10)
        )
        self.processed_label.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        # ===== RIGHT SIDE: CONTROLS =====
        controls_frame = ttk.Frame(container)
        controls_frame.grid(row=1, column=1, sticky='nsew')
        
        # Options Group
        options_box = ttk.LabelFrame(controls_frame, text="⚙️ Process Options")
        options_box.pack(fill=tk.X, pady=(0, 15), anchor='n')
        
        # Background Color Selector
        ttk.Label(options_box, text="Background Color:", font=('Segoe UI', 9, 'bold')).pack(anchor='w', padx=10, pady=(10, 2))
        self.color_combo = ttk.Combobox(
            options_box, 
            textvariable=self.selected_color_name, 
            values=list(self.COLORS.keys()) + ["Custom Color..."],
            state="readonly"
        )
        self.color_combo.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.color_combo.bind("<<ComboboxSelected>>", self.on_color_selected)
        
        # Crop/Resize Mode Selector
        ttk.Label(options_box, text="Framing Style (If face not found):", font=('Segoe UI', 9, 'bold')).pack(anchor='w', padx=10, pady=(5, 2))
        ttk.Radiobutton(
            options_box, 
            text="Fill Frame (Recommended - Crops borders)", 
            variable=self.crop_mode, 
            value="fill"
        ).pack(anchor='w', padx=15, pady=2)
        ttk.Radiobutton(
            options_box, 
            text="Fit Frame (Letterbox - Adds color padding)", 
            variable=self.crop_mode, 
            value="fit"
        ).pack(anchor='w', padx=15, pady=(2, 10))
        
        # Smart Auto-Crop face check
        ttk.Label(options_box, text="Intelligent Autocrop:", font=('Segoe UI', 9, 'bold')).pack(anchor='w', padx=10, pady=(5, 2))
        ttk.Checkbutton(
            options_box,
            text="Smart Face & Shoulder Zoom",
            variable=self.smart_crop
        ).pack(anchor='w', padx=15, pady=(0, 12))
        
        # Action Buttons Group
        actions_box = ttk.LabelFrame(controls_frame, text="⚡ Actions")
        actions_box.pack(fill=tk.X, pady=(0, 15), anchor='n')
        
        self.select_btn = ttk.Button(
            actions_box, 
            text="📁 Select Input Photo", 
            style='Action.TButton',
            command=self.select_image
        )
        self.select_btn.pack(fill=tk.X, padx=10, pady=8)
        
        self.process_btn = ttk.Button(
            actions_box, 
            text="⚙️ Process Passport Photo", 
            style='Primary.TButton',
            state=tk.DISABLED,
            command=self.process_image
        )
        self.process_btn.pack(fill=tk.X, padx=10, pady=8)
        
        self.save_btn = ttk.Button(
            actions_box, 
            text="💾 Save Print-Ready File", 
            style='Action.TButton',
            state=tk.DISABLED,
            command=self.save_image
        )
        self.save_btn.pack(fill=tk.X, padx=10, pady=8)
        
        # Instructions and Info Box
        info_box = ttk.LabelFrame(controls_frame, text="ℹ️ Dimensions & Output Info")
        info_box.pack(fill=tk.BOTH, expand=True)
        
        dims_text = (
            "Indian Passport Standards:\n"
            "• Physical Size: 3.5 cm x 4.5 cm\n"
            "• Image DPI: 300 DPI\n"
            "• Print resolution: 413 x 531 pixels\n\n"
            "Note on first process:\n"
            "AI background removal uses specialized human model. If not cached, it downloads automatically (~180MB) on first run."
        )
        info_lbl = ttk.Label(info_box, text=dims_text, wraplength=200, justify=tk.LEFT, font=('Segoe UI', 9), foreground='#475569')
        info_lbl.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        # ===== BOTTOM STATUS BAR =====
        self.status_lbl = ttk.Label(
            container, 
            text="Ready. Select a photo to begin.",
            style='Status.TLabel',
            padding=5,
            relief='sunken'
        )
        self.status_lbl.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        
    def on_color_selected(self, event=None):
        """Handle Combobox color selection."""
        selection = self.selected_color_name.get()
        if selection == "Custom Color...":
            color_choice = colorchooser.askcolor(title="Choose Passport Background Color")
            if color_choice[0]:
                self.custom_color_rgb = tuple(int(x) for x in color_choice[0])
                self.status_lbl.config(text=f"Custom background color set: {self.custom_color_rgb}")
            else:
                self.selected_color_name.set("Light Blue (Recommended)")
                self.custom_color_rgb = None
        else:
            self.custom_color_rgb = None
            
    def get_selected_rgb(self):
        """Get currently chosen background color tuple."""
        if self.custom_color_rgb:
            return self.custom_color_rgb
        name = self.selected_color_name.get()
        return self.COLORS.get(name, (200, 220, 245))
        
    def select_image(self):
        """Open a file dialog to choose a photo."""
        file_types = [
            ('Image files', '*.jpg *.jpeg *.png *.bmp *.webp'),
            ('All files', '*.*')
        ]
        file_path = filedialog.askopenfilename(
            title="Select Input Photo",
            filetypes=file_types
        )
        if file_path:
            self.current_image_path = file_path
            self.status_lbl.config(text=f"Loaded photo: {Path(file_path).name}")
            self.display_original()
            self.process_btn.config(state=tk.NORMAL)
            self.save_btn.config(state=tk.DISABLED)
            
            # Clear previous processed preview label
            self.processed_label.config(image='', text="Click 'Process Passport Photo' to create preview.")
            self.processed_image = None
            
    def display_original(self):
        """Load and display the original image fit inside preview pane."""
        try:
            img = Image.open(self.current_image_path)
            img = ImageOps.exif_transpose(img)
            
            w = max(self.original_box.winfo_width() - 24, 300)
            h = max(self.original_box.winfo_height() - 44, 400)
            
            display_img = img.copy()
            display_img.thumbnail((w, h), Image.Resampling.LANCZOS)
            
            self.original_tk = ImageTk.PhotoImage(display_img)
            self.original_label.config(image=self.original_tk, text="")
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not load image preview: {str(e)}")
            
    def process_image(self):
        """Start photo processing in a background thread to prevent GUI freezing."""
        if not self.current_image_path:
            return
            
        self.process_btn.config(state=tk.DISABLED)
        self.select_btn.config(state=tk.DISABLED)
        self.status_lbl.config(text="Processing... AI segmentation and auto-cropping in progress. Please wait.")
        
        # Trigger background processing thread
        thread = threading.Thread(target=self._process_thread)
        thread.daemon = True
        thread.start()
        
    def _process_thread(self):
        """Worker thread for photo processor."""
        try:
            rgb_color = self.get_selected_rgb()
            mode = self.crop_mode.get()
            is_smart = self.smart_crop.get()
            
            # Run image processor pipeline
            self.processed_image = self.processor.process_photo(
                self.current_image_path,
                resize_mode=mode,
                bg_color=rgb_color,
                smart_crop=is_smart
            )
            
            # On completion, return UI updates to main thread safely
            self.root.after(0, self.on_process_success)
        except Exception as e:
            error_details = traceback.format_exc()
            self.root.after(0, lambda: self.on_process_error(e, error_details))
            
    def on_process_success(self):
        """Execute on successful background process completion."""
        self.process_btn.config(state=tk.NORMAL)
        self.select_btn.config(state=tk.NORMAL)
        self.save_btn.config(state=tk.NORMAL)
        
        # Check if face auto-crop worked
        if self.smart_crop.get():
            if self.processor.face_detected_in_last_run:
                status_text = "Processing complete! (Face successfully detected & cropped)"
            else:
                status_text = "Processing complete! (No face found, using default scaling)"
        else:
            status_text = "Processing complete! (Default sizing applied)"
            
        self.status_lbl.config(text=status_text)
        self.display_processed()
        
    def on_process_error(self, error, traceback_str):
        """Execute on processing failure."""
        self.process_btn.config(state=tk.NORMAL)
        self.select_btn.config(state=tk.NORMAL)
        self.status_lbl.config(text=f"Failed: {str(error)}")
        
        messagebox.showerror(
            "Processing Failed",
            f"An error occurred while processing the photo:\n\n{str(error)}\n\n"
            "If this is your first run, please verify your internet connection is active so that the "
            "AI background removal model (~180MB) can download properly."
        )
        print(traceback_str)
        
    def display_processed(self):
        """Display processed result fit inside preview pane."""
        if self.processed_image is None:
            return
            
        try:
            w = max(self.processed_box.winfo_width() - 24, 300)
            h = max(self.processed_box.winfo_height() - 44, 400)
            
            display_img = self.processed_image.copy()
            display_img.thumbnail((w, h), Image.Resampling.LANCZOS)
            
            self.processed_tk = ImageTk.PhotoImage(display_img)
            self.processed_label.config(image=self.processed_tk, text="")
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not display processed preview: {str(e)}")
            
    def save_image(self):
        """Prompt to save the processed file."""
        if self.processed_image is None:
            return
            
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"passport_photo_{date_str}.jpg"
        
        save_path = filedialog.asksaveasfilename(
            title="Save Print-Ready Photo",
            initialfile=default_name,
            defaultextension=".jpg",
            filetypes=[
                ("JPEG high-quality print", "*.jpg"),
                ("PNG image file", "*.png")
            ]
        )
        
        if save_path:
            try:
                # Save processed photo with proper DPI setting (300 DPI)
                self.processor.save_photo(save_path, self.processed_image, quality=98)
                self.status_lbl.config(text=f"Successfully saved to: {Path(save_path).name}")
                messagebox.showinfo(
                    "Success",
                    f"Passport photo saved successfully!\n\nPath: {save_path}\n"
                    f"DPI: 300 (Standard Print Quality)\nDimensions: 35mm x 45mm"
                )
            except Exception as e:
                messagebox.showerror("Save Error", f"Could not save image: {str(e)}")


def main():
    root = tk.Tk()
    app = PassportPhotoApp(root)
    
    root.update()
    root.mainloop()


if __name__ == "__main__":
    main()
