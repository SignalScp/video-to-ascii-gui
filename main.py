import cv2
import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext
from PIL import Image, ImageTk
import numpy as np
import threading
import os

class VideoToASCII:
    def __init__(self, root):
        self.root = root
        self.root.title("Video to ASCII Converter")
        self.root.geometry("900x700")
        
        # ASCII characters from darkest to brightest
        self.ascii_chars = "@%#*+=-:. "
        self.video_path = None
        self.is_playing = False
        self.cap = None
        
        self.setup_ui()
    
    def setup_ui(self):
        # Top frame for controls
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill=tk.X)
        
        # File selection
        ttk.Button(control_frame, text="Выбрать видео", command=self.select_video).pack(side=tk.LEFT, padx=5)
        self.file_label = ttk.Label(control_frame, text="Файл не выбран")
        self.file_label.pack(side=tk.LEFT, padx=5)
        
        # Settings frame
        settings_frame = ttk.LabelFrame(self.root, text="Настройки", padding="10")
        settings_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Width setting
        ttk.Label(settings_frame, text="Ширина (символов):").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.width_var = tk.IntVar(value=100)
        ttk.Spinbox(settings_frame, from_=20, to=200, textvariable=self.width_var, width=10).grid(row=0, column=1, padx=5)
        
        # Color mode
        ttk.Label(settings_frame, text="Режим:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.color_mode = tk.StringVar(value="mono")
        ttk.Radiobutton(settings_frame, text="Ч/Б", variable=self.color_mode, value="mono").grid(row=0, column=3, padx=5)
        ttk.Radiobutton(settings_frame, text="Цветной", variable=self.color_mode, value="color").grid(row=0, column=4, padx=5)
        
        # Control buttons
        button_frame = ttk.Frame(self.root, padding="10")
        button_frame.pack(fill=tk.X)
        
        self.play_button = ttk.Button(button_frame, text="▶ Воспроизвести", command=self.play_video, state=tk.DISABLED)
        self.play_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="⏹ Стоп", command=self.stop_video, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="💾 Сохранить кадр", command=self.save_frame).pack(side=tk.LEFT, padx=5)
        
        # Progress bar
        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.pack(fill=tk.X, padx=10, pady=5)
        
        # ASCII display
        display_frame = ttk.LabelFrame(self.root, text="ASCII Вывод", padding="10")
        display_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.ascii_display = scrolledtext.ScrolledText(
            display_frame,
            wrap=tk.NONE,
            font=('Courier', 6),
            bg='black',
            fg='white'
        )
        self.ascii_display.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        self.status_var = tk.StringVar(value="Готов к работе")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)
    
    def select_video(self):
        filename = filedialog.askopenfilename(
            title="Выберите видео файл",
            filetypes=[("Видео файлы", "*.mp4 *.avi *.mov *.mkv"), ("Все файлы", "*.*")]
        )
        if filename:
            self.video_path = filename
            self.file_label.config(text=os.path.basename(filename))
            self.play_button.config(state=tk.NORMAL)
            self.status_var.set(f"Загружен: {os.path.basename(filename)}")
    
    def frame_to_ascii(self, frame, width=100):
        # Resize frame
        height, orig_width = frame.shape[:2]
        aspect_ratio = height / orig_width
        new_height = int(width * aspect_ratio * 0.55)  # 0.55 to adjust for character aspect ratio
        
        resized = cv2.resize(frame, (width, new_height))
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        
        # Convert to ASCII
        ascii_frame = ""
        for row in gray:
            for pixel in row:
                # Fixed: use min to prevent index out of bounds
                index = min(pixel * len(self.ascii_chars) // 256, len(self.ascii_chars) - 1)
                ascii_frame += self.ascii_chars[index]
            ascii_frame += "\n"
        
        return ascii_frame
    
    def frame_to_ascii_color(self, frame, width=100):
        # Resize frame
        height, orig_width = frame.shape[:2]
        aspect_ratio = height / orig_width
        new_height = int(width * aspect_ratio * 0.55)
        
        resized = cv2.resize(frame, (width, new_height))
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        
        # Convert to ASCII with color tags
        ascii_frame = []
        for y, row in enumerate(gray):
            for x, pixel in enumerate(row):
                # Fixed: use min to prevent index out of bounds
                index = min(pixel * len(self.ascii_chars) // 256, len(self.ascii_chars) - 1)
                char = self.ascii_chars[index]
                b, g, r = resized[y][x]
                color = f"#{r:02x}{g:02x}{b:02x}"
                ascii_frame.append((char, color))
            ascii_frame.append(("\n", "white"))
        
        return ascii_frame
    
    def play_video(self):
        if not self.video_path:
            return
        
        self.is_playing = True
        self.play_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.progress.start()
        
        thread = threading.Thread(target=self.video_loop, daemon=True)
        thread.start()
    
    def video_loop(self):
        self.cap = cv2.VideoCapture(self.video_path)
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        frame_delay = int(1000 / fps) if fps > 0 else 33
        
        frame_count = 0
        total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        while self.is_playing and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            if self.color_mode.get() == "mono":
                ascii_frame = self.frame_to_ascii(frame, self.width_var.get())
                self.root.after(0, self.update_display_mono, ascii_frame)
            else:
                ascii_frame = self.frame_to_ascii_color(frame, self.width_var.get())
                self.root.after(0, self.update_display_color, ascii_frame)
            
            self.root.after(0, self.status_var.set, f"Кадр {frame_count}/{total_frames}")
            
            # Frame delay
            cv2.waitKey(frame_delay)
        
        self.cap.release()
        self.root.after(0, self.video_finished)
    
    def update_display_mono(self, ascii_frame):
        self.ascii_display.delete(1.0, tk.END)
        self.ascii_display.insert(1.0, ascii_frame)
    
    def update_display_color(self, ascii_frame):
        self.ascii_display.delete(1.0, tk.END)
        self.ascii_display.tag_configure("default", foreground="white")
        
        for char, color in ascii_frame:
            tag_name = f"color_{color}"
            if tag_name not in self.ascii_display.tag_names():
                self.ascii_display.tag_configure(tag_name, foreground=color)
            self.ascii_display.insert(tk.END, char, tag_name)
    
    def stop_video(self):
        self.is_playing = False
        self.video_finished()
    
    def video_finished(self):
        self.is_playing = False
        self.play_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.progress.stop()
        self.status_var.set("Воспроизведение завершено")
    
    def save_frame(self):
        content = self.ascii_display.get(1.0, tk.END)
        if content.strip():
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.status_var.set(f"Сохранено: {os.path.basename(filename)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoToASCII(root)
    root.mainloop()
