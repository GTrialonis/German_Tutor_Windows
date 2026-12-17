from openai import OpenAI
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog, scrolledtext, messagebox
import random
import requests
from bs4 import BeautifulSoup
import tkinter.font as tkFont
import os
import threading
import base64
import wave
from gtts import gTTS
import pygame
import tempfile
import time
import re
import json
import ctypes
import textwrap
from ctypes import wintypes
import subprocess
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
import pyperclip
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from websockets.sync.client import connect as websocket_connect

# Initialize pygame mixer
pygame.mixer.init()

# --- Configuration ---
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Default notes file:
notes_filename = r'C:\Users\George\Desktop\German_Study_Files\notes-default.txt'

# Access the key using os.getenv()
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

if not api_key:
    messagebox.showerror("API Key Error", "Error: OPENAI_API_KEY not found. Make sure it's set in your .env file.")
    exit()

def configure_openai():
    """Set up the OpenAI API key and verify connectivity."""
    try:
        print("OpenAI API configured successfully.")
    except Exception as e:
        messagebox.showerror("API Configuration Error", f"Failed to configure OpenAI API: {e}")
        exit()

class Tooltip:
    """Simple tooltip class for tkinter widgets.

    Optional `position` argument may be 'below' (default) or 'above'.
    """
    def __init__(self, widget, text, position='below'):
        self.widget = widget
        self.text = text
        self.tooltip = None
        self.position = position
        widget.bind("<Enter>", self.show_tooltip)
        widget.bind("<Leave>", self.hide_tooltip)
    
    def show_tooltip(self, event=None):
        """Display the tooltip."""
        if not self.text:
            return

        if self.tooltip:
            return

        # Create tooltip window as a child of the root window and hide it until positioned
        self.tooltip = tk.Toplevel(self.widget.winfo_toplevel())
        self.tooltip.withdraw()
        self.tooltip.wm_overrideredirect(True)

        # Create label with text
        label = tk.Label(
            self.tooltip,
            text=self.text,
            background="#FFFFE0",
            foreground="#000000",
            relief=tk.SOLID,
            borderwidth=1,
            font=("Arial", 9),
            padx=5,
            pady=3
        )
        label.pack()

        # Update widget and tooltip geometry first
        self.widget.update_idletasks()
        self.tooltip.update_idletasks()

        tooltip_height = self.tooltip.winfo_height()
        tooltip_width = self.tooltip.winfo_width()
        widget_x = self.widget.winfo_rootx()
        widget_y = self.widget.winfo_rooty()
        widget_width = self.widget.winfo_width()
        widget_height = self.widget.winfo_height()

        x = widget_x + (widget_width - tooltip_width) // 2
        x = max(0, x)

        if self.position == 'above':
            y = widget_y - tooltip_height - 4
            if y < 0:
                y = widget_y + widget_height + 4
        else:
            y = widget_y + widget_height + 4

        self.tooltip.geometry(f"+{x}+{y}")
        self.tooltip.deiconify()
        self.tooltip.lift()
        try:
            self.tooltip.attributes('-topmost', True)
        except Exception:
            pass
    
    def hide_tooltip(self, event=None):
        """Hide the tooltip."""
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None

class VocabularyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("German Language Tutor")
        self.root.configure(bg="#222")
        self.root.state('zoomed')  # Maximize window

        self.root.update_idletasks()
        print(f"Root window geometry after zoom: {self.root.winfo_geometry()}")

        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.conversation_history = [
            {"role":"system", "content":"You are a helpful assistant for German–English practice."}
        ]

        # Core application variables
        self.vocabulary = []
        self.current_word = None
        self.current_language = "german"
        self.current_voc_file = None
        self.current_study_file = None
        self.current_translation_file = None
        self.recent_voc_files = []
        self.recent_voc_file_path = r"C:\Users\George\Desktop\German_Study_Files\recent-VOC-files.txt"
        self.load_recent_voc_files()
        self.study_text_cleared = False  # Track if study text content was cleared
        self.study_text_append_target = None
        self.serial_translation_sentences = []
        self.translation_content_cleared = False  # Track if translation content was cleared
        self.translation_append_target = None
        self.current_example_sentences_file = None
        self.current_ai_responses_file = None
        self.score = 0
        self.count_test_num = 0
        self.total_questions = 0
        self.correct_answers = 0
        self.test_ended = False
        self.flip_mode = False
        self.left_section_font = tkFont.Font(family="Segoe UI", size=10, weight="normal")
        self.textbox_font = tkFont.Font(family="Segoe UI", size=11, weight="normal")
        self.conversation_history = []
        self.divert = 0
        self.load_current_voc = 0

        # TTS configuration
        self.tts_voices = [
            "alloy", "ash", "ballad", "coral", "echo",
            "sage", "shimmer", "verse", "marin", "cedar"
        ]
        self.current_voice = "coral"

        # Listening comprehension variables
        self.listening_comprehension_text = ""
        self.listening_comprehension_active = False
        self.current_questions = []
        self.current_question_index = 0
        self.listening_score = 0
        self.total_listening_questions = 0
        # Create directories relative to the script location; fall back to the user's home directory
        base_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            self.listening_dir = os.path.join(base_dir, "list_compr_files")
            os.makedirs(self.listening_dir, exist_ok=True)
        except PermissionError:
            self.listening_dir = os.path.join(os.path.expanduser("~"), "German_Tutor_list_compr_files")
            os.makedirs(self.listening_dir, exist_ok=True)

        # Reading session progress variables
        try:
            self.reading_session_dir = os.path.join(base_dir, "reading_session_progress")
            os.makedirs(self.reading_session_dir, exist_ok=True)
        except PermissionError:
            self.reading_session_dir = os.path.join(os.path.expanduser("~"), "German_Tutor_reading_session_progress")
            os.makedirs(self.reading_session_dir, exist_ok=True)
        self.current_reading_session_file = None
        self.current_study_text_for_session = ""

        # Text-to-speech variables
        self.is_reading = False
        self.current_audio_file = None
        self.reading_paused = False
        self.reading_thread = None
        self.speech_playing = False
        self.dictation_sentences = []
        self.dictation_index = 0
        self.dictation_active = False
        self.dictation_playback_id = 0
        self.dictation_controls_window = None

        # Font and style configuration
        self.small_button_font = tkFont.Font(family="Helvetica", size=8, weight="normal")
        self.setup_styles()
        
        # Evaluation tracking
        self.evaluated_questions = set()
        # Reading comprehension state
        self.reading_comprehension_active = False
        self.reading_questions = []
        self.current_reading_question_index = 0
        self.reading_questions_generated = False

        # Create UI sections
        self.create_left_section()
        self.create_middle_section()
        self.create_right_section()
        self.add_highlight_functionality()
        self.initialize_change_tracking()

        # Ensure Prompt AI button is enabled on startup
        self.root.after(100, self.ensure_prompt_ai_enabled)

    def setup_styles(self):
        """Configure all button styles"""
        self.style = ttk.Style()
        self.style.theme_use('default')
        
        # Define color styles for buttons
        color_styles = {
            'SmallPurple.TButton': {'background': '#ca74ea', 'foreground': 'black'},
            'SmallBlue.TButton': {'background': '#73A2D0', 'foreground': 'black'},
            'SmallBrownish.TButton': {'background': "#d4d0ac", 'foreground': 'black'},
            'SmallGreen.TButton': {'background': '#008844', 'foreground': 'black'},
            'SmallRed.TButton': {'background': '#AA0000', 'foreground': 'black'},
            'SmallGoldBrown.TButton': {'background': '#AA8800', 'foreground': 'black'},
            'SmallLightPurple.TButton': {'background': '#cbb0e0', 'foreground': 'black'},
            'SmallOrange.TButton': {'background': 'orange', 'foreground': 'black'},
            'SmallBrightAqua.TButton': {'background': "#0AF0F0", 'foreground': 'black'},
            'SmallGrayBlue.TButton': {'background': '#9DC1E4', 'foreground': 'black'},
            'SmallDarkOlive.TButton': {'background': '#95C068', 'foreground': 'black'},
            'SmallOliveGreen.TButton': {'background': '#95946A', 'foreground': 'black'},
            'SmallGreenish.TButton': {'background': '#AABD7E', 'foreground': 'black'},
            'SmallLightGreen.TButton': {'background': '#B7E4C7', 'foreground': 'black'},
            'SmallWhiteBlue.TButton': {'background': '#AACCC6', 'foreground': 'black'},
            'SmallDarkOrange.TButton': {'background': '#AA5200', 'foreground': 'black'},
            'SmallWhite.TButton': {'background': '#7B7D7D', 'foreground': 'white'},
            'SmallGoldYellow.TButton': {'background': '#EBCE65', 'foreground': 'black'},
            'SmallDarkRed.TButton': {'background': '#8B0000', 'foreground': 'white'},
            'SmallBlueish.TButton': {'background': '#5D6D7E', 'foreground': 'white'},
            'SmallGoldenSummer.TButton': {'background': '#d4a373', 'foreground': 'black'},
            'SmallDarkBrown.TButton': {'background': '#8B4513', 'foreground': 'white'},
            'SmallDarkGreen.TButton': {'background': "#3C6605", 'foreground': 'white'},
            'SmallDarkBlueTurquoise.TButton': {'background': '#005588', 'foreground': 'turquoise'},
            'DictationStart.TButton': {'background': '#B7E4C7', 'foreground': 'black'},
            'DictationRepeat.TButton': {'background': '#D8C7F2', 'foreground': 'black'},
            'DictationNext.TButton': {'background': '#BDE0FE', 'foreground': 'black'},
            'DictationCancel.TButton': {'background': '#FFD6A5', 'foreground': 'black'},
            'DictationStop.TButton': {'background': '#FFADAD', 'foreground': 'black'}
            }
        
        for style_name, colors in color_styles.items():
            self.style.configure(style_name, 
                               background=colors['background'],
                               foreground=colors['foreground'],
                               font=self.small_button_font)

        self.style.configure(
            'SerialTranslation.TButton',
            background='#ADD8E6',
            foreground='black',
            font=('Arial', 9, 'bold')
        )
        self.style.map(
            'SerialTranslation.TButton',
            background=[('active', 'white'), ('pressed', 'white')],
            foreground=[('active', 'black'), ('pressed', 'black')]
        )
        self.style.configure(
            'SwapText.TButton',
            background='#25C2A0',
            foreground='#08201B',
            font=('Arial', 10, 'bold')
        )
        self.style.map(
            'SwapText.TButton',
            background=[('active', '#45E0BD'), ('pressed', '#1BA889')],
            foreground=[('active', '#08201B'), ('pressed', '#08201B')]
        )

    def load_recent_voc_files(self):
        """Load recent vocabulary files from disk"""
        try:
            if os.path.exists(self.recent_voc_file_path):
                with open(self.recent_voc_file_path, 'r', encoding='utf-8') as f:
                    lines = [line.strip() for line in f if line.strip()]
                recent_data = []
                for line in lines:
                    if '|' in line:
                        timestamp_str, filepath = line.split('|', 1)
                        try:
                            timestamp = datetime.fromisoformat(timestamp_str)
                        except ValueError:
                            timestamp = None
                    else:
                        timestamp = None
                        filepath = line
                    recent_data.append((timestamp, filepath))
                # Sort by timestamp descending, but keep stable ordering for entries without valid timestamps
                recent_data.sort(key=lambda item: item[0] if item[0] is not None else datetime.min, reverse=True)
                seen = set()
                self.recent_voc_files = []
                for _, filepath in recent_data:
                    if filepath not in seen:
                        seen.add(filepath)
                        self.recent_voc_files.append(filepath)
                        if len(self.recent_voc_files) >= 20:
                            break
        except Exception as e:
            print(f"Error loading recent VOC files: {e}")

    def save_recent_voc_files(self):
        """Save recent vocabulary files to disk"""
        try:
            os.makedirs(os.path.dirname(self.recent_voc_file_path), exist_ok=True)
            with open(self.recent_voc_file_path, 'w', encoding='utf-8') as f:
                for filepath in self.recent_voc_files:
                    timestamp = datetime.now().isoformat()
                    f.write(f"{timestamp}|{filepath}\n")
        except Exception as e:
            print(f"Error saving recent VOC files: {e}")

    # === CORE FUNCTIONALITY METHODS ===

    def ask_chatgpt(self, prompt: str, model_name="gpt-5.5") -> str:
        """Send prompt to ChatGPT and return response"""
        resp = self.client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt}
            ],
        )
        return resp.choices[0].message.content.strip()

    def generate_realtime_audio_file(self, text, voice, audio_path):
        """Generate a WAV file with the replacement Realtime TTS API."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        url = "wss://api.openai.com/v1/realtime?model=gpt-realtime-2.1-mini"
        headers = {
            "Authorization": f"Bearer {api_key}",
        }
        pcm_chunks = []

        with websocket_connect(url, additional_headers=headers, open_timeout=20, close_timeout=20) as websocket:
            initial = json.loads(websocket.recv(timeout=20))
            if initial.get("type") != "session.created":
                raise RuntimeError(f"Unexpected Realtime session event: {initial.get('type')}")

            websocket.send(json.dumps({
                "type": "session.update",
                "session": {
                    "type": "realtime",
                    "model": "gpt-realtime-2.1-mini",
                    "instructions": "Read the provided text aloud clearly in German. Do not add commentary.",
                    "output_modalities": ["audio"],
                    "audio": {
                        "input": {
                            "format": {"type": "audio/pcm", "rate": 24000},
                        },
                        "output": {
                            "format": {"type": "audio/pcm", "rate": 24000},
                            "voice": voice,
                        },
                    },
                },
            }))

            while True:
                event = json.loads(websocket.recv(timeout=20))
                if event.get("type") == "session.updated":
                    break
                if event.get("type") == "error":
                    raise RuntimeError(event.get("error", "Realtime session configuration failed"))

            websocket.send(json.dumps({
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": text}],
                },
            }))
            websocket.send(json.dumps({
                "type": "response.create",
                "response": {"output_modalities": ["audio"]},
            }))

            while True:
                event = json.loads(websocket.recv(timeout=60))
                event_type = event.get("type")
                if event_type in ("response.output_audio.delta", "response.audio.delta"):
                    pcm_chunks.append(base64.b64decode(event.get("delta", "")))
                elif event_type == "error":
                    raise RuntimeError(event.get("error", "Realtime speech generation failed"))
                elif event_type == "response.done":
                    status = event.get("response", {}).get("status")
                    if status != "completed":
                        raise RuntimeError(f"Realtime speech response ended with status: {status}")
                    break

        pcm = b"".join(pcm_chunks)
        if not pcm:
            raise RuntimeError("Realtime API returned no audio")

        with wave.open(audio_path, "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(24000)
            output.writeframes(pcm)

    def trigger_next_word_and_refocus(self, event=None):
        """Triggers next word action and refocuses answer entry"""
        self.next_word()
        self.answer_entry.focus_set()
        self.answer_entry.delete(0, tk.END)
        return "break"

    # === LISTENING COMPREHENSION FIXED METHODS ===

    def create_listening_comprehension(self):
        """Create the listening comprehension popup window - FIXED VERSION"""
        listen_comp_window = tk.Toplevel(self.root)
        listen_comp_window.title("Listening Comprehension")
        listen_comp_window.configure(bg="#222")
        listen_comp_window.geometry("400x300")
        listen_comp_window.transient(self.root)
        listen_comp_window.grab_set()
        
        # Center the window
        listen_comp_window.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (listen_comp_window.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (listen_comp_window.winfo_height() // 2)
        listen_comp_window.geometry(f"+{x}+{y}")
        
        # Main frame
        frame = tk.Frame(listen_comp_window, bg="#222")
        frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
        
        # Voice selection
        voice_label = tk.Label(frame, text="Select Voice:", bg="#222", fg="white")
        voice_label.pack(anchor=tk.W, pady=(0, 5))
        
        voice_var = tk.StringVar(value="alloy")
        voice_frame = tk.Frame(frame, bg="#222")
        voice_frame.pack(fill=tk.X, pady=(0, 15))
        
        voices = [("Alloy", "alloy"), ("Echo", "echo"), ("Fable", "fable"), 
                ("Onyx", "onyx"), ("Nova", "nova"), ("Shimmer", "shimmer")]
        
        for name, value in voices:
            rb = tk.Radiobutton(voice_frame, text=name, variable=voice_var, value=value,
                            bg="#222", fg="white", selectcolor="#444")
            rb.pack(side=tk.LEFT, padx=(0, 10))
        
        # Button frame
        btn_frame = tk.Frame(frame, bg="#222")
        btn_frame.pack(fill=tk.X, pady=20)
        
        def on_file_select():
            """Handle file selection for listening comprehension"""
            filename = filedialog.askopenfilename(
                title="Select German Text File",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if filename:
                try:
                    with open(filename, 'r', encoding='utf-8-sig') as file:
                        self.listening_comprehension_text = file.read()
                    
                    self.current_voice = voice_var.get()
                    listen_comp_window.destroy()
                    
                    # Start the listening comprehension flow
                    self.start_listening_comprehension_flow()
                    
                except Exception as e:
                    messagebox.showerror("Error", f"Could not read file: {e}")
            else:
                # User cancelled file selection - re-enable Prompt AI button
                self.ensure_prompt_ai_enabled()
                listen_comp_window.destroy()
        
        def on_cancel():
            """Handle cancel operation"""
            self.ensure_prompt_ai_enabled()
            listen_comp_window.destroy()

        def on_clipboard_select():
            """Use text currently in the clipboard for listening comprehension."""
            text = ""
            try:
                text = listen_comp_window.clipboard_get()
            except Exception:
                try:
                    text = self.root.clipboard_get()
                except Exception:
                    text = ""

            if not text or not text.strip():
                messagebox.showwarning("No Text", "Clipboard has no text to use for listening comprehension.", parent=listen_comp_window)
                return

            self.listening_comprehension_text = text
            self.current_voice = voice_var.get()
            listen_comp_window.destroy()
            self.start_listening_comprehension_flow()
        
        # Create buttons
        ttk.Button(btn_frame, text="Select Text File", 
                  style='SmallBlue.TButton',
                  command=on_file_select).pack(pady=5, fill=tk.X)
        
        ttk.Button(btn_frame, text="Search Internet for German Text", 
              style='SmallGreen.TButton',
              command=lambda: self.search_german_text(listen_comp_window, voice_var.get())).pack(pady=5, fill=tk.X)

        ttk.Button(btn_frame, text="Use Clipboard Text",
              style='SmallPurple.TButton',
              command=on_clipboard_select).pack(pady=5, fill=tk.X)

        ttk.Button(btn_frame, text="Cancel", 
              style='SmallRed.TButton',
              command=on_cancel).pack(pady=5, fill=tk.X)
        
        # Handle window close
        listen_comp_window.protocol("WM_DELETE_WINDOW", on_cancel)

    def start_listening_comprehension_flow(self):
        """Start the complete listening comprehension flow"""
        if not self.listening_comprehension_text:
            messagebox.showwarning("No Text", "No German text available.")
            return
        
        # Disable Prompt AI button during session
        if hasattr(self, 'prompt_ai_button'):
            self.prompt_ai_button.config(state="disabled")
        
        # Enable Evaluate Answer button
        if hasattr(self, 'eval_answer_btn'):
            self.eval_answer_btn.config(state="normal")
        
        self.listening_comprehension_active = True

        # Reset evaluation tracking
        self.evaluated_questions = set()
        
        # Show reading controls first
        self.show_reading_controls(
            self.listening_comprehension_text,
            "Listening Comprehension Text",
            self.current_voice
        )

    def show_reading_controls(self, text_content, source_name, voice):
        """Show reading controls window"""
        self.stop_reading()
        
        controls_window = tk.Toplevel(self.root)
        controls_window.title(f"Reading: {source_name}")
        controls_window.configure(bg="#222")
        controls_window.geometry("400x200")
        controls_window.transient(self.root)
        controls_window.attributes('-topmost', True)
        
        # Center window
        controls_window.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (controls_window.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (controls_window.winfo_height() // 2)
        controls_window.geometry(f"+{x}+{y}")
        
        # Content frame
        content_frame = tk.Frame(controls_window, bg="#222")
        content_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
        
        # UI elements
        source_label = tk.Label(content_frame, text=f"Source: {source_name}", 
                              bg="#222", fg="white", font=("Helvetica", 10, "bold"))
        source_label.pack(pady=(0, 10))
        
        status_label = tk.Label(content_frame, text="Ready to read", 
                              bg="#222", fg="lightgreen", font=("Helvetica", 9))
        status_label.pack(pady=(0, 10))
        
        progress_var = tk.DoubleVar()
        progress_bar = ttk.Progressbar(content_frame, variable=progress_var, maximum=100)
        progress_bar.pack(fill=tk.X, pady=(0, 15))
        
        button_frame = tk.Frame(content_frame, bg="#222")
        button_frame.pack(fill=tk.X)
        
        def on_reading_complete():
            """Handle reading completion"""
            controls_window.destroy()
            self.current_controls_window = None
            self.generate_listening_questions()
        
        play_button = ttk.Button(button_frame, text="Start Reading", 
                               style='SmallGreen.TButton',
                               command=lambda: self.start_reading_with_callback(
                                   text_content, play_button, pause_button, status_label, 
                                   progress_var, voice, on_reading_complete, controls_window))
        play_button.pack(side=tk.LEFT, padx=(0, 10))
        
        pause_button = ttk.Button(button_frame, text="Pause", 
                                style='SmallGoldBrown.TButton',
                                command=lambda: self.toggle_pause(pause_button, status_label),
                                state=tk.DISABLED)
        pause_button.pack(side=tk.LEFT, padx=(0, 10))
        
        stop_button = ttk.Button(button_frame, text="Exit",
                               style='SmallRed.TButton',
                               command=lambda: self.stop_reading_ui(controls_window, play_button, pause_button, status_label, progress_var))
        stop_button.pack(side=tk.LEFT)
        
        controls_window.protocol("WM_DELETE_WINDOW", 
                              lambda: self.stop_reading_ui(controls_window, play_button, pause_button, status_label, progress_var))
        
        self.current_controls_window = controls_window

    def start_reading_with_callback(self, text_content, play_button, pause_button, status_label, progress_var, voice, completion_callback, controls_window):
        """Start reading with completion callback"""
        self.toggle_reading(text_content, play_button, pause_button, status_label, progress_var, voice)
        
        def check_reading_complete():
            if not controls_window.winfo_exists():
                return
            if not self.is_reading:
                completion_callback()
            else:
                self.root.after(1000, check_reading_complete)
        
        check_reading_complete()

    def create_translation_listen_popup(self):
        """Popup to choose to listen to a translation file or the Translation Box content."""
        popup = tk.Toplevel(self.root)
        popup.title("Listen to Translation")
        popup.configure(bg="#222")
        popup.geometry("380x180")
        popup.transient(self.root)
        popup.grab_set()

        # Center
        popup.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")

        tk.Label(popup, text="Listen to Translation", bg="#222", fg="white", font=("Helvetica", 11, "bold")).pack(pady=(10, 5))

        # Buttons frame
        btn_frame = tk.Frame(popup, bg="#222")
        btn_frame.pack(fill=tk.X, padx=20, pady=10)

        def choose_file():
            filename = filedialog.askopenfilename(title="Select translation file", filetypes=[("Translation files", "*_TRA.txt"), ("Text files", "*.txt"), ("All files", "*.*")], parent=popup)
            if filename:
                try:
                    with open(filename, 'r', encoding='utf-8-sig') as f:
                        text = f.read()
                    popup.destroy()
                    # Use current voice if available
                    voice = getattr(self, 'current_voice', 'alloy')
                    self.speak_text(text, voice)
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to read file: {e}", parent=popup)

        def read_from_box():
            text = self.translation_textbox.get(1.0, tk.END).strip()
            if not text:
                messagebox.showwarning("No Text", "Translation Box is empty.", parent=popup)
                return
            popup.destroy()
            voice = getattr(self, 'current_voice', 'alloy')
            self.speak_text(text, voice)

        def on_cancel():
            popup.destroy()

        ttk.Button(btn_frame, text="Select _TRA.txt File", style='SmallBlue.TButton', command=choose_file).pack(pady=6, fill=tk.X)
        ttk.Button(btn_frame, text="Read from Translation Box", style='SmallGreen.TButton', command=read_from_box).pack(pady=6, fill=tk.X)
        ttk.Button(btn_frame, text="Cancel", style='SmallRed.TButton', command=on_cancel).pack(pady=6, fill=tk.X)

        popup.protocol("WM_DELETE_WINDOW", on_cancel)

    def generate_listening_questions(self):
        """Generate comprehension questions based on the German text"""
        try:
            prompt = f"""
            Basierend auf dem folgenden deutschen Text, erstelle 3-5 Verständnisfragen auf Deutsch.
            Die Fragen sollten das Hörverständnis testen und für Deutschlernende geeignet sein.
            
            WICHTIG: Gib die Fragen in diesem Format zurück:
            
            FRAGE 1: [Hier kommt die erste Frage]
            FRAGE 2: [Hier kommt die zweite Frage]
            FRAGE 3: [Hier kommt die dritte Frage]
            
            Text:
            {self.listening_comprehension_text}
            
            Stelle sicher, dass jede Frage mit "FRAGE X:" beginnt.
            """
            
            response = self.client.chat.completions.create(
                model="gpt-5.5",
                messages=[{"role": "user", "content": prompt}],
                # temperature=0.7,
            )
            
            questions_text = response.choices[0].message.content.strip()
            self.parse_questions(questions_text)
            self.start_question_session()
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not generate questions: {e}")

    def parse_questions(self, questions_text):
        """Parse questions from AI response"""
        questions = []
        lines = questions_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if line.startswith('FRAGE') and ':' in line:
                question = line.split(':', 1)[1].strip()
                if question:
                    questions.append(question)
        
        # Fallback if no questions found
        if not questions:
            questions = [
                "Was ist die Hauptidee des Textes?",
                "Welche wichtigen Informationen wurden erwähnt?",
                "Was können Sie über das Thema sagen?"
            ]
        
        self.current_questions = questions
        self.total_listening_questions = len(questions)
        self.current_question_index = 0
        self.listening_score = 0

    def start_question_session(self):
        """Start the question answering session"""
        if not self.current_questions:
            messagebox.showwarning("No Questions", "No questions were generated.")
            return
        # If Translation Box already has content, ask user whether to save it
        existing_translation = self.translation_textbox.get(1.0, tk.END).strip()
        if existing_translation:
            prompt = "Translation Box contains text. Save current content before replacing?"
            choice = messagebox.askyesnocancel("Translation Box Not Empty", prompt, parent=self.root)
            if choice is None:
                # User cancelled - abort
                return
            elif choice:
                # User chose to save first
                try:
                    self.save_translation()
                except Exception as e:
                    messagebox.showerror("Save Error", f"Failed to save translation: {e}", parent=self.root)

        # Display first question in translation box
        self.translation_textbox.delete(1.0, tk.END)
        self.translation_textbox.insert(tk.END, "Answer these questions in German:\n\n")
        
        for i, question in enumerate(self.current_questions, 1):
            self.translation_textbox.insert(tk.END, f"{i}. {question}\n")
        
        # Instructions in input box
        self.input_textbox.delete(1.0, tk.END)
        self.input_textbox.insert(tk.END, "Type your answers to the questions here, one after another. Click 'Eval.Answer' after each answer.")
        # Note: Do NOT save the inserted comprehension questions to the translation file.
        # Only the user's pre-existing translation will be saved earlier if they chose to.

    def handle_listening_answer(self):
        """Handle answer evaluation for listening comprehension"""
        if not self.current_questions:
            self.prompt_inputbox()
            return
        
        user_answer = self.input_textbox.get(1.0, tk.END).strip()
        
        if not user_answer:
            messagebox.showwarning("No Answer", "Please type your answer before submitting.")
            return
        
        if self.current_question_index in self.evaluated_questions:
            messagebox.showinfo("Already Evaluated", "This question has already been evaluated. Please proceed to next question.")
            return
        
        self.evaluate_listening_answer(user_answer)
        self.evaluated_questions.add(self.current_question_index)
        
        # Move to next question or end session
        self.current_question_index += 1
        if self.current_question_index >= len(self.current_questions):
            self.end_listening_comprehension_session()
        else:
            messagebox.showinfo("Next Question", f"Please answer question {self.current_question_index + 1}")

    def evaluate_listening_answer(self, user_answer):
        """Evaluate listening comprehension answer"""
        try:
            current_question = self.current_questions[self.current_question_index]
            
            prompt = f"""
            Evaluate this German language answer:

            QUESTION: {current_question}
            ANSWER: {user_answer}

            Provide evaluation in this format:
            SCORE: X/5
            FEEDBACK: [Your feedback in German]
            CORRECTION: [Corrected version if needed, otherwise empty]
            """
            
            response = self.client.chat.completions.create(
                model="gpt-5.5",
                messages=[{"role": "user", "content": prompt}],
            )
            
            evaluation = response.choices[0].message.content.strip()
            self.display_evaluation(evaluation, user_answer, current_question)
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not evaluate answer: {e}")

    def display_evaluation(self, evaluation, user_answer, question):
        """Display evaluation results"""
        self.ai_responses_textbox.insert(tk.END, f"\n{'='*50}\n")
        self.ai_responses_textbox.insert(tk.END, f"QUESTION: {question}\n")
        self.ai_responses_textbox.insert(tk.END, f"YOUR ANSWER: {user_answer}\n")
        self.ai_responses_textbox.insert(tk.END, f"EVALUATION:\n{evaluation}\n")
        self.ai_responses_textbox.see(tk.END)

    def end_listening_comprehension_session(self):
        """End the listening comprehension session"""
        self.reset_listening_comprehension_state()
        messagebox.showinfo("Session Complete", "All questions have been evaluated!")

    def reset_listening_comprehension_state(self):
        """Restore the prompt controls and clear listening comprehension state."""
        if hasattr(self, 'eval_answer_btn'):
            self.eval_answer_btn.config(state="disabled")
        if hasattr(self, 'prompt_ai_button'):
            self.prompt_ai_button.config(state="normal")

        self.listening_comprehension_active = False
        self.current_questions = []
        self.evaluated_questions = set()
        self.current_question_index = 0

    def cancel_listening_comprehension(self):
        """Cancel an active listening session and restore the prompt controls."""
        controls_window = getattr(self, 'current_controls_window', None)
        if self.listening_comprehension_active:
            self.stop_reading()
        if controls_window is not None and controls_window.winfo_exists():
            controls_window.destroy()
        self.current_controls_window = None
        self.reset_listening_comprehension_state()

    # === READING COMPREHENSION METHODS ===

    def parse_reading_questions(self, questions_text):
        """Parse generated reading comprehension questions into a list."""
        questions = []
        lines = questions_text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if (line.lower().startswith('frage') or line.lower().startswith('question')) and ':' in line:
                q = line.split(':', 1)[1].strip()
                if q:
                    # Remove leading numbers like "1. ", "2. ", etc.
                    q = re.sub(r'^\d+\.\s*', '', q)
                    questions.append(q)
            else:
                # Accept bare lines as questions, but remove leading numbers
                q = re.sub(r'^\d+\.\s*', '', line)
                if q:
                    questions.append(q)

        if not questions:
            questions = [
                "Was ist die Hauptidee des Textes?",
                "Nenne zwei wichtige Details aus dem Text.",
                "Welche Schlussfolgerung kann man aus dem Text ziehen?"
            ]

        self.reading_questions = questions
        self.current_reading_question_index = 0
        self.reading_questions_generated = True

    def start_reading_comprehension_session(self):
        """Begin a reading-comprehension question-evaluation session."""
        if not self.reading_questions:
            messagebox.showwarning("No Questions", "No reading comprehension questions available.")
            return

        # Store the current study text for session saving
        self.current_study_text_for_session = self.study_textbox.get(1.0, tk.END).strip()

        # If Translation Box already has content, ask user whether to save it
        existing_translation = self.translation_textbox.get(1.0, tk.END).strip()
        if existing_translation:
            prompt = "Translation Box contains text. Save current content before replacing?"
            choice = messagebox.askyesnocancel("Translation Box Not Empty", prompt, parent=self.root)
            if choice is None:
                return
            elif choice:
                try:
                    self.save_translation()
                except Exception as e:
                    messagebox.showerror("Save Error", f"Failed to save translation: {e}", parent=self.root)

        # Display questions in Translation Box
        self.translation_textbox.delete(1.0, tk.END)
        self.translation_textbox.insert(tk.END, "Answer these questions in German:\n\n")
        for i, q in enumerate(self.reading_questions, 1):
            self.translation_textbox.insert(tk.END, f"{i}. {q}\n")

        # Instructions for the user
        self.input_textbox.delete(1.0, tk.END)
        self.input_textbox.insert(tk.END, "Type your answer to the current question here. Click 'Eval.Answer' after each answer.")

        # Disable Prompt AI and enable Eval.Answer
        if hasattr(self, 'prompt_ai_button'):
            self.prompt_ai_button.config(state="disabled")
        if hasattr(self, 'eval_answer_btn'):
            self.eval_answer_btn.config(state="normal")

        # Create an End Reading button near prompt controls so user can finish session
        try:
            parent = self.prompt_ai_button.master
            if not hasattr(self, 'end_reading_btn') or not getattr(self, 'end_reading_btn'):
                self.end_reading_btn = ttk.Button(parent, text="End Reading", style='SmallRed.TButton', command=self.end_reading_comprehension_session)
                self.end_reading_btn.pack(side='left', padx=3, pady=3)
        except Exception:
            pass

        self.reading_comprehension_active = True
        self.evaluated_questions = set()

    def handle_evaluation(self):
        """Unified handler for Eval.Answer that dispatches to reading or listening flows."""
        if getattr(self, 'reading_comprehension_active', False):
            self.handle_reading_answer()
        elif getattr(self, 'current_questions', None):
            self.handle_listening_answer()
        else:
            # Default behaviour: send prompt to AI
            self.prompt_inputbox()

    def handle_reading_answer(self):
        """Evaluate the user's answer for the current reading question."""
        if not self.reading_questions:
            self.prompt_inputbox()
            return

        idx = self.current_reading_question_index
        user_answer = self.input_textbox.get(1.0, tk.END).strip()
        if not user_answer:
            messagebox.showwarning("No Answer", "Please type your answer before submitting.")
            return

        if idx in self.evaluated_questions:
            messagebox.showinfo("Already Evaluated", "This question has already been evaluated. Please proceed to next question.")
            return

        # Build evaluation prompt using Study Text as context
        current_question = self.reading_questions[idx]
        study_text = self.study_textbox.get(1.0, tk.END).strip()

        try:
            prompt = f"""
            Evaluate this German language answer in the context of the provided Study Text.

            STUDY TEXT:
            {study_text}

            QUESTION: {current_question}
            ANSWER: {user_answer}

            Provide evaluation in this format:
            SCORE: X/5
            FEEDBACK: [Your feedback in German]
            CORRECTION: [Corrected version if needed]
            """

            response = self.client.chat.completions.create(
                model="gpt-5.5",
                messages=[{"role": "user", "content": prompt}],
            )

            evaluation = response.choices[0].message.content.strip()
            self.display_evaluation(evaluation, user_answer, current_question)

            # Mark evaluated and advance
            self.evaluated_questions.add(idx)
            self.current_reading_question_index += 1

            if self.current_reading_question_index >= len(self.reading_questions):
                self.end_reading_comprehension_session()
            else:
                self.show_next_question_popup()

        except Exception as e:
            messagebox.showerror("Error", f"Could not evaluate answer: {e}")

    def show_next_question_popup(self):
        """Modal popup informing user to proceed to next question and focusing input."""
        popup = tk.Toplevel(self.root)
        popup.transient(self.root)
        popup.grab_set()
        popup.title("Next Question")
        popup.configure(bg="#222")
        popup.geometry("300x120")

        popup.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")

        tk.Label(popup, text=f"Proceed to question {self.current_reading_question_index + 1}", bg="#222", fg="white").pack(pady=(20, 10))
        def on_next():
            popup.destroy()
            # Clear input box and focus for next answer
            try:
                self.input_textbox.delete(1.0, tk.END)
                self.input_textbox.focus_set()
            except Exception:
                pass

        ttk.Button(popup, text="Next", style='SmallGreen.TButton', command=on_next).pack(pady=5)

    def end_reading_comprehension_session(self):
        """End the reading comprehension session and restore UI state."""
        # Save progress before clearing if session had any activity
        if self.reading_comprehension_active and (self.reading_questions or self.evaluated_questions):
            self.save_reading_session()
            messagebox.showinfo("Progress Saved", "Your progress has been saved. You can resume it later.")

        # Disable Eval button, enable Prompt AI
        try:
            if hasattr(self, 'eval_answer_btn'):
                self.eval_answer_btn.config(state="disabled")
            if hasattr(self, 'prompt_ai_button'):
                self.prompt_ai_button.config(state="normal")
        except Exception:
            pass

        # Destroy End button if present
        try:
            if hasattr(self, 'end_reading_btn') and getattr(self, 'end_reading_btn'):
                self.end_reading_btn.destroy()
                self.end_reading_btn = None
        except Exception:
            pass

        # Clear session state
        self.reading_comprehension_active = False
        self.reading_questions = []
        self.current_reading_question_index = 0
        self.reading_questions_generated = False
        self.evaluated_questions = set()

        messagebox.showinfo("Session Complete", "Reading comprehension session ended.")

    # === READING SESSION PERSISTENCE METHODS ===

    def save_reading_session(self):
        """Save current reading comprehension session to a JSON file."""
        try:
            # Get user answers from input box
            user_answers = {}
            for idx in self.evaluated_questions:
                if idx < len(self.reading_questions):
                    # Store the question and mark it as evaluated
                    user_answers[str(idx)] = {"evaluated": True}

            session_data = {
                "timestamp": datetime.now().isoformat(),
                "study_text": self.current_study_text_for_session,
                "questions": self.reading_questions,
                "evaluated_question_indices": sorted(list(self.evaluated_questions)),
                "current_question_index": self.current_reading_question_index,
                "user_answers": user_answers
            }

            # Create filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"session_{timestamp}.json"
            filepath = os.path.join(self.reading_session_dir, filename)

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, ensure_ascii=False, indent=2)

            self.current_reading_session_file = filepath
            print(f"Reading session saved to {filepath}")

        except Exception as e:
            print(f"Error saving reading session: {e}")

    def load_reading_session(self, filepath):
        """Load a saved reading comprehension session from JSON file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                session_data = json.load(f)

            # Restore session state
            self.current_study_text_for_session = session_data.get("study_text", "")
            self.reading_questions = session_data.get("questions", [])
            self.current_reading_question_index = session_data.get("current_question_index", 0)
            self.evaluated_questions = set(session_data.get("evaluated_question_indices", []))
            self.current_reading_session_file = filepath

            return True

        except Exception as e:
            print(f"Error loading reading session: {e}")
            messagebox.showerror("Load Error", f"Could not load saved session: {e}")
            return False

    def has_saved_session(self):
        """Check if a saved reading session exists."""
        try:
            files = os.listdir(self.reading_session_dir)
            json_files = [f for f in files if f.endswith('.json')]
            return len(json_files) > 0
        except Exception:
            return False

    def get_latest_saved_session(self):
        """Get the path to the most recent saved session file."""
        try:
            files = os.listdir(self.reading_session_dir)
            json_files = [f for f in files if f.endswith('.json')]
            if not json_files:
                return None
            json_files.sort(reverse=True)  # Most recent first
            return os.path.join(self.reading_session_dir, json_files[0])
        except Exception:
            return None

    def resume_reading_session(self):
        """Resume a saved reading comprehension session."""
        latest_session = self.get_latest_saved_session()

        if not latest_session:
            messagebox.showwarning("No Session", "No saved reading session found.")
            return

        # Load the session data to display info
        try:
            with open(latest_session, 'r', encoding='utf-8') as f:
                session_data = json.load(f)

            timestamp = session_data.get("timestamp", "Unknown")
            evaluated_count = len(session_data.get("evaluated_question_indices", []))
            total_questions = len(session_data.get("questions", []))
            current_idx = session_data.get("current_question_index", 0)

            # Show confirmation dialog
            info_msg = (f"Resume saved session?\n\n"
                       f"Saved: {timestamp}\n"
                       f"Progress: {evaluated_count}/{total_questions} questions answered\n"
                       f"Next question: #{current_idx + 1}")

            if messagebox.askyesno("Resume Session", info_msg, parent=self.root):
                if self.load_reading_session(latest_session):
                    # Update study text box with the saved study text
                    self.study_textbox.delete(1.0, tk.END)
                    self.study_textbox.insert(tk.END, self.current_study_text_for_session)

                    # Restore the reading comprehension UI state
                    self.start_reading_comprehension_session()
                    messagebox.showinfo("Session Resumed", "Your reading comprehension session has been restored.")

        except Exception as e:
            messagebox.showerror("Error", f"Could not resume session: {e}")

    def clear_saved_session(self):
        """Clear the most recent saved session."""
        latest_session = self.get_latest_saved_session()

        if not latest_session:
            messagebox.showwarning("No Session", "No saved reading session found to clear.")
            return

        try:
            with open(latest_session, 'r', encoding='utf-8') as f:
                session_data = json.load(f)

            timestamp = session_data.get("timestamp", "Unknown")

            if messagebox.askyesno("Clear Session", f"Delete saved session from {timestamp}?", parent=self.root):
                os.remove(latest_session)
                messagebox.showinfo("Cleared", "Saved session has been deleted.")

        except Exception as e:
            messagebox.showerror("Error", f"Could not clear session: {e}")

    # === TEXT-TO-SPEECH METHODS ===

    def toggle_reading(self, text_content, play_button, pause_button, status_label, progress_var, voice):
        """Start or resume reading"""
        if not self.is_reading:
            self.is_reading = True
            self.reading_paused = False
            play_button.config(state=tk.DISABLED)
            pause_button.config(state=tk.NORMAL)
            status_label.config(text="Reading...", fg="lightgreen")
            progress_var.set(0)
            
            self.reading_thread = threading.Thread(
                target=self.read_text,
                args=(text_content, status_label, progress_var, play_button, pause_button, voice),
                daemon=True
            )
            self.reading_thread.start()
        elif self.reading_paused:
            self.reading_paused = False
            pygame.mixer.music.unpause()
            pause_button.config(text="Pause")
            status_label.config(text="Reading...", fg="lightgreen")

    def read_text(self, text_content, status_label, progress_var, play_button, pause_button, voice):
        """Read text using TTS"""
        try:
            # Helper: split into manageable chunks to avoid API length limits
            def chunk_text_local(text, max_chars=4000):
                import re
                if not text:
                    return []
                if len(text) <= max_chars:
                    return [text]
                # Split on sentence boundaries if possible
                sentences = re.split(r'(?<=[\.\!\?])\s+', text)
                chunks = []
                current = ""
                for s in sentences:
                    if len(current) + len(s) + 1 <= max_chars:
                        current = (current + " " + s).strip()
                    else:
                        if current:
                            chunks.append(current)
                        # If single sentence too long, hard-split it
                        if len(s) > max_chars:
                            for i in range(0, len(s), max_chars):
                                chunks.append(s[i:i+max_chars])
                            current = ""
                        else:
                            current = s
                if current:
                    chunks.append(current)
                return chunks

            def generate_audio_files_for_text(text, voice, max_chars=4000):
                audio_files = []
                chunks = chunk_text_local(text, max_chars=max_chars)
                if not chunks:
                    return audio_files
                for idx, chunk in enumerate(chunks):
                    with tempfile.NamedTemporaryFile(suffix=f'_{idx}.wav', delete=False) as temp_audio:
                        audio_path = temp_audio.name
                    try:
                        try:
                            self.generate_realtime_audio_file(chunk, voice, audio_path)
                        except Exception as realtime_error:
                            print(f"Realtime TTS failed; using gTTS fallback: {realtime_error}")
                            try:
                                tts = gTTS(text=chunk, lang='de', slow=False)
                                mp3_path = os.path.splitext(audio_path)[0] + ".mp3"
                                tts.save(mp3_path)
                                os.unlink(audio_path)
                                audio_path = mp3_path
                            except Exception:
                                raise
                        audio_files.append(audio_path)
                    except Exception as e:
                        # Cleanup any generated files so far
                        for f in audio_files:
                            try:
                                os.unlink(f)
                            except Exception:
                                pass
                        raise
                return audio_files

            # Generate audio files (chunks)
            audio_files = generate_audio_files_for_text(text_content, voice)

            # Play audio files sequentially and respect pause/resume
            total_chars = max(1, len(text_content))
            played_chars = 0
            for audio_file in audio_files:
                if not self.is_reading:
                    break
                if pygame.mixer.music.get_busy():
                    pygame.mixer.music.stop()
                pygame.mixer.music.load(audio_file)
                pygame.mixer.music.play()

                # Wait while this chunk plays (respect pause)
                while (pygame.mixer.music.get_busy() or self.reading_paused) and self.is_reading:
                    if self.reading_paused:
                        time.sleep(0.1)
                        continue
                    # Update progress estimate based on characters
                    # We approximate chunk contribution by file size / char ratio
                    played_chars += max(1, len(text_content) // max(1, len(audio_files)))
                    percent = min(100.0, (played_chars / total_chars) * 100.0)
                    self.safe_ui_update(progress_var, "set", percent)
                    time.sleep(0.1)

            # Cleanup generated chunk files
            for f in audio_files:
                try:
                    os.unlink(f)
                except Exception:
                    pass

            # Update UI when finished
            if self.is_reading:
                self.safe_ui_update(status_label, "config", text="Finished", fg="lightgreen")

        except Exception as e:
            print(f"Error in read_text: {e}")
            self.safe_ui_update(status_label, "config", text=f"Error: {str(e)}", fg="red")
        finally:
            self.is_reading = False
            self.reading_paused = False
            self.safe_ui_update(play_button, "config", state=tk.NORMAL)
            self.safe_ui_update(pause_button, "config", state=tk.DISABLED, text="Pause")

    def safe_ui_update(self, widget, method, *args, **kwargs):
        """Safely update UI elements from threads"""
        try:
            if hasattr(widget, 'winfo_exists') and widget.winfo_exists():
                if method == "config":
                    widget.config(**kwargs)
                elif method == "set":
                    widget.set(*args)
        except Exception as e:
            print(f"UI update failed: {e}")

    def safe_cleanup_audio_file(self, audio_file):
        """Safely cleanup audio files"""
        if not audio_file or not os.path.exists(audio_file):
            return
        try:
            os.unlink(audio_file)
        except Exception as e:
            print(f"Cleanup failed for {audio_file}: {e}")

    def toggle_pause(self, pause_button, status_label):
        """Pause or resume reading"""
        if self.is_reading and not self.reading_paused:
            self.reading_paused = True
            pygame.mixer.music.pause()
            pause_button.config(text="Resume")
            status_label.config(text="Paused", fg="yellow")
        elif self.is_reading and self.reading_paused:
            self.reading_paused = False
            pygame.mixer.music.unpause()
            pause_button.config(text="Pause")
            status_label.config(text="Reading...", fg="lightgreen")

    def stop_reading_ui(self, controls_window, play_button, pause_button, status_label, progress_var):
        """Exit reading controls and cancel the listening comprehension session."""
        self.stop_reading()
        progress_var.set(0)
        status_label.config(text="Stopped", fg="red")
        play_button.config(state=tk.NORMAL)
        pause_button.config(state=tk.DISABLED, text="Pause")
        controls_window.destroy()
        if getattr(self, 'current_controls_window', None) is controls_window:
            self.current_controls_window = None
        self.reset_listening_comprehension_state()

    def stop_reading(self):
        """Stop reading completely"""
        self.is_reading = False
        self.reading_paused = False
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()

    # === SIMPLE LISTEN-ONLY FUNCTIONALITY ===

    def create_listen_functionality(self):
        """Create popup for text-to-speech only (no comprehension questions)"""
        listen_window = tk.Toplevel(self.root)
        listen_window.title("Listen to Text")
        listen_window.configure(bg="#222")
        listen_window.geometry("400x300")
        
        # Voice selection
        tk.Label(listen_window, text="Select Voice:", bg="#222", fg="white").pack(pady=10)
        
        voice_var = tk.StringVar(value="alloy")
        voice_frame = tk.Frame(listen_window, bg="#222")
        voice_frame.pack(pady=10)
        
        for voice in ["alloy", "echo", "fable", "onyx", "nova"]:
            tk.Radiobutton(voice_frame, text=voice.capitalize(), variable=voice_var, 
                         value=voice, bg="#222", fg="white").pack(side=tk.LEFT, padx=5)
        
        # Button functions
        def listen_from_file():
            filename = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
            if filename:
                try:
                    with open(filename, 'r', encoding='utf-8') as file:
                        text = file.read()
                    self.speak_text(text, voice_var.get())
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to read file: {str(e)}")
        
        def listen_from_study_box():
            text = self.study_textbox.get(1.0, tk.END).strip()
            if text:
                self.speak_text(text, voice_var.get())
            else:
                messagebox.showwarning("No Text", "Study Text Box is empty.")

        def listen_from_clipboard():
            """Read text from clipboard and speak it."""
            text = ""
            try:
                # Try popup window clipboard first
                text = listen_window.clipboard_get()
            except Exception:
                try:
                    # Fallback to root clipboard
                    text = self.root.clipboard_get()
                except Exception:
                    text = ""

            if text and text.strip():
                self.speak_text(text, voice_var.get())
            else:
                messagebox.showwarning("No Text", "Clipboard has no text to read.")
        
        # Buttons
        btn_frame = tk.Frame(listen_window, bg="#222")
        btn_frame.pack(pady=20)

        ttk.Button(btn_frame, text="Load TXT File", 
              style='SmallBlue.TButton',
              command=listen_from_file).pack(pady=5, fill=tk.X)
        ttk.Button(btn_frame, text="Read from Study Text Box", 
              style='SmallGreen.TButton',
              command=listen_from_study_box).pack(pady=5, fill=tk.X)
        ttk.Button(btn_frame, text="Read from Clipboard",
              style='SmallPurple.TButton',
              command=listen_from_clipboard).pack(pady=5, fill=tk.X)
        ttk.Button(btn_frame, text="Cancel", 
              style='SmallRed.TButton',
              command=listen_window.destroy).pack(pady=5, fill=tk.X)

    def speak_text(self, text, voice="alloy", should_continue=None):
        """Speak text using TTS"""
        try:
            # If text is short, use direct generation. For long text, split into chunks.
            def chunk_text_local(text, max_chars=4000):
                import re
                if not text:
                    return []
                if len(text) <= max_chars:
                    return [text]
                sentences = re.split(r'(?<=[\.\!\?])\s+', text)
                chunks = []
                current = ""
                for s in sentences:
                    if len(current) + len(s) + 1 <= max_chars:
                        current = (current + " " + s).strip()
                    else:
                        if current:
                            chunks.append(current)
                        if len(s) > max_chars:
                            for i in range(0, len(s), max_chars):
                                chunks.append(s[i:i+max_chars])
                            current = ""
                        else:
                            current = s
                if current:
                    chunks.append(current)
                return chunks

            def generate_audio_files_for_text(text, voice, max_chars=4000):
                audio_files = []
                chunks = chunk_text_local(text, max_chars=max_chars)
                if not chunks:
                    return audio_files
                for idx, chunk in enumerate(chunks):
                    with tempfile.NamedTemporaryFile(suffix=f'_{idx}.wav', delete=False) as temp_audio:
                        audio_path = temp_audio.name
                    try:
                        try:
                            self.generate_realtime_audio_file(chunk, voice, audio_path)
                        except Exception as realtime_error:
                            print(f"Realtime TTS failed; using gTTS fallback: {realtime_error}")
                            try:
                                tts = gTTS(text=chunk, lang='de', slow=False)
                                mp3_path = os.path.splitext(audio_path)[0] + ".mp3"
                                tts.save(mp3_path)
                                os.unlink(audio_path)
                                audio_path = mp3_path
                            except Exception:
                                raise
                        audio_files.append(audio_path)
                    except Exception:
                        for f in audio_files:
                            try:
                                os.unlink(f)
                            except Exception:
                                pass
                        raise
                return audio_files

            # Generate and play in a background thread so UI isn't blocked
            def generate_and_play():
                try:
                    files = generate_audio_files_for_text(text, voice)
                    for f in files:
                        if should_continue is not None and not should_continue():
                            break
                        if pygame.mixer.music.get_busy():
                            pygame.mixer.music.stop()
                        pygame.mixer.music.load(f)
                        pygame.mixer.music.play()
                        while pygame.mixer.music.get_busy() and (should_continue is None or should_continue()):
                            time.sleep(0.1)
                        if should_continue is not None and not should_continue():
                            pygame.mixer.music.stop()
                    # cleanup
                    for f in files:
                        try:
                            os.unlink(f)
                        except Exception:
                            pass
                except Exception as e:
                    try:
                        messagebox.showerror("TTS Error", f"Failed to generate speech: {str(e)}")
                    except Exception:
                        print(f"TTS Error: {e}")

            threading.Thread(target=generate_and_play, daemon=True).start()

        except Exception as e:
            messagebox.showerror("TTS Error", f"Failed to generate speech: {str(e)}")

    def show_dictation_source_popup(self):
        """Choose the text source for a sentence-by-sentence dictation."""
        popup = tk.Toplevel(self.root)
        popup.title("Dictation Source")
        popup.configure(bg="#222")
        popup.geometry("420x210")
        popup.transient(self.root)
        popup.grab_set()

        tk.Label(
            popup,
            text="Choose the text for dictation:",
            bg="#222",
            fg="white",
            font=("Arial", 11, "bold")
        ).pack(pady=(18, 12))

        def use_study_text():
            text = self.study_textbox.get("1.0", tk.END).strip()
            if not text:
                messagebox.showwarning("No Text", "Study Text Box is empty.", parent=popup)
                return
            popup.destroy()
            self.start_dictation(text)

        def load_file():
            filename = filedialog.askopenfilename(
                parent=popup,
                title="Select text for dictation",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if not filename:
                return
            try:
                with open(filename, "r", encoding="utf-8-sig") as file:
                    text = file.read().strip()
                if not text:
                    messagebox.showwarning("No Text", "The selected file is empty.", parent=popup)
                    return
                self.study_textbox.delete("1.0", tk.END)
                self.study_textbox.insert(tk.END, text)
                popup.destroy()
                self.start_dictation(text)
            except Exception as error:
                messagebox.showerror("Load Error", f"Could not load the selected file: {error}", parent=popup)

        button_frame = tk.Frame(popup, bg="#222")
        button_frame.pack(fill=tk.X, padx=25, pady=8)
        ttk.Button(
            button_frame,
            text="Use Study Text Box",
            style="SmallBlue.TButton",
            command=use_study_text
        ).pack(fill=tk.X, pady=4)
        ttk.Button(
            button_frame,
            text="Select Text File",
            style="SmallGreen.TButton",
            command=load_file
        ).pack(fill=tk.X, pady=4)
        ttk.Button(
            button_frame,
            text="Cancel",
            style="SmallRed.TButton",
            command=popup.destroy
        ).pack(fill=tk.X, pady=4)

        popup.protocol("WM_DELETE_WINDOW", popup.destroy)

    def start_dictation(self, text):
        """Prepare sentence-by-sentence dictation controls."""
        self.stop_dictation_playback()
        self.dictation_sentences = [
            sentence.strip()
            for sentence in re.split(r"(?<=[.!?])\s+|\n+", text)
            if sentence.strip()
        ]
        if not self.dictation_sentences:
            messagebox.showwarning("No Sentences", "No sentences were found for dictation.", parent=self.root)
            return

        self.dictation_index = 0
        self.dictation_active = False
        self.show_dictation_controls()

    def show_dictation_controls(self):
        """Display controls for starting and advancing the dictation."""
        controls = tk.Toplevel(self.root)
        self.dictation_controls_window = controls
        controls.title("Dictation")
        controls.configure(bg="#222")
        controls.update_idletasks()
        width = 300
        height = 340
        root_x = self.root.winfo_rootx()
        root_y = self.root.winfo_rooty()
        offset_x = round(self.root.winfo_fpixels("3c"))
        x = root_x + (self.root.winfo_width() - width) // 2 + offset_x
        y = root_y + (self.root.winfo_height() - height) // 2
        controls.geometry(f"{width}x{height}+{x}+{y}")
        controls.transient(self.root)
        controls.grab_set()

        status_label = tk.Label(
            controls,
            text=f"Ready: sentence 1 of {len(self.dictation_sentences)}",
            bg="#222",
            fg="white",
            font=("Arial", 10)
        )
        status_label.pack(pady=(16, 10))

        button_frame = tk.Frame(controls, bg="#222")
        button_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 14))

        start_button = ttk.Button(
            button_frame,
            text="Start",
            style="DictationStart.TButton",
            command=lambda: self.start_dictation_sentence(status_label, start_button, next_button)
        )
        start_button.pack(fill=tk.X, pady=3)

        repeat_button = ttk.Button(
            button_frame,
            text="Repeat",
            style="DictationRepeat.TButton",
            command=lambda: self.repeat_dictation_sentence(status_label, start_button, next_button)
        )
        repeat_button.pack(fill=tk.X, pady=3)

        next_button = ttk.Button(
            button_frame,
            text="Next",
            style="DictationNext.TButton",
            command=lambda: self.next_dictation_sentence(status_label, start_button, next_button)
        )
        next_button.pack(fill=tk.X, pady=3)

        cancel_button = ttk.Button(
            button_frame,
            text="Cancel",
            style="DictationCancel.TButton",
            command=self.cancel_dictation
        )
        cancel_button.pack(fill=tk.X, pady=3)

        stop_button = ttk.Button(
            button_frame,
            text="Stop",
            style="DictationStop.TButton",
            command=lambda: self.stop_dictation(status_label, start_button, next_button)
        )
        stop_button.pack(fill=tk.X, pady=3)

        controls.protocol("WM_DELETE_WINDOW", self.cancel_dictation)

    def start_dictation_sentence(self, status_label, start_button, next_button):
        """Start dictating the current sentence."""
        if self.dictation_active:
            return
        self.dictation_active = True
        start_button.config(state=tk.DISABLED)
        next_button.config(state=tk.NORMAL)
        status_label.config(text=f"Dictating sentence {self.dictation_index + 1} of {len(self.dictation_sentences)}")
        self.read_dictation_sentence()

    def read_dictation_sentence(self):
        """Read the current dictation sentence with cancellable playback."""
        self.stop_dictation_playback()
        self.dictation_playback_id += 1
        playback_id = self.dictation_playback_id
        sentence = self.dictation_sentences[self.dictation_index]
        self.speak_text(
            sentence,
            "alloy",
            should_continue=lambda: (
                self.dictation_active and self.dictation_playback_id == playback_id
            )
        )

    def repeat_dictation_sentence(self, status_label, start_button, next_button):
        """Replay the current sentence without advancing the dictation index."""
        if not self.dictation_sentences:
            return
        self.dictation_active = True
        start_button.config(state=tk.DISABLED)
        next_button.config(state=tk.NORMAL)
        status_label.config(text=f"Dictating sentence {self.dictation_index + 1} of {len(self.dictation_sentences)}")
        self.read_dictation_sentence()

    def stop_dictation(self, status_label, start_button, next_button):
        """Stop playback while keeping the current sentence available."""
        self.dictation_active = False
        self.stop_dictation_playback()
        start_button.config(state=tk.NORMAL)
        next_button.config(state=tk.NORMAL)
        status_label.config(text=f"Stopped at sentence {self.dictation_index + 1} of {len(self.dictation_sentences)}")

    def next_dictation_sentence(self, status_label, start_button, next_button):
        """Advance to and read the next sentence."""
        if not self.dictation_active:
            self.start_dictation_sentence(status_label, start_button, next_button)
            return
        if self.dictation_index >= len(self.dictation_sentences) - 1:
            status_label.config(text="Dictation complete")
            next_button.config(state=tk.DISABLED)
            self.dictation_active = False
            self.stop_dictation_playback()
            return

        self.dictation_index += 1
        status_label.config(text=f"Dictating sentence {self.dictation_index + 1} of {len(self.dictation_sentences)}")
        self.read_dictation_sentence()

    def stop_dictation_playback(self):
        """Stop current dictation audio and invalidate older playback threads."""
        self.dictation_playback_id += 1
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()

    def cancel_dictation(self):
        """Cancel dictation and close its controls."""
        self.dictation_active = False
        self.stop_dictation_playback()
        if self.dictation_controls_window and self.dictation_controls_window.winfo_exists():
            self.dictation_controls_window.grab_release()
            self.dictation_controls_window.destroy()
        self.dictation_controls_window = None
        self.dictation_sentences = []
        self.dictation_index = 0

    def wait_and_cleanup(self, audio_file):
        """Wait for playback to finish and cleanup"""
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
        self.safe_cleanup_audio_file(audio_file)

    # === SEARCH FUNCTIONALITY ===

    def search_german_text(self, parent_window, voice):
        """Search for German text online"""
        try:
            sources = [
                "https://www.dw.com/de/themen/s-9077",
                "https://www.tagesschau.de/",
            ]
            
            source = random.choice(sources)
            response = requests.get(source, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            paragraphs = soup.find_all('p')
            german_text = ""
            
            for p in paragraphs:
                text = p.get_text().strip()
                if len(text) > 50:
                    german_text += text + " "
                    if len(german_text.split()) > 150:
                        break
            
            if not german_text:
                german_text = self.generate_german_text_with_ai()
            
            self.listening_comprehension_text = german_text[:2000]
            self.current_voice = voice
            parent_window.destroy()
            self.start_listening_comprehension_flow()
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch German text: {e}")

    def generate_german_text_with_ai(self):
        """Generate German text using AI fallback"""
        themes = [
            "Umwelt und Naturschutz in Deutschland",
            "Alltagsleben in einer deutschen Stadt",
        ]
        
        theme = random.choice(themes)
        prompt = f"Schreibe einen deutschen Text von 100 Wörtern zum Thema: {theme}"
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-5.5",
                messages=[{"role": "user", "content": prompt}],
            )
            return response.choices[0].message.content.strip()
        except:
            return "Dies ist ein Beispieltext für das Hörverständnis. Er enthält verschiedene Aspekte der deutschen Sprache und Kultur."

    # === UTILITY METHODS ===

    def ensure_prompt_ai_enabled(self):
        """Ensure Prompt AI button is enabled"""
        if hasattr(self, 'prompt_ai_button'):
            self.prompt_ai_button.config(state=tk.NORMAL)

    # === UI CREATION METHODS ===

    def create_left_section(self):
        """Create the left section of the UI"""
        left_frame = tk.Frame(self.root, bg="#222")
        left_frame.pack(side=tk.LEFT, fill=tk.Y)
        
        # Create textboxes
        self.vocabulary_textbox = self.create_labeled_textbox(
            left_frame,
            "Vocabulary (Current):",
            True,
            height=7,
            label_font=self.left_section_font,
            textbox_font=self.textbox_font,
            add_buttons=False,
            label_button=("Append", self.append_vocabulary_to_file),
            secondary_label_button=(
                "L.Click then Remove words you know",
                self.pass_vocabulary_through_filter,
            ),
        )
        self.vocabulary_textbox.bind("<Double-Button-1>", self.on_vocabulary_text_double_click)
        self.study_textbox = self.create_labeled_textbox(
            left_frame,
            "Study Text Box:",
            True,
            height=8,
            label_font=self.left_section_font,
            textbox_font=self.textbox_font,
            add_buttons=True,
            additional_label_button=("Translate English sentences serially", self.translate_last_english_sentence)
        )
        tk.Label(left_frame, text="In the Study Text Box: double-click on a German noun to see it declined. Shift + Right click on mouse to find word in Vocabulary.", fg="cyan", bg="#222").pack(anchor='w')
        self.study_textbox.bind('<Double-Button-1>', self.on_study_text_double_click)
        self.study_textbox.bind('<Shift-Button-3>', self.on_study_text_shift_right_click)
        self.translation_textbox = self.create_labeled_textbox(left_frame, "Translation Box:", True, height=7, label_font=self.left_section_font, textbox_font=self.textbox_font, add_buttons=True)
        self.input_textbox = self.create_labeled_textbox(left_frame, "Prompt the AI by writing below", True, height=6, label_font=self.left_section_font, add_buttons=False)

        # Add the AI prompt buttons
        self.prompt_ai_button = ttk.Button(
            left_frame,
            text="Prompt AI",
            style='SmallPurple.TButton',
            command=self.prompt_inputbox
        )
        self.prompt_ai_button.pack(side='left', padx=(10, 3), pady=1)

        self.eval_answer_btn = ttk.Button(
            left_frame,
            text="Eval.Answer",
            style='SmallGoldYellow.TButton',
            command=self.handle_evaluation,  # unified handler for reading/listening
            state="disabled"
        )
        self.eval_answer_btn.pack(side='left', padx=(10, 3), pady=1)

        ttk.Button(
            left_frame,
            text="Clear Prompt",
            style='SmallRed.TButton',
            command=self.clear_input_textbox
        ).pack(side='left', padx=3, pady=1)

        ttk.Button(
            left_frame,
            text="Create sentences from current _VOC file or select other _VOC.txt",
            style='SmallPurple.TButton',
            command=lambda: self.en_to_de_translation()
        ).pack(side='left', padx=3, pady=3)

        new_session_btn = ttk.Button(
            left_frame,
            text="New Study Session",
            style='SmallDarkBlueTurquoise.TButton',
            command=self.confirm_reset_session
        )
        new_session_btn.pack(side='left', padx=3, pady=3)
        Tooltip(new_session_btn, "Click for a fresh start of the program", position='above')

    def create_middle_section(self):
        """Create the middle section with control buttons"""
        middle_frame = tk.Frame(self.root, bg="#222")
        middle_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=12)
        
        # Group 1: Vocabulary Buttons
        vocab_btn_frame = tk.Frame(middle_frame, bg="#222")
        vocab_btn_frame.pack(pady=(0, 10))

        ttk.Button(vocab_btn_frame, text="LOAD-VOC", style='SmallBlue.TButton', command=self.load_vocabulary).pack(pady=2)
        ai_create_voc_btn = ttk.Button(vocab_btn_frame, text="AI-create VOC", style='SmallDarkPurple.TButton', command=lambda: self.create_vocabulary())
        ai_create_voc_btn.pack(pady=2)
        Tooltip(ai_create_voc_btn, "Click to let AI create a vocabulary from a -VOC file, then use buttons 'Beautify' and 'Fix Verbs' if necesssary.")
        ttk.Button(vocab_btn_frame, text="SAVE-VOC", style='SmallGreen.TButton', command=self.save_vocabulary).pack(pady=2)
        beautify_btn = ttk.Button(vocab_btn_frame, text="Beautify", style='SmallGoldBrown.TButton', command=self.beautify_vocabulary)
        beautify_btn.pack(pady=2)
        Tooltip(beautify_btn, "Beautify only the current vocabulary: remove blank lines and list prefixes, normalize spacing, and remove duplicates.")
        fix_verbs_btn = ttk.Button(vocab_btn_frame, text="Fix Verbs", style='SmallOliveGreen.TButton', command=self.fix_verbs)
        fix_verbs_btn.pack(pady=2)
        Tooltip(fix_verbs_btn, "Find all verbs and format them as: infinitive, Präteritum, Partizip II. Append them at the end of the vocabulary.")
        ttk.Button(vocab_btn_frame, text="CLR-VOC", style='SmallRed.TButton', command=self.confirm_clear_vocabulary).pack(pady=2)
        search_vocab_btn = ttk.Button(vocab_btn_frame, text="🔍 Search Vocab.", style='SmallBlue.TButton',
                command=self.show_vocabulary_search)
        search_vocab_btn.pack(side=tk.RIGHT, padx=(0, 5))
        Tooltip(search_vocab_btn, "Load a vocabulary file (_VOC.txt) to search its contents.")
        
        # Group 2: Study Text Buttons
        study_btn_frame = tk.Frame(middle_frame, bg="#222")
        study_btn_frame.pack(pady=(1, 1)) # tighter block space for more compact UI

        ttk.Button(study_btn_frame, text="LOAD-TXT", style='SmallBlue.TButton', command=self.load_study_text).pack(pady=1)
        self.study_save_button = ttk.Button(study_btn_frame, text="SAVE-TXT", style='SmallGreen.TButton', command=self.save_study_text)
        self.study_save_button.pack(pady=1)
        self.study_save_tooltip = Tooltip(self.study_save_button, "Save the current content or append after clearing the box.")
        self.update_study_save_button_state()
        copy_txt_btn = ttk.Button(study_btn_frame, text="COPY-TXT", style='SmallBrownish.TButton', command=self.copy_study_text)
        copy_txt_btn.pack(pady=1)
        Tooltip(copy_txt_btn, "Click to copy the entire text or the selected text.")
        ttk.Button(study_btn_frame, text="CLR-TXT", style='SmallRed.TButton', command=self.confirm_clear_study_text).pack(pady=1)
        translate_btn = tk.Button(study_btn_frame, text="Translate", bg="#E6D5F5", fg="#333333", font=("Arial", 10), command=self.show_translate_popup)
        translate_btn.pack(pady=1)
        Tooltip(translate_btn, "Translate the contents of the Study Text Box or choose file")
        load_recent_btn = tk.Button(study_btn_frame, text="Notebook", bg="#7CB342", fg="black", command=self.load_recent)
        load_recent_btn.pack(pady=1)
        ttk.Button(study_btn_frame, text="LISTEN StudyTxt", width=16, style='SmallBlue.TButton', command=self.create_listen_functionality).pack(pady=1)
        scan_text_btn = ttk.Button(study_btn_frame, text="SCAN Text", style='SmallOrange.TButton', command=self.scan_text)
        scan_text_btn.pack(pady=1)
        Tooltip(scan_text_btn, "Opens Scanmarker web app in Chrome using your existing profile. Scan German text, copy it to clipboard, then use 'Ins Scanned Txt' button to insert into Study Text Box.")
        ins_scanned_btn = ttk.Button(study_btn_frame, text="Ins Scanned Txt", style='SmallGoldBrown.TButton', command=self.insert_scanned_text)
        ins_scanned_btn.pack(pady=1)
        Tooltip(ins_scanned_btn, "Click button 'SCAN Text' first")

        # Group 3: Translation Buttons
        translation_btn_frame = tk.Frame(middle_frame, bg="#222")
        translation_btn_frame.pack(pady=(8, 0))

        ttk.Button(translation_btn_frame, text="LOAD-TRA", style='SmallBlue.TButton', command=self.load_translation).pack(pady=2)
        self.translation_save_button = ttk.Button(translation_btn_frame, text="SAVE-TRA", style='SmallGreen.TButton', command=self.save_translation)
        self.translation_save_button.pack(pady=2)
        self.translation_save_tooltip = Tooltip(self.translation_save_button, "Save the current content or append after clearing the box.")
        self.update_translation_save_button_state()
        ttk.Button(translation_btn_frame, text="CLR-TRA", style='SmallRed.TButton', command=self.confirm_clear_translation).pack(pady=2)
        ttk.Button(translation_btn_frame, text="NOTES", style='SmallGoldBrown.TButton', command=self.add_notes).pack(pady=2)
        copy_tra_btn = ttk.Button(translation_btn_frame, text="COPY-TRA", style='SmallBrownish.TButton', command=self.copy_translation_text)
        copy_tra_btn.pack(pady=2)
        Tooltip(copy_tra_btn, "Click to copy the entire text or selected text from Translation Box.")
        
        # Print button for textboxes
        print_btn = ttk.Button(middle_frame, text="PRINT", style='SmallBrightAqua.TButton', command=self.show_print_popup)
        print_btn.pack(pady=(15, 3))

        # Group 4: AI Response Buttons
        ai_responses_label = tk.Label(middle_frame, text="AI Responses", bg="#222", fg="gold", font=("Arial", 12, "bold"))
        ai_responses_label.pack(pady=(10, 5))
        
        ai_responses_middle_btn_frame = tk.Frame(middle_frame, bg="#222")
        ai_responses_middle_btn_frame.pack(pady=(0, 0))

        ttk.Button(ai_responses_middle_btn_frame, text="Save", style='SmallDarkPurple.TButton', command=self.save_ai_responses).pack(pady=2)
        ttk.Button(ai_responses_middle_btn_frame, text="Append", style='SmallDarkPurple.TButton', command=self.append_ai_responses_to_file).pack(pady=2)
        ttk.Button(ai_responses_middle_btn_frame, text="Copy", style='SmallDarkPurple.TButton', command=self.copy_ai_responses).pack(pady=2)
        ttk.Button(ai_responses_middle_btn_frame, text="Clear", style='SmallRed.TButton', command=self.clear_ai_responses_textbox).pack(pady=2)

    def show_translate_popup(self):
        """Show popup with translation options"""
        popup = tk.Toplevel(self.root)
        popup.title("Translate Options")
        popup.configure(bg="#222")
        popup.geometry("650x150")
        
        # Center the window
        popup.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
        
        # Instructions label
        tk.Label(popup, text="Choose translation source:", bg="#222", fg="white", font=("Arial", 11)).pack(pady=15)
        
        # Button frame
        button_frame = tk.Frame(popup, bg="#222")
        button_frame.pack(pady=10)
        
        # Button 1: Translate from file (light pink pastel)
        btn_file = tk.Button(
            button_frame,
            text="Translate from file",
            bg="#FFB6C1",
            fg="#333333",
            font=("Arial", 11, "bold"),
            width=20,
            height=2,
            cursor="hand2",
            activebackground="#FFA7B4",
            activeforeground="#333333",
            command=lambda: [self.translate_study_text(), popup.destroy()]
        )
        btn_file.pack(side=tk.LEFT, padx=10)
        
        # Button 2: Translate contents of Study Text Box (sky blue pastel)
        btn_textbox = tk.Button(
            button_frame,
            text="Translate contents of\nStudy Text Box",
            bg="#87CEEB",
            fg="#333333",
            font=("Arial", 11, "bold"),
            width=20,
            height=2,
            cursor="hand2",
            activebackground="#7BC7E8",
            activeforeground="#333333",
            command=lambda: [self.capture_text(), popup.destroy()]
        )
        btn_textbox.pack(side=tk.LEFT, padx=10)

        # Button 3: Translate clipboard contents (pastel green)
        btn_clipboard = tk.Button(
            button_frame,
            text="Translate contents of\nClipboard",
            bg="#B7E4C7",
            fg="#333333",
            font=("Arial", 11, "bold"),
            width=20,
            height=2,
            cursor="hand2",
            activebackground="#A5D8B8",
            activeforeground="#333333",
            command=lambda: [self.translate_clipboard(), popup.destroy()]
        )
        btn_clipboard.pack(side=tk.LEFT, padx=10)

    def load_recent(self):
        """Open notebook popup for writing short stories, essays, etc."""
        # Create popup window
        popup = tk.Toplevel(self.root)
        popup.title("Notebook")
        popup.attributes('-topmost', True)  # Keep window on top
        popup.configure(bg="#333")  # Dark background, not black
        
        # Get screen dimensions
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Keep the button row visible and reduce the previous height by about a third.
        window_width = min(max(screen_width // 3, 600), screen_width - 60)
        window_height = min(window_width * 112 // 100, screen_height - 80) * 2 // 3 + 20

        # Leave a modest inset from the top-right corner.
        x_position = screen_width - window_width - 40
        y_position = 40
        
        popup.geometry(f"{window_width}x{window_height}+{x_position}+{y_position}")
        popup.resizable(True, True)  # Make resizable
        
        # Create text area
        text_frame = tk.Frame(popup, bg="#333")
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        text_area = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, bg="#444", fg="white", 
                                             insertbackground="white", font=("Arial", 11))
        text_area.pack(fill=tk.BOTH, expand=True)
        
        # Create button frame
        button_frame = tk.Frame(popup, bg="#333")
        button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        # Define soft colors for buttons
        button_colors = {
            'save': '#8BC34A',      # Soft green
            'save_as': '#4CAF50',   # Medium green
            'copy': '#FF9800',      # Soft orange
            'close': '#F44336'      # Soft red
        }
        
        # Save button
        save_btn = tk.Button(button_frame, text="Save", bg=button_colors['save'], fg="black",
                           font=("Arial", 10, "bold"), command=lambda: self.save_notebook(text_area))
        save_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Save As button
        save_as_btn = tk.Button(button_frame, text="Save As", bg=button_colors['save_as'], fg="black",
                              font=("Arial", 10, "bold"), command=lambda: self.save_as_notebook(text_area))
        save_as_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Copy to clipboard button
        copy_btn = tk.Button(button_frame, text="Copy to Clipboard", bg=button_colors['copy'], fg="black",
                           font=("Arial", 10, "bold"), command=lambda: self.copy_notebook_to_clipboard(text_area))
        copy_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Clear button
        clear_btn = tk.Button(button_frame, text="Clear", bg="#E74C3C", fg="black",
                            font=("Arial", 10, "bold"), command=lambda: text_area.delete(1.0, tk.END))
        clear_btn.pack(side=tk.LEFT, padx=(0, 5))

        # Load text file button
        load_txt_btn = tk.Button(button_frame, text="Load txt file", bg="#64B5F6", fg="black",
                       font=("Arial", 10, "bold"), command=lambda: self.load_notebook_file(text_area))
        load_txt_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # Close button
        close_btn = tk.Button(button_frame, text="Close", bg=button_colors['close'], fg="black",
                            font=("Arial", 10, "bold"), command=popup.destroy)
        close_btn.pack(side=tk.RIGHT)
        
        # Focus on text area
        text_area.focus_set()

    def load_notebook_file(self, text_area):
        """Load text from a file into the notebook."""
        try:
            file_path = filedialog.askopenfilename(
                title="Load Notebook Text File",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )

            if file_path:
                with open(file_path, 'r', encoding='utf-8-sig') as f:
                    content = f.read()
                text_area.delete("1.0", tk.END)
                text_area.insert("1.0", content)
        except Exception as e:
            messagebox.showerror("Load Error", f"Failed to load notebook file: {str(e)}")

    def save_notebook(self, text_area):
        """Save notebook content to a default file"""
        try:
            content = text_area.get("1.0", tk.END).strip()
            if not content:
                messagebox.showwarning("Empty Content", "Nothing to save. Please write something first.")
                return
            
            # Default save location - you might want to make this configurable
            default_file = os.path.join(os.path.dirname(__file__), "notebook.txt")
            
            with open(default_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            messagebox.showinfo("Saved", f"Notebook saved to {default_file}")
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save notebook: {str(e)}")

    def save_as_notebook(self, text_area):
        """Save notebook content with file dialog"""
        try:
            content = text_area.get("1.0", tk.END).strip()
            if not content:
                messagebox.showwarning("Empty Content", "Nothing to save. Please write something first.")
                return
            
            file_path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
                title="Save Notebook As"
            )
            
            if file_path:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                messagebox.showinfo("Saved", f"Notebook saved to {file_path}")
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save notebook: {str(e)}")

    def copy_notebook_to_clipboard(self, text_area):
        """Copy notebook content to clipboard"""
        try:
            content = text_area.get("1.0", tk.END).strip()
            if not content:
                messagebox.showwarning("Empty Content", "Nothing to copy. Please write something first.")
                return
            
            pyperclip.copy(content)
            messagebox.showinfo("Copied", "Notebook content copied to clipboard!")
        except Exception as e:
            messagebox.showerror("Copy Error", f"Failed to copy to clipboard: {str(e)}")

    def create_right_section(self):
        """Create the right section of the UI"""
        right_frame = tk.Frame(self.root, bg="#222")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=False, padx=5)

        # Example Sentences
        self.example_sentences_textbox = self.create_labeled_textbox(right_frame, "Find example sentences using AI, or Load and Append examples", True, height=6)

        # Word for AI example sentences
        self.example_word_entry = tk.Entry(right_frame, bg="black", fg="white", insertbackground="white", font=("Helvetica", 11))
        self.example_word_entry.pack(fill=tk.X, padx=10, pady=5)
        self.example_word_entry.bind("<Return>", self.fetch_ai_examples)

        # Buttons for Example Sentences
        btn_frame = tk.Frame(right_frame, bg="#222")
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="AI Examples", style='SmallDarkPurple.TButton', command=self.fetch_ai_examples).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Load Examples", style='SmallBlue.TButton', command=self.load_examples).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Append", style='SmallGreen.TButton', command=self.save_examples).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Clear Input", style='SmallOrange.TButton', command=self.clear_examples_input).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Clear", style='SmallRed.TButton', command=self.clear_example_sentences).pack(side=tk.LEFT, padx=5)

        # Vocabulary Test Section
        test_frame = tk.Frame(right_frame, bg="#222")
        test_frame.pack(fill=tk.X, pady=10)
        tk.Label(test_frame, text="Take a test of the Vocabulary (Current) or choose other '_VOC.txt' file:", fg="gold", bg="#222").pack(anchor='w')

        btn_frame2 = tk.Frame(test_frame, bg="#222")
        btn_frame2.pack(fill=tk.X)
        ttk.Button(btn_frame2, text="Choose '_VOC.txt' File", style='SmallBlue.TButton', command=self.load_test_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame2, text="Flip Words", style='SmallGoldBrown.TButton', command=self.toggle_flip_mode).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame2, text="Clear Test", style='SmallOrange.TButton', command=self.clear_test).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame2, text="Load Scores", style='SmallBrightAqua.TButton', command=self.load_score_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame2, text="Revise Current Mistakes", style='SmallGreenish.TButton', command=self.revise_current_mistakes).pack(side=tk.LEFT, padx=5)

        self.test_filename_label = tk.Label(test_frame, text="File is:", fg="white", bg="#222")
        self.test_filename_label.pack(anchor='w')

        self.test_textbox = scrolledtext.ScrolledText(test_frame, height=6, wrap=tk.WORD, bg="#333", fg="white", font=("Helvetica", 11))
        self.test_textbox.pack(fill=tk.X)

        # Answer Input
        tk.Label(right_frame, text="Type your answer below and then press the ENTER key. 'to' is added before the English verbs", fg="gold", bg="#222").pack(anchor='w')
        tk.Label(right_frame, text="Click 'Next Word' or hold down SHIFT and hit ENTER while the cursor is in the input field below.", fg="cyan", bg="#222").pack(anchor='w')
        self.answer_entry = tk.Entry(right_frame, bg="black", fg="white", insertbackground="white", font=("Helvetica", 11))
        self.answer_entry.pack(fill=tk.X)
        self.answer_entry.bind("<Return>", self.check_answer)
        self.answer_entry.bind("<Shift-Return>", self.trigger_next_word_and_refocus)

        answer_frame = tk.Frame(right_frame, bg="#222")
        answer_frame.pack(fill=tk.X)
        button_padx = 2
        ttk.Button(answer_frame, text="Next Word", style='SmallBlue.TButton', command=self.next_word).pack(side=tk.LEFT, padx=button_padx, pady=5)
        ttk.Button(answer_frame, text="Clear Input", style='SmallOrange.TButton', command=self.clear_input).pack(side=tk.LEFT, padx=button_padx)
        ttk.Button(answer_frame, text="Revise Mistakes", style='SmallGreenish.TButton', command=self.load_revision_file).pack(side=tk.LEFT, padx=button_padx)
        ttk.Button(answer_frame, text="Load Filter Voc.", style='SmallLimeGreen.TButton', command=self.load_filter_vocabulary).pack(side=tk.LEFT, padx=button_padx)
        tk.Label(answer_frame, text="Score:", fg="white", bg="#222").pack(side=tk.LEFT, padx=(4, 1))
        self.score_label = tk.Label(answer_frame, text="0%", fg="white", bg="#222")
        self.score_label.pack(side=tk.LEFT)
        tk.Label(answer_frame, text="Test Question #:", fg="white", bg="#222").pack(side=tk.LEFT, padx=(4, 1))
        self.count_test_num_label = tk.Label(answer_frame, text="0", fg="white", bg="#222")
        self.count_test_num_label.pack(side=tk.LEFT)
        ttk.Button(answer_frame, text="End Test", style='SmallRed.TButton', command=self.end_test).pack(side=tk.LEFT, padx=(4, 2))

        # Dictionary Search
        tk.Label(right_frame, text="Search word using AI, the loaded vocabulary or the Filter", fg="gold", bg="#222").pack(anchor='w', pady=5)
        self.dictionary_entry = tk.Entry(right_frame, bg="black", fg="white", insertbackground="white", font=("Helvetica", 11))
        self.dictionary_entry.pack(fill=tk.X)
        self.dictionary_entry.bind("<Return>", self.search_own_vocab)

        dict_btn_frame = tk.Frame(right_frame, bg="#222")
        dict_btn_frame.pack(fill=tk.X)
        ttk.Button(dict_btn_frame, text="AI translation", style='SmallDarkPurple.TButton', command=self.ai_translate_word).pack(side=tk.LEFT, padx=2, pady=5)
        ttk.Button(dict_btn_frame, text="Search Voc. (Current).", style='SmallDarkOlive.TButton', command=self.search_own_vocab).pack(side=tk.LEFT, padx=2, pady=5)
        ttk.Button(dict_btn_frame, text="Search Filter", style='SmallLimeGreen.TButton', command=self.search_filter).pack(side=tk.LEFT, padx=2, pady=5)
        ttk.Button(dict_btn_frame, text="Clear Input", style='SmallOrange.TButton', command=self.clear_entry).pack(side=tk.LEFT, padx=2)
        ttk.Button(dict_btn_frame, text="Append Voc. to Filter", style='SmallGreen.TButton', command=self.append_current_vocabulary_to_filter).pack(side=tk.LEFT, padx=2)
        ttk.Button(dict_btn_frame, text="Append word to Filter", style='SmallLightGreen.TButton', command=self.append_word_to_filter).pack(side=tk.LEFT, padx=2)

        # AI Responses to prompts
        self.ai_responses_textbox = self.create_labeled_textbox(right_frame, "AI Responses from prompt on the left side", True, height=11, label_font="Helvetica")

    def show_print_popup(self):
        """Show popup to choose which textbox to print."""
        popup = tk.Toplevel(self.root)
        popup.title("Print Textbox")
        popup.configure(bg="#222")
        popup.geometry("360x190")
        popup.transient(self.root)
        popup.grab_set()

        popup.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")

        tk.Label(popup, text="Select textbox to print:", bg="#222", fg="white", font=("Arial", 11, "bold")).pack(pady=(15, 8))

        choice_var = tk.StringVar(value="Vocabulary")
        options = [
            ("Vocabulary", "Vocabulary"),
            ("Study Text", "Study Text"),
            ("Translation", "Translation")
        ]

        for text, value in options:
            rb = tk.Radiobutton(popup, text=text, variable=choice_var, value=value,
                                bg="#222", fg="white", selectcolor="#444", activebackground="#222",
                                activeforeground="white", font=("Arial", 10))
            rb.pack(anchor="w", padx=20, pady=2)
        # Font size chooser
        font_frame = tk.Frame(popup, bg="#222")
        font_frame.pack(fill=tk.X, padx=20, pady=(6, 0))
        tk.Label(font_frame, text="Font size:", bg="#222", fg="white").pack(side=tk.LEFT)
        font_var = tk.IntVar(value=12)
        for fs in (10, 12, 14, 16, 18):
            tk.Radiobutton(font_frame, text=str(fs), variable=font_var, value=fs, bg="#222", fg="white", selectcolor="#444").pack(side=tk.LEFT, padx=6)

        button_frame = tk.Frame(popup, bg="#222")
        button_frame.pack(fill=tk.X, pady=15, padx=20)

        ttk.Button(
            button_frame,
            text="Print",
            style='SmallGreen.TButton',
            command=lambda: [self.print_selected_textbox(choice_var.get(), popup, font_var.get(), False)]
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))

        ttk.Button(
            button_frame,
            text="Open in Notepad",
            style='SmallBlue.TButton',
            command=lambda: [self.open_in_notepad(choice_var.get(), popup)]
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        ttk.Button(
            button_frame,
            text="Export to PDF",
            style='SmallWhite.TButton',
            command=lambda: [
                messagebox.showinfo("Export to PDF",
                                    "When the printer dialog appears, choose 'Microsoft Print to PDF' and press Print. You will be prompted for a filename.",
                                    parent=self.root),
                self.print_selected_textbox(choice_var.get(), popup, font_var.get(), True)
            ]
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        ttk.Button(
            button_frame,
            text="Cancel",
            style='SmallRed.TButton',
            command=popup.destroy
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0))

        popup.protocol("WM_DELETE_WINDOW", popup.destroy)

    def print_selected_textbox(self, selection, popup_window=None, font_size=12, export_pdf=False):
        """Print the selected textbox content to the default Windows printer.

        Parameters:
        - selection: which textbox to print
        - popup_window: popup to destroy
        - font_size: point size for printing
        - export_pdf: if True, user is expected to select 'Microsoft Print to PDF'
        """
        popup_window and popup_window.destroy()

        if selection == "Vocabulary":
            content = self.vocabulary_textbox.get(1.0, tk.END).strip()
            title = "Vocabulary"
        elif selection == "Study Text":
            content = self.study_textbox.get(1.0, tk.END).strip()
            title = "Study Text"
        elif selection == "Translation":
            content = self.translation_textbox.get(1.0, tk.END).strip()
            title = "Translation"
        else:
            return

        if not content:
            messagebox.showwarning("Nothing to Print", f"The {title} box is empty.", parent=self.root)
            return

        try:
            if os.name == 'nt':
                if export_pdf:
                    # Inform the user; actual PDF saving is handled by the system printer driver
                    messagebox.showinfo("Export to PDF",
                                        "Select 'Microsoft Print to PDF' in the printer dialog and then press Print. You will be prompted for a filename.",
                                        parent=self.root)
                self._print_text_with_dialog(title, content, font_point=font_size)
            else:
                messagebox.showinfo("Print Not Supported", "Printing is currently supported only on Windows.", parent=self.root)
        except Exception as e:
            # Offer Notepad fallback so the user can print using their preferred settings
            try:
                open_in_notepad = messagebox.askyesno("Print Error",
                    f"Could not print {title} text: {e}\n\nOpen in Notepad to print manually?",
                    parent=self.root)
                if open_in_notepad:
                    self.open_in_notepad(selection, None)
            except Exception:
                messagebox.showerror("Print Error", f"Could not print {title} text: {e}", parent=self.root)

    def _print_text_with_dialog(self, title, content, font_point=12):
        """Show the native Windows print dialog and print the supplied text."""
        PD_RETURNDC = 0x00000100
        PD_COLLATE = 0x00000010

        class PRINTDLGW(ctypes.Structure):
            _fields_ = [
                ("lStructSize", wintypes.DWORD),
                ("hwndOwner", wintypes.HWND),
                ("hDevMode", wintypes.HGLOBAL),
                ("hDevNames", wintypes.HGLOBAL),
                ("hDC", wintypes.HDC),
                ("Flags", wintypes.DWORD),
                ("nFromPage", wintypes.WORD),
                ("nToPage", wintypes.WORD),
                ("nMinPage", wintypes.WORD),
                ("nMaxPage", wintypes.WORD),
                ("nCopies", wintypes.WORD),
                ("hInstance", wintypes.HINSTANCE),
                ("lCustData", wintypes.LPARAM),
                ("lpfnPrintHook", wintypes.LPVOID),
                ("lpfnSetupHook", wintypes.LPVOID),
                ("lpPrintTemplateName", wintypes.LPCWSTR),
                ("lpSetupTemplateName", wintypes.LPCWSTR),
                ("hPrintTemplate", wintypes.HGLOBAL),
                ("hSetupTemplate", wintypes.HGLOBAL)
            ]

        def _free_global_handle(handle):
            if handle:
                ctypes.windll.kernel32.GlobalFree(handle)

        class DOCINFOW(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.INT),
                ("lpszDocName", wintypes.LPCWSTR),
                ("lpszOutput", wintypes.LPCWSTR),
                ("lpszDatatype", wintypes.LPCWSTR),
                ("fwType", wintypes.DWORD)
            ]

        class TEXTMETRICW(ctypes.Structure):
            _fields_ = [
                ("tmHeight", wintypes.LONG),
                ("tmAscent", wintypes.LONG),
                ("tmDescent", wintypes.LONG),
                ("tmInternalLeading", wintypes.LONG),
                ("tmExternalLeading", wintypes.LONG),
                ("tmAveCharWidth", wintypes.LONG),
                ("tmMaxCharWidth", wintypes.LONG),
                ("tmWeight", wintypes.LONG),
                ("tmOverhang", wintypes.LONG),
                ("tmDigitizedAspectX", wintypes.LONG),
                ("tmDigitizedAspectY", wintypes.LONG),
                ("tmFirstChar", wintypes.WCHAR),
                ("tmLastChar", wintypes.WCHAR),
                ("tmDefaultChar", wintypes.WCHAR),
                ("tmBreakChar", wintypes.WCHAR),
                ("tmItalic", wintypes.BYTE),
                ("tmUnderlined", wintypes.BYTE),
                ("tmStruckOut", wintypes.BYTE),
                ("tmPitchAndFamily", wintypes.BYTE),
                ("tmCharSet", wintypes.BYTE)
            ]

        def _create_font(hdc, point=12):
            """Create a printer-scaled font based on point size and printer DPI."""
            LOGPIXELSY = 90
            try:
                dpi_y = ctypes.windll.gdi32.GetDeviceCaps(hdc, LOGPIXELSY)
                if dpi_y <= 0:
                    dpi_y = 300
            except Exception:
                dpi_y = 300

            # height in logical units for CreateFont: negative of point size converted to device units
            height = -int(point * dpi_y / 72)
            return ctypes.windll.gdi32.CreateFontW(
                height, 0, 0, 0, 400,
                0, 0, 0, 0, 0, 0, 0, 0,
                "Arial"
            )

        def _wrap_text(text, max_chars):
            wrapped_lines = []
            for raw_line in text.splitlines():
                if not raw_line:
                    wrapped_lines.append("")
                else:
                    wrapped_lines.extend(textwrap.wrap(
                        raw_line,
                        width=max_chars,
                        replace_whitespace=False,
                        drop_whitespace=False,
                        break_long_words=True,
                        break_on_hyphens=False
                    ))
            return wrapped_lines

        def _doc_info(title_text):
            info = DOCINFOW()
            info.cbSize = ctypes.sizeof(DOCINFOW)
            info.lpszDocName = title_text
            info.lpszOutput = None
            info.lpszDatatype = None
            info.fwType = 0
            return info

        pd = PRINTDLGW()
        pd.lStructSize = ctypes.sizeof(PRINTDLGW)
        pd.hwndOwner = self.root.winfo_id() if hasattr(self.root, 'winfo_id') else 0
        pd.Flags = PD_RETURNDC | PD_COLLATE

        result = ctypes.windll.comdlg32.PrintDlgW(ctypes.byref(pd))
        if not result:
            error = ctypes.windll.comdlg32.CommDlgExtendedError()
            if error != 0:
                raise RuntimeError(f"Print dialog failed with error code {error}.")
            return

        hdc = pd.hDC
        if not hdc:
            raise RuntimeError("Printer device context was not obtained.")

        # Create a printer-aware font and select into DC
        font = _create_font(hdc, point=font_point)
        old_font = ctypes.windll.gdi32.SelectObject(hdc, font)

        try:
            text_metrics = TEXTMETRICW()
            ctypes.windll.gdi32.GetTextMetricsW(hdc, ctypes.byref(text_metrics))
            line_height = text_metrics.tmHeight + text_metrics.tmExternalLeading
            if line_height <= 0:
                line_height = 18

            HORZRES = ctypes.windll.gdi32.GetDeviceCaps(hdc, 8)
            VERTRES = ctypes.windll.gdi32.GetDeviceCaps(hdc, 10)
            left_margin = 100
            top_margin = 100
            right_margin = 100
            bottom_margin = 100
            printable_width = max(100, HORZRES - left_margin - right_margin)
            printable_height = max(100, VERTRES - top_margin - bottom_margin)

            sample_text = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
            size = wintypes.SIZE()
            ctypes.windll.gdi32.GetTextExtentPoint32W(hdc, sample_text, len(sample_text), ctypes.byref(size))
            avg_char_width = max(1, (size.cx + len(sample_text) - 1) // len(sample_text))
            max_chars = max(40, printable_width // avg_char_width)

            lines = _wrap_text(content, max_chars)
            lines_per_page = max(1, printable_height // line_height)

            doc_info = _doc_info(title)
            if ctypes.windll.gdi32.StartDocW(hdc, ctypes.byref(doc_info)) <= 0:
                raise RuntimeError("Failed to start print job.")

            for start in range(0, len(lines), lines_per_page):
                if ctypes.windll.gdi32.StartPage(hdc) <= 0:
                    raise RuntimeError("Failed to start print page.")

                for line_index, line in enumerate(lines[start:start + lines_per_page]):
                    y_pos = top_margin + line_index * line_height
                    ctypes.windll.gdi32.ExtTextOutW(hdc, left_margin, y_pos, 0, None, line, len(line), None)

                if ctypes.windll.gdi32.EndPage(hdc) <= 0:
                    raise RuntimeError("Failed to end print page.")

            if ctypes.windll.gdi32.EndDoc(hdc) <= 0:
                raise RuntimeError("Failed to end print job.")

            messagebox.showinfo("Printing", f"Sent {title} text to the selected printer.", parent=self.root)
        finally:
            ctypes.windll.gdi32.SelectObject(hdc, old_font)
            ctypes.windll.gdi32.DeleteObject(font)
            ctypes.windll.gdi32.DeleteDC(hdc)
            _free_global_handle(pd.hDevMode)
            _free_global_handle(pd.hDevNames)

    def _cleanup_temp_file(self, file_path):
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass

    def open_in_notepad(self, selection, popup_window=None):
        """Write selected textbox content to a temp file and open it in Notepad."""
        popup_window and popup_window.destroy()

        if selection == "Vocabulary":
            content = self.vocabulary_textbox.get(1.0, tk.END).strip()
            title = "Vocabulary"
        elif selection == "Study Text":
            content = self.study_textbox.get(1.0, tk.END).strip()
            title = "Study Text"
        elif selection == "Translation":
            content = self.translation_textbox.get(1.0, tk.END).strip()
            title = "Translation"
        else:
            return

        if not content:
            messagebox.showwarning("Nothing to Open", f"The {title} box is empty.", parent=self.root)
            return

        try:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as tf:
                tf.write(content)
                temp_path = tf.name

            # Open with Notepad so user can set preferences and print normally
            try:
                subprocess.Popen(["notepad.exe", temp_path])
            except Exception:
                # Fallback to default opener
                os.startfile(temp_path)

            # Schedule temp file cleanup in 10 minutes
            threading.Timer(600.0, self._cleanup_temp_file, args=(temp_path,)).start()
        except Exception as e:
            messagebox.showerror("Open Error", f"Could not open in Notepad: {e}", parent=self.root)

    def create_labeled_textbox(self, parent, label_text, scrollbar=True, height=10, label_font="Helvetica", textbox_font=None, add_buttons=False, label_button=None, secondary_label_button=None, additional_label_button=None):
        """Create a labeled textbox with optional scrollbar and highlight buttons"""
        frame = tk.Frame(parent, bg="#222")
        frame.pack(fill=tk.X, padx=10, pady=(6, 0))
        
        label_row = tk.Frame(frame, bg="#222")
        label_row.pack(fill=tk.X)

        label = tk.Label(label_row, text=label_text, bg="#222", fg="gold", font=label_font)
        # Keep a reference to the vocabulary label so we can update it with the file path
        try:
            if isinstance(label_text, str) and label_text.strip().startswith("Vocabulary (Current)"):
                self.vocabulary_label = label
                self.vocabulary_label_tooltip = Tooltip(label, "")
        except Exception:
            pass
        label.pack(side=tk.LEFT, anchor="w")

        if label_button:
            button_text, button_command = label_button
            label_action_button = ttk.Button(
                label_row,
                text=button_text,
                style="SmallGreen.TButton",
                command=button_command
            )
            label_action_button.pack(side=tk.LEFT, padx=(18, 0))
            if button_text == "Append":
                Tooltip(label_action_button, "Append the contents of the vocabulary to a file.")

        if secondary_label_button:
            button_text, button_command = secondary_label_button
            filter_button = ttk.Button(
                label_row,
                text=button_text,
                style="SmallLimeGreen.TButton",
                command=button_command,
            )
            filter_button.pack(side=tk.LEFT, padx=(8, 0))
            Tooltip(
                filter_button,
                "First double Left Click on words that you know then click button to remove them from this vocabulary",
            )

        if additional_label_button:
            button_text, button_command = additional_label_button
            serial_button = ttk.Button(
                label_row,
                text=button_text,
                style='SerialTranslation.TButton',
                command=button_command
            )
            serial_button.pack(side=tk.LEFT, padx=(8, 0))
            Tooltip(serial_button, "Translate the newest English sentence into German and append it to the Translation Box.")

            dictation_button = ttk.Button(
                label_row,
                text="Dictation",
                style='SmallGoldYellow.TButton',
                command=self.show_dictation_source_popup
            )
            dictation_button.pack(side=tk.LEFT, padx=(8, 0))
            Tooltip(dictation_button, "Listen to one Study Text sentence at a time and write it down.")
        
        active_textbox_font = textbox_font if textbox_font is not None else label_font
        if scrollbar:
            textbox = scrolledtext.ScrolledText(frame, height=height, bg="#333", fg="white", 
                                            insertbackground="white", font=active_textbox_font, wrap="word")
        else:
            textbox = tk.Text(frame, height=height, bg="#333", fg="white", 
                            insertbackground="white", font=active_textbox_font, wrap="word")
        
        textbox.pack(fill=tk.X, pady=(5, 0))
        
        # Configure highlight tags
        textbox.tag_configure("highlight", background="yellow", foreground="black")
        textbox.tag_configure("search_highlight", background="#ffec8b", foreground="black")
        textbox.tag_configure("malformed_context", background="yellow", foreground="black")
        
        # Add buttons if requested
        if add_buttons:
            button_frame = tk.Frame(frame, bg="#222")
            button_frame.pack(fill=tk.X, pady=(0, 5))
            
            ttk.Button(
                button_frame,
                text="Highlight",
                style='SmallWhite.TButton',
                command=lambda: self.highlight_text(textbox)
            ).pack(side='left', padx=(10, 3), pady=3)
            
            ttk.Button(
                button_frame,
                text="Clear Highlight",
                style='SmallBlueish.TButton',
                command=lambda: self.clear_text_highlight(textbox)
            ).pack(side='left', padx=3, pady=3)

            # ttk.Button(
            #     button_frame,
            #     text="🔍 Search Text",
            #     style='SmallGoldenSummer.TButton',
            #     command=self.search_text
            # ).pack(side='left', padx=3, pady=3)
            
            # Add the "READING Comprehension" button only for Study Text Box
            if label_text == "Study Text Box:":
                reading_comp_btn = ttk.Button(
                    button_frame,
                    text="READING Compreh.",
                    style='SmallPurple.TButton',
                    command=self.show_reading_comprehension_options
                )
                reading_comp_btn.pack(side='left', padx=(2, 3), pady=3)
                Tooltip(reading_comp_btn, "Click to answer questions about the entire text or about the selected (Ctrl+C) text in the clipboard")
                
                ttk.Button(
                    button_frame,
                    text="Resume Reading",
                    style='SmallBrightAqua.TButton',
                    command=self.resume_reading_session
                ).pack(side='left', padx=2, pady=3)
                
                ttk.Button(
                    button_frame,
                    text="Clear Saved Session",
                    style='SmallDarkRed.TButton',
                    command=self.clear_saved_session
                ).pack(side='left', padx=2, pady=3)
            
            
            if label_text == "Study Text Box:":
                ttk.Button(
                    button_frame,
                    text="LISTENING Compreh.",
                    style='SmallGoldYellow.TButton',
                    command=self.create_listening_comprehension
                ).pack(side='left', padx=(2, 3), pady=3)

            # Add Listen-to-Translation button for the Translation Box
            if label_text == "Translation Box:":
                ttk.Button(
                    button_frame,
                    text="LISTEN to the translation",
                    style='SmallBlue.TButton',
                    command=self.create_translation_listen_popup
                ).pack(side='left', padx=(10, 3), pady=3)
            
            # AI Improvise from the words in VOC (Current) to create English text for translation: button
        if label_text == "Translation Box:":
            en_to_de_btn = ttk.Button(
                button_frame,
                text="AI text for EN to De translation",
                style='SmallDarkGreen.TButton',
                command=self.create_english_text_for_translation
            )
            en_to_de_btn.pack(side='left', padx=(10, 3), pady=3)
            Tooltip(en_to_de_btn, "Click to generate English text from your vocabulary to practice translating into German.")

            swap_text_btn = ttk.Button(
                button_frame,
                text="Swap TXT ⇄ TRA",
                style='SwapText.TButton',
                command=self.swap_study_and_translation_text
            )
            swap_text_btn.pack(side='left', padx=3, pady=3)
            Tooltip(
                swap_text_btn,
                "Swap the contents of the Study Text Box with those of the Translation Box."
            )
        
        return textbox

    def swap_study_and_translation_text(self):
        """Exchange the contents of the Study Text Box and Translation Box."""
        study_text = self.study_textbox.get("1.0", "end-1c")
        translation_text = self.translation_textbox.get("1.0", "end-1c")

        self.study_textbox.delete("1.0", tk.END)
        self.study_textbox.insert("1.0", translation_text)
        self.translation_textbox.delete("1.0", tk.END)
        self.translation_textbox.insert("1.0", study_text)

    def create_english_text_for_translation(self):
        """Use current vocabulary to generate ~10-line English text for German translation practice."""
        try:
            vocab_text = self.vocabulary_textbox.get(1.0, tk.END).strip()
        except Exception:
            vocab_text = ""

        if not vocab_text:
            messagebox.showwarning("No Vocabulary", "Vocabulary box is empty. Load vocabulary first.")
            return

        lines = [line.strip() for line in vocab_text.splitlines() if line.strip()]
        words = []
        for line in lines:
            # Heuristics: remove leading indexes and split on common separators
            line_clean = re.sub(r"^[0-9]+[\.)\s]*", "", line)
            parts = re.split(r"[\t\-–—;:,]+", line_clean)
            if parts:
                token = parts[0].strip()
                if token:
                    words.append(token)

        unique_words = []
        for w in words:
            normalized = w.strip()
            if not normalized:
                continue
            if normalized not in unique_words:
                unique_words.append(normalized)
        if not unique_words:
            messagebox.showwarning("No Vocabulary", "Could not extract words from Vocabulary textbox. Please check format.")
            return

        seed_words = unique_words[:30]
        word_list_display = ", ".join(seed_words)

        variation_hints = [
            "Try to be creative and use different themes each time.",
            "Give fresh and varied examples; avoid repeating earlier phrases.",
            "Use different sentence structures, locations, and situations.",
            "Avoid repeating the exact same text from previous generations.",
            "Keep it natural and practical for a language learner to translate."
        ]
        variation_hint = random.choice(variation_hints)

        prompt = (
            "You are a helpful English language assistant. "
            "Using ONLY the ENGLISH words from the following vocabulary, create a coherent English text of about 10 lines (around 8-12 short sentences). "
            "The text must stand on its own, be easy to translate to German, and use as many of the words as naturally as possible. "
            "If some words cannot fit naturally, include them in a reasonable way. "
            "Return only the English text, without numbering or extra explanation. \n\n"
            f"Vocabulary words: {word_list_display}\n\n"
            f"{variation_hint}"
        )

        try:
            response = self.client.chat.completions.create(
                model="gpt-5.5",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=450,
)
            english_text = response.choices[0].message.content.strip()
        except Exception as e:
            # If the API call fails, provide a safe fallback text
            english_text = (
                "A short text was not available from AI due to an API error. "
                "Please check your connection and try again."
            )
            messagebox.showerror("AI Error", f"Failed to generate text: {e}")

        try:
            self.translation_textbox.delete(1.0, tk.END)
            self.translation_textbox.insert(tk.END, english_text)
        except Exception as e:
            messagebox.showerror("UI Error", f"Could not write to translation box: {e}")

    def update_vocabulary_label_path(self):
        """Show the current vocabulary filename and keep its full path in a tooltip."""
        if not hasattr(self, 'vocabulary_label'):
            return

        if self.current_voc_file:
            full_path = os.path.abspath(self.current_voc_file)
            filename = os.path.basename(full_path)
            tooltip_path = "\\" + os.path.relpath(full_path, os.path.expanduser("~")).replace("/", "\\")
            if len(filename) > 40:
                filename = f"{filename[:18]}...{filename[-19:]}"
            new_text = f"Vocabulary (Current): {filename}"
        else:
            new_text = "Vocabulary (Current):"
            tooltip_path = ""

        try:
            self.vocabulary_label.config(text=new_text)
            self.vocabulary_label_tooltip.text = tooltip_path
        except Exception:
            pass

    # === TEXT HIGHLIGHTING FUNCTIONALITY ===

    def add_highlight_functionality(self):
        """Add highlight functionality to textboxes"""
        self.root.bind('<Control-h>', self.highlight_selection)
        self.root.bind('<Control-Shift-H>', self.clear_highlight)

    def highlight_text(self, textbox):
        """Highlight selected text in the given textbox"""
        try:
            textbox.tag_remove("highlight", "1.0", tk.END)
            if textbox.tag_ranges(tk.SEL):
                start = textbox.index(tk.SEL_FIRST)
                end = textbox.index(tk.SEL_LAST)
                textbox.tag_add("highlight", start, end)
        except tk.TclError:
            pass

    def clear_text_highlight(self, textbox):
        """Clear highlight from the given textbox"""
        textbox.tag_remove("highlight", "1.0", tk.END)

    # def search_text(self): # debug -- I may have to remove this and the related button
    #     """Placeholder for search text functionality"""
    #     pass

    def highlight_selection(self, event=None):
        """Highlight selected text (keyboard shortcut)"""
        focused_widget = self.root.focus_get()
        if focused_widget in [self.vocabulary_textbox, self.study_textbox, self.translation_textbox]:
            self.highlight_text(focused_widget)
        return "break"

    def clear_highlight(self, event=None):
        """Clear highlight (keyboard shortcut)"""
        focused_widget = self.root.focus_get()
        if focused_widget in [self.vocabulary_textbox, self.study_textbox, self.translation_textbox]:
            self.clear_text_highlight(focused_widget)
        return "break"

    def on_study_text_shift_right_click(self, event):
        """Handle Shift+Right-Click on study text to find the word in Vocabulary."""
        try:
            index = self.study_textbox.index(f"@{event.x},{event.y}")
            word_start = self.study_textbox.index(f"{index} wordstart")
            word_end = self.study_textbox.index(f"{index} wordend")
            word = self.study_textbox.get(word_start, word_end).strip()
            word = re.sub(r'^[^\wäöüÄÖÜẞß]+|[^\wäöüÄÖÜẞß]+$', '', word)
            if not word:
                return "break"
            self.find_word_in_vocabulary(word)
        except Exception as e:
            print(f"Shift-right-click error: {e}")
        return "break"

    def find_word_in_vocabulary(self, word):
        """Search the current Vocabulary Box for the selected word and highlight the match."""
        vocab_content = self.vocabulary_textbox.get("1.0", tk.END)
        if not vocab_content.strip():
            messagebox.showwarning("No Vocabulary", "Vocabulary Box is empty. Load vocabulary first.")
            return

        self.vocabulary_textbox.tag_remove("search_highlight", "1.0", tk.END)
        position = self.vocabulary_textbox.search(word, "1.0", stopindex=tk.END, regexp=False)
        matched_word = word
        if not position:
            for suffix in ("en", "er", "es", "em", "e"):
                if word.casefold().endswith(suffix) and len(word) - len(suffix) >= 3:
                    stem = word[:-len(suffix)]
                    pattern = re.compile(rf"(?<!\w){re.escape(stem)}(?!\w)", re.IGNORECASE)
                    for line_number, line in enumerate(vocab_content.splitlines(), start=1):
                        german_entry = line.split("=", 1)[0]
                        match = pattern.search(german_entry)
                        if match:
                            position = f"{line_number}.{match.start()}"
                            matched_word = match.group(0)
                            break
                if position:
                    break

        if position:
            end = f"{position}+{len(matched_word)}c"
            self.vocabulary_textbox.tag_add("search_highlight", position, end)
            self.vocabulary_textbox.see(position)
            self.vocabulary_textbox.focus_set()
        else:
            messagebox.showinfo("Not found", f'"{word}" not found in Vocabulary.')

    # === NOUN LOOK-UP FUNCTIONALITY ===

    def on_vocabulary_text_double_click(self, event):
        """Append the selected German vocabulary entry to filter_VOC.txt."""
        self.root.after_idle(self.save_selected_vocabulary_entry)

    def save_selected_vocabulary_entry(self):
        """Save the complete vocabulary line containing the double-clicked word."""
        textbox = self.vocabulary_textbox
        try:
            selection_start = textbox.index(tk.SEL_FIRST)
            line_start = textbox.index(f"{selection_start} linestart")
            line_end = textbox.index(f"{selection_start} lineend")
        except tk.TclError:
            return

        entry = textbox.get(line_start, line_end)
        if not entry.strip():
            return

        equals_position = entry.find("=")
        if equals_position >= 0 and not textbox.compare(
            selection_start, "<", f"{line_start}+{equals_position}c"
        ):
            return

        filter_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "filter_VOC.txt"
        )
        try:
            with open(filter_path, "r", encoding="utf-8-sig") as filter_file:
                existing_content = filter_file.read()
        except FileNotFoundError:
            existing_content = ""
        except OSError as error:
            messagebox.showerror(
                "Filter Update Error",
                f"Failed to read filter_VOC.txt:\n{error}",
                parent=self.root,
            )
            return

        if entry in existing_content.splitlines():
            return

        try:
            with open(filter_path, "a", encoding="utf-8") as filter_file:
                if existing_content and not existing_content.endswith(("\n", "\r")):
                    filter_file.write("\n")
                filter_file.write(entry + "\n")
        except OSError as error:
            messagebox.showerror(
                "Filter Update Error",
                f"Failed to append to filter_VOC.txt:\n{error}",
                parent=self.root,
            )

    def on_study_text_double_click(self, event):
        """Handle double-click on study text to lookup German nouns"""
        try:
            index = self.study_textbox.index(f"@{event.x},{event.y}")
            word_start = self.study_textbox.index(f"{index} wordstart")
            word_end = self.study_textbox.index(f"{index} wordend")
            word = self.study_textbox.get(word_start, word_end).strip()
            
            if word and word[0].isupper() and word.isalpha():
                self.lookup_german_noun(word)
        except Exception as e:
            print(f"Double-click error: {e}")

    def lookup_german_noun(self, noun):
        """Look up German noun declension using OpenAI API"""
        prompt = f"""
        For the word "{noun}" as used in the German language, provide the following information in this exact format:

        Article: [definite article - der, die, or das]
        Plural: [plural form]

        Declension Singular:
        Nominative: [article + noun]
        Genitive: [article + noun]  
        Dative: [article + noun]
        Accusative: [article + noun]

        Declension Plural:
        Nominative: [article + plural form]
        Genitive: [article + plural form]  
        Dative: [article + plural form]
        Accusative: [article + plural form]

        If "{noun}" is in any other case other than the nominative singular, find the nominative singular and decline it as instructed here.
        
        If "{noun}" is not commonly used as a noun in German, respond with: "Not a German noun"
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-6-luna",
                messages=[
                    {"role": "system", "content": "You are a German grammar expert. Provide concise, accurate noun information."},
                    {"role": "user", "content": prompt}
                ],
                max_completion_tokens=250
            )
            
            noun_info = response.choices[0].message.content.strip()
            
            # Create popup window
            popup = tk.Toplevel(self.root)
            popup.title(f"Noun: {noun}")
            popup.configure(bg="#222")
            popup.geometry("350x250")
            
            # Center the window
            popup.update_idletasks()
            x = (self.root.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
            y = (self.root.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
            popup.geometry(f"+{x}+{y}")
            
            # Display noun information
            text_widget = tk.Text(popup, bg="#333", fg="white", wrap=tk.WORD, font=("Arial", 10))
            text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            text_widget.insert(tk.END, f"Noun: {noun}\n\n{noun_info}")
            text_widget.config(state=tk.DISABLED)
            
            ttk.Button(popup, text="Close", command=popup.destroy).pack(pady=10)
            
        except Exception as e:
            messagebox.showerror("API Error", f"Failed to lookup noun: {str(e)}")

    # === CORE APPLICATION METHODS ===

    def prompt_inputbox(self):
        """Send user input to ChatGPT and display responses"""
        # Refuse to send prompts while a comprehension session is active
        if getattr(self, 'reading_comprehension_active', False) or getattr(self, 'current_questions', None):
            try:
                messagebox.showwarning("Busy", "A comprehension session is active. Use 'Eval.Answer' to evaluate answers.")
            except Exception:
                pass
            return

        content = self.input_textbox.get(1.0, tk.END).strip()
        if not content:
            return

        self.conversation_history.append({"role": "user", "content": content})

        try:
            response = self.client.chat.completions.create(
                model="gpt-5.5",
                messages=self.conversation_history,
                reasoning_effort="high"  # Choose from: "low", "medium", "high", or "xhigh"
            )
            answer = response.choices[0].message.content.strip()

            self.conversation_history.append({"role": "assistant", "content": answer})
            self.ai_responses_textbox.insert(tk.END, f"You: {content} \n\n AI: {answer}\n\n")

        except Exception as e:
            self.root.after(0, messagebox.showerror, "Chat Error", f"An error occurred: {e}")

    def clear_input_textbox(self):
        """Clear the input textbox"""
        self.input_textbox.delete(1.0, tk.END)

    def create_vocabulary(self):
        """AI creates vocabulary from txt file.

        Warn only if the `Vocabulary (Current)` textbox contains content. If it does,
        ask the user whether to save the existing vocabulary, overwrite it, or cancel.
        """
        self.check_vocabulary_and_warn(self._create_vocabulary_impl)

    def check_vocabulary_and_warn(self, operation_callback, *args):
        """Prompt the user only if the Vocabulary textbox already contains text.

        Yes = save current vocabulary (calls `save_vocabulary`) then continue
        No  = continue and overwrite without saving
        Cancel = abort
        """
        try:
            vocab_content = self.vocabulary_textbox.get(1.0, tk.END).strip()
        except Exception:
            vocab_content = ''

        if vocab_content:
            prompt = "Vocabulary textbox contains text. Save current vocabulary before creating a new one?"
            choice = messagebox.askyesnocancel("Vocabulary Not Empty", prompt, parent=self.root)
            if choice is None:
                return False
            elif choice:
                try:
                    self.save_vocabulary()
                except Exception as e:
                    messagebox.showerror("Save Error", f"Failed to save vocabulary: {e}", parent=self.root)

        operation_callback(*args)
        return True

    def _create_vocabulary_impl(self):
        """Actual implementation of create_vocabulary"""
        filename = filedialog.askopenfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if not filename:
            return

        try:
            with open(filename, 'r', encoding='utf-8-sig') as file:
                content = file.read()

            configure_openai()

            prompt = """You are a German-English linguistic analysis tool. Your task is to process a German text, filter it based on a custom stopword list, and then generate a formatted vocabulary list with specific grammatical information and English translations.

            Give me a vocabulary list with English translations (max. 3) from the the German text.

            Stopword List: Oh, nein, ya, oder, der, die, das, Montag, Dienstag, Mittwoch, Donnerstag, Freitag, Samstag, Sonntag, Januar, Februar, März, April, Mai, Juni, Juli, August, September, Oktober, November, Dezember, ich, du, er, sie, es, wir, ihr, Sie, in, an, auf,
            unter, über, vor, hinter, neben, zwischen, mit, nach, bei, seit, von, zu, für, durch, um, und, aber, gegen, ohne, am, zur, Man, Frau, Kind, mich, dich, sich, uns, euch, ihnen, nicht, ja, nun, ob, ist, sein, war, waren, haben, hat, gehabt, wurde, wurden, wird, 
            Frühling, Sommer, Herbst, Winter, Wasser, Feuer, Erde, Luft, Himmel, Sonne, Mond, Stern, Tag, Nacht, Zeit, Jahr, heute, morgen, gestern, immer, oft, selten, manchmal, viel, wenig, mehr, weniger, gut, schlecht, 
            gute, großer, kleine, schön, alt, jung, neu, lang, kurz, schnell, langsam, hoch, niedrig, warm, kalt, Dorf, Geschichte, Mensch, Leben, Arbeit, Stadt, Land, Auto, Buch, Musik, Sprache, Frage, Antwort, Weg, Hand, Auge, Kopf, Herz,
            Freund, Liebe, Familie, Schule, Universität, Lehrer, Schüler, Essen, Trinken, Geld, Kleidung, Haus, Baum, Tier, Hund, Katze, Vogel, Fisch, Straße, Brücke, Berg, Fluss, Meer, Himmel.
            immer, oft, selten, manchmal, viel, wenig, mehr, weniger, gut, schlecht, man,
Rules: 
1) All output should be in plain text, i.e. list entries should not be preceded by numbers, asterisks, bullets, etc.
2) for any verb form or type you encounter, return the three basic forms in German: Infinitiv, [Präteritum, Partizip II] = translation1, translation2, translation3, for example: if you encounter 'sprichst' or 'sprachen' or any other form of the same verb, you output: sprechen, [sprach, gesprochen] = speak, say, relate.
3) Nouns: follow this example (singular first, then plural in brackets) for any noun form or case you encounter in the text, for example: Buch, das, [Bücher, die] = book, volume, ledger
4) Adjectives: From any form of an adjective, identify its positive (base) form and follow this example: schnell, [schneller, schnellsten] = fast, quick, rapid.
5) For Adverbs and All Other Word Types:

            Display the word in its base/dictionary form.

            Format: German Word = translation1, translation2, translation3

            Example: oft = often, frequently
6) All output should be in plain text.
7) Preserve the order of first appearance in the source text. For each vocabulary entry, use the first occurrence of the word or inflected form represented by its dictionary form. Do not alphabetize, group by part of speech, or reorder by frequency. For example, if "winziges" appears before "Schatz" in the source text, the entry for "winzig" must appear before the entry for "Schatz".
8) Output exactly one vocabulary entry per line, with no blank lines between entries."""

            response = self.client.chat.completions.create(
                model="gpt-5.5",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant for language study."},
                    {"role": "user", "content": f"{prompt}\n\n{content}"}
                ]
            )
            auto_vocabulary = response.choices[0].message.content or ""
            auto_vocabulary = "\n".join(
                line.strip() for line in auto_vocabulary.splitlines() if line.strip()
            )

            self.vocabulary_textbox.delete(1.0, tk.END)
            self.vocabulary_textbox.insert(tk.END, auto_vocabulary)

        except FileNotFoundError:
            self.vocabulary_textbox.delete(1.0, tk.END)
            self.vocabulary_textbox.insert(tk.END, "Error: File not found.")
        except Exception as e:
            self.vocabulary_textbox.delete(1.0, tk.END)
            self.vocabulary_textbox.insert(tk.END, f"An error occurred: {e}")

    # === FILE OPERATION METHODS ===

    def load_vocabulary(self):
        """Load vocabulary file with related files"""
        popup = tk.Toplevel(self.root)
        popup.title("Load Vocabulary")
        popup.configure(bg="#222")
        popup.geometry("300x150")
        popup.transient(self.root)
        popup.grab_set()

        tk.Label(popup, text="Choose an option:", bg="#222", fg="white").pack(pady=10)

        def load_recent():
            popup.destroy()
            if not self.recent_voc_files:
                messagebox.showinfo("No Recent Files", "No recent vocabulary files found.")
                return
            recent_popup = tk.Toplevel(self.root)
            recent_popup.title("Select Recent Vocabulary")
            recent_popup.configure(bg="#222")
            recent_popup.geometry("500x250")
            recent_popup.transient(self.root)
            recent_popup.grab_set()
            tk.Label(recent_popup, text="Select a recent vocabulary file:", bg="#222", fg="white").pack(pady=10)
            combo = ttk.Combobox(recent_popup, values=self.recent_voc_files, width=80)
            combo.pack(pady=5)
            def load_selected():
                selected = combo.get()
                if selected:
                    recent_popup.destroy()
                    self.load_vocabulary_from_file(selected)
            ttk.Button(recent_popup, text="Load", command=load_selected).pack(pady=5)

        def select_other():
            popup.destroy()
            filename = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
            if filename:
                self.load_vocabulary_from_file(filename)

        ttk.Button(popup, text="Load Recent Vocabulary", style='SmallLightPurple.TButton', command=load_recent).pack(pady=5)
        ttk.Button(popup, text="Select Other Vocabulary", style='SmallGrayBlue.TButton', command=select_other).pack(pady=5)

    def save_vocabulary(self):
        """Save vocabulary to file"""
        filename = None  # Initialize filename to None
        
        if not self.current_voc_file:
            # First save - ask for filename
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt")]
            )
            if not filename:  # User cancelled
                return

            nwext = os.path.splitext(filename)[0]
            if '_VOC' not in filename:
                filename = nwext + '_VOC.txt'
            self.current_voc_file = filename
        else:
            # Subsequent saves - ask whether to overwrite or create new
            choice = messagebox.askyesnocancel(
                "Save Options",
                f"Overwrite existing file?\n{self.current_voc_file}\n\n"
                "Yes = Overwrite\nNo = Save as new file\nCancel = Abort")

            if choice is None:  # User cancelled
                return
            elif choice:  # Overwrite
                filename = self.current_voc_file
            else:  # Save as new file
                filename = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("Text files", "*.txt")]
                )
                if filename:
                    nwext = os.path.splitext(filename)[0]
                    if '_VOC' not in filename:
                        filename = nwext + '_VOC.txt'
                    self.current_voc_file = filename
                else:
                    return  # User cancelled

        # Update label if we have a current filename set
        try:
            self.update_vocabulary_label_path()
        except Exception:
            pass

        if filename:  # Now filename is guaranteed to be defined
            with open(filename, 'w', encoding='utf-8-sig') as file:
                content = self.vocabulary_textbox.get(1.0, tk.END)
                file.write(content)
                if filename in self.recent_voc_files:
                    self.recent_voc_files.remove(filename)
                self.recent_voc_files.insert(0, filename)
                while len(self.recent_voc_files) > 20:
                    self.recent_voc_files.pop()
                self.save_recent_voc_files()
            messagebox.showinfo("Success", f"File saved successfully at:\n{filename}")
            self.set_baseline('Vocabulary (Current)')
            return True
        return False

    def load_vocabulary_from_file(self, filename):
        """Load a vocabulary file, show it in the current vocabulary textbox, and update recent history."""
        if not filename:
            return

        if not (filename.endswith("_VOC.txt") or "_VOC.txt" in filename):
            messagebox.showwarning(
                "Invalid File Type",
                "The selected file is not a vocabulary file.\n\nPlease select a file that ends with '_VOC.txt'."
            )
            return

        self.current_voc_file = filename

        try:
            with open(filename, 'r', encoding='utf-8-sig') as file:
                content = file.read()
        except FileNotFoundError:
            messagebox.showerror("File Not Found", f"Could not open file:\n{filename}")
            return
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read vocabulary file:\n{e}")
            return

        try:
            self.update_vocabulary_label_path()
        except Exception:
            pass

        self.vocabulary_textbox.delete(1.0, tk.END)
        self.vocabulary_textbox.insert(tk.END, content)
        self.vocabulary = [line.strip() for line in content.splitlines() if line.strip()]
        self.set_baseline('Vocabulary (Current)')
        self.load_current_voc += 1
        self.load_test_file()

        if filename in self.recent_voc_files:
            self.recent_voc_files.remove(filename)
        self.recent_voc_files.insert(0, filename)
        while len(self.recent_voc_files) > 20:
            self.recent_voc_files.pop()
        self.save_recent_voc_files()

        response = messagebox.askyesno(
            "Load Related Files",
            "Do you want to also load the corresponding Study Text and Translation files?"
        )

        if response:
            base_name = filename.replace("_VOC.txt", "")
            study_text_file = base_name + "_TXT.txt"
            translation_file = base_name + "_TRA.txt"

            if os.path.exists(study_text_file):
                try:
                    with open(study_text_file, 'r', encoding='utf-8-sig') as file:
                        content = file.read()
                        self.current_study_file = study_text_file
                        title = self.extract_title_from_text(content)
                        self.update_study_text_label(title)
                        cleaned_content = self.remove_title_line(content)
                        self.study_textbox.delete(1.0, tk.END)
                        self.study_textbox.insert(tk.END, cleaned_content)
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to load study text: {str(e)}")

            if os.path.exists(translation_file):
                try:
                    with open(translation_file, 'r', encoding='utf-8-sig') as file:
                        content = file.read()
                        self.current_translation_file = translation_file
                        title = self.extract_title_from_text(content)
                        self.update_translation_label(title)
                        cleaned_content = self.remove_title_line(content)
                        self.translation_textbox.delete(1.0, tk.END)
                        self.translation_textbox.insert(tk.END, cleaned_content)
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to load translation: {str(e)}")

    # === VOCABULARY TESTING METHODS ===

    def load_test_file(self):
        """Load test file for vocabulary testing"""
        if self.load_current_voc > 0:
            filename = self.current_voc_file
        else:
            self.count_test_num = 0
            filename = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        if filename:
            self.count_test_num = 0
            self.test_ended = False
            self.flip_mode = False
            self.total_questions = 0
            self.correct_answers = 0
            self.score = 0
            self.score_label.config(text="0%")
            self.test_filename_label.config(text=f"File is: {filename}")
            with open(filename, 'r', encoding='utf-8-sig') as file:
                self.vocabulary = [line.strip() for line in file.readlines() if line.strip()]
            self.display_random_word()
            self.load_current_voc = 0

    def display_random_word(self):
        """Display a random word for testing"""
        if not self.vocabulary:
            self.test_textbox.delete(1.0, tk.END)
            self.test_textbox.insert(tk.END, "No vocabulary loaded. Click again!\n")
            return

        self.current_word = random.choice(self.vocabulary)
        self.example_word_entry.delete(0, tk.END)
        self.test_textbox.delete(1.0, tk.END)
        self.test_textbox.insert(tk.END, "Please translate the following:\n")

        self.count_test_num += 1
        self.count_test_num_label.config(text=f"{self.count_test_num}")

        try:
            parts = self.current_word.split('=')
            german_part = parts[0].strip()
            english_part = parts[1].strip()
        except IndexError:
            self.highlight_malformed_vocabulary_line()
            self.test_textbox.insert(tk.END, "⚠️ Malformed vocabulary line.\n")
            return

        if self.flip_mode:
            self.test_textbox.insert(tk.END, f"--> {english_part}\n")
        else:
            self.test_textbox.insert(tk.END, f"--> {german_part}\n")
            self.example_word_entry.insert(tk.END, f"{german_part}\n")

        self.answer_entry.delete(0, tk.END)

        if not self.flip_mode:
            english_entries = [e.strip().lower() for e in english_part.split(',')]
            if any(entry.startswith("to ") for entry in english_entries):
                self.answer_entry.delete(0, tk.END)
                self.answer_entry.insert(0, "to ")
                self.answer_entry.update_idletasks()

    def toggle_flip_mode(self):
        """Toggle between German->English and English->German testing"""
        self.flip_mode = not self.flip_mode
        self.count_test_num = 0
        if self.test_ended:
            self.test_ended = False
            self.total_questions = 0
            self.correct_answers = 0
            self.score = 0
            self.score_label.config(text="0%")
        self.display_random_word()

    def next_word(self):
        """Display next word"""
        self.display_random_word()

    def clear_input(self):
        """Clear answer input"""
        self.answer_entry.delete(0, tk.END)

    def highlight_malformed_vocabulary_line(self):
        """Highlight the line above the malformed vocabulary entry."""
        try:
            textbox = self.vocabulary_textbox
            textbox.tag_remove("malformed_context", "1.0", tk.END)
            for line_number in range(1, int(textbox.index(tk.END).split('.')[0])):
                line = textbox.get(f"{line_number}.0", f"{line_number}.end").strip()
                if line != self.current_word.strip():
                    continue

                highlight_line = max(1, line_number - 1)
                textbox.tag_add(
                    "malformed_context",
                    f"{highlight_line}.0",
                    f"{highlight_line + 1}.0"
                )
                textbox.see(f"{highlight_line}.0")
                return
        except (AttributeError, tk.TclError):
            pass

    def append_current_vocabulary_to_filter(self):
        """Append only words from the current vocabulary that are not in the filter file.

        The displayed Vocabulary (Current) textbox is left untouched. We only compare its
        contents against Voc-Filter_VOC.txt and append missing entries to that filter.
        """
        try:
            vocab_text = self.vocabulary_textbox.get(1.0, tk.END)
        except Exception as e:
            messagebox.showerror("Vocabulary Error", f"Could not read Vocabulary (Current): {e}", parent=self.root)
            return

        current_entries = []
        current_german_entries = set()
        for line in vocab_text.splitlines():
            item = line.strip()
            if item:
                german_entry = item.split('=', 1)[0].strip().casefold()
                if german_entry and german_entry not in current_german_entries:
                    current_entries.append(item)
                    current_german_entries.add(german_entry)

        if not current_entries:
            messagebox.showinfo("No vocabulary", "The Vocabulary (Current) textbox is empty.", parent=self.root)
            return

        filter_path = r'C:\Users\George\Desktop\MeinDeutsch_Windows\Voc-Filter_VOC.txt'

        try:
            existing_german_entries = set()
            if os.path.exists(filter_path):
                with open(filter_path, 'r', encoding='utf-8-sig') as f:
                    for line in f:
                        item = line.strip()
                        if item:
                            german_entry = item.split('=', 1)[0].strip().casefold()
                            if german_entry:
                                existing_german_entries.add(german_entry)

            new_entries = []
            for item in current_entries:
                german_entry = item.split('=', 1)[0].strip().casefold()
                if german_entry not in existing_german_entries:
                    new_entries.append(item)
                    existing_german_entries.add(german_entry)

            if not new_entries:
                messagebox.showinfo("No new entries", "All entries already exist in the filter file.", parent=self.root)
                return

            needs_separator = os.path.exists(filter_path) and os.path.getsize(filter_path) > 0
            if needs_separator:
                with open(filter_path, 'rb') as f:
                    f.seek(-1, os.SEEK_END)
                    needs_separator = f.read(1) not in (b'\n', b'\r')

            with open(filter_path, 'a', encoding='utf-8', newline='') as f:
                if needs_separator:
                    f.write('\n')
                for item in new_entries:
                    f.write(item + '\n')

            popup = tk.Toplevel(self.root)
            popup.title("Appended to Filter")
            popup.configure(bg="#222")
            popup.geometry("420x280")
            popup.transient(self.root)
            popup.grab_set()

            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
            popup.update_idletasks()
            x = max(10, screen_w - popup.winfo_width() - 30)
            y = max(40, min(120, screen_h // 12))
            popup.geometry(f"420x280+{x}+{y}")

            tk.Label(popup, text=f"Added {len(new_entries)} new item(s) to filter:", bg="#222", fg="white", font=("Helvetica", 9, "bold")).pack(pady=(10, 4))
            text_widget = scrolledtext.ScrolledText(popup, width=52, height=15, bg="#333", fg="white", wrap=tk.WORD)
            text_widget.pack(padx=10, pady=(0, 10), fill=tk.BOTH, expand=True)
            text_widget.insert(tk.END, '\n'.join(new_entries))
            text_widget.configure(state='disabled')

        except Exception as e:
            messagebox.showerror("Filter Error", f"Failed to update filter file: {e}", parent=self.root)

    def append_word_to_filter(self):
        """Append the matching translation shown in AI responses to the filter."""
        word = self.dictionary_entry.get().strip()
        if not word:
            messagebox.showwarning("No word", "Please enter a word to append.", parent=self.root)
            return

        try:
            responses = self.ai_responses_textbox.get("1.0", tk.END)
        except Exception as e:
            messagebox.showerror("AI Responses Error", f"Could not read AI responses: {e}", parent=self.root)
            return

        def german_headword(german_entry):
            headword = german_entry.split(",", 1)[0].strip()
            return re.sub(r"\s+\([^()]*\)$", "", headword).strip()

        entry = None
        response_lines = responses.splitlines()
        for line_number, line in enumerate(response_lines):
            candidate = line.strip()
            if candidate[:3].casefold() == "ai:":
                candidate = candidate[3:].strip()
            entry_match = re.fullmatch(r"(.+?)\s*=\s*(\S.*)", candidate)
            if entry_match:
                german_entry = entry_match.group(1).strip()
                german_word = german_headword(german_entry)
                if german_word.casefold() == word.casefold():
                    entry = (
                        f"{german_word} = {entry_match.group(2).strip()}"
                        if german_word != german_entry.split(",", 1)[0].strip()
                        else candidate
                    )
                continue

            found_match = re.match(
                r"^(?:\[FILTER\]\s*)?Found:\s*(.+)$",
                line.strip(),
                flags=re.IGNORECASE,
            )
            if not found_match:
                continue

            detail_line_number = line_number + 1
            while detail_line_number < len(response_lines) and not response_lines[detail_line_number].strip():
                detail_line_number += 1
            if detail_line_number >= len(response_lines):
                continue

            detail_match = re.match(
                r"^(Meanings|German):\s*(.+)$",
                response_lines[detail_line_number].strip(),
                flags=re.IGNORECASE,
            )
            if not detail_match:
                continue

            found_value = found_match.group(1).strip()
            detail_value = detail_match.group(2).strip()
            if detail_match.group(1).casefold() == "german":
                german_entry = detail_value
                english_meanings = found_value
                found_word_matches = word.casefold() in {
                    item.strip().casefold() for item in found_value.split(",")
                }
            else:
                german_entry = found_value
                english_meanings = detail_value
                found_word_matches = False

            german_word = german_headword(german_entry)
            if german_word.casefold() == word.casefold() or found_word_matches:
                normalized_entry = (
                    f"{german_word} = {english_meanings}"
                    if german_word != german_entry.split(",", 1)[0].strip()
                    else f"{german_entry} = {english_meanings}"
                )
                entry = normalized_entry

        if entry is None:
            messagebox.showwarning(
                "Translation not found",
                f"No translation for '{word}' was found in AI Responses.",
                parent=self.root,
            )
            return

        filter_path = r'C:\Users\George\Desktop\MeinDeutsch_Windows\Voc-Filter_VOC.txt'
        entry_word = german_headword(entry.split('=', 1)[0])
        try:
            if os.path.exists(filter_path):
                with open(filter_path, 'r', encoding='utf-8-sig') as f:
                    for line in f:
                        existing_word = german_headword(line.split('=', 1)[0])
                        if existing_word.casefold() == entry_word.casefold():
                            messagebox.showinfo(
                                "Already in filter",
                                f"'{entry_word}' is already in Voc-Filter_VOC.txt.",
                                parent=self.root,
                            )
                            return

            needs_separator = os.path.exists(filter_path) and os.path.getsize(filter_path) > 0
            if needs_separator:
                with open(filter_path, 'rb') as f:
                    f.seek(-1, os.SEEK_END)
                    needs_separator = f.read(1) not in (b'\n', b'\r')

            with open(filter_path, 'a', encoding='utf-8', newline='') as f:
                if needs_separator:
                    f.write('\n')
                f.write(entry + '\n')
        except Exception as e:
            messagebox.showerror("Filter Update Error", f"Failed to append entry to Voc-Filter_VOC.txt: {e}", parent=self.root)
            return

        messagebox.showinfo("Entry appended", f"Appended to Voc-Filter_VOC.txt:\n{entry}", parent=self.root)

    def append_vocabulary_to_file(self):
        """Append the current vocabulary textbox contents to a user-selected file."""
        content = self.vocabulary_textbox.get(1.0, tk.END).strip()
        if not content:
            messagebox.showwarning(
                "No Vocabulary",
                "The Vocabulary (Current) textbox is empty.",
                parent=self.root
            )
            return

        filename = filedialog.askopenfilename(
            title="Select file to append vocabulary to",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            parent=self.root
        )
        if not filename:
            return

        try:
            with open(filename, "a", encoding="utf-8-sig", newline="") as file:
                if os.path.exists(filename) and os.path.getsize(filename) > 0:
                    with open(filename, "rb") as existing_file:
                        existing_file.seek(-1, os.SEEK_END)
                        if existing_file.read(1) not in (b"\n", b"\r"):
                            file.write("\n")
                file.write(content + "\n")
            messagebox.showinfo("Append Complete", f"Vocabulary appended to:\n{filename}", parent=self.root)
        except Exception as e:
            messagebox.showerror("Append Error", f"Could not append vocabulary:\n{e}", parent=self.root)

    def check_answer(self, event=None):
        """Check user's answer"""
        if self.test_ended:
            return "break" if event else None

        user_input_raw = self.answer_entry.get().strip()
        user_answer = user_input_raw.lower()

        if user_answer.startswith("to "):
            user_answer = user_answer[3:].strip()

        if self.flip_mode:
            correct_answers_raw = self.current_word.split(' = ')[0].split(', ')
        else:
            correct_answers_raw = self.current_word.split(' = ')[1].split(', ')

        correct_answers_normalized = [
            answer.lower().strip()[3:].strip() if answer.lower().strip().startswith("to ")
            else answer.lower().strip()
            for answer in correct_answers_raw
        ]

        self.total_questions += 1

        if user_answer in correct_answers_normalized:
            self.test_textbox.insert(tk.END, "*** Congratulations!!! ***\n")
            self.test_textbox.insert(tk.END, f"*** YES, the correct answer is: {', '.join(correct_answers_raw)} ***\n")
            self.correct_answers += 1
        else:
            self.test_textbox.insert(tk.END, f"*** You wrote:  {user_input_raw}\n I'm sorry. The correct answer is: {', '.join(correct_answers_raw)} ***\n")
            self.save_failed_word()

        if self.total_questions > 0:
            self.score = round((self.correct_answers / self.total_questions) * 100)
            self.score_label.config(text=f"{self.score}%")

        self.clear_input()

    def save_failed_word(self):
        """Save failed word to revision file"""
        filename = "revise-de_VOC.txt" if not self.flip_mode else "revise-en_VOC.txt"
        missed_line = self.current_word.strip()
        script_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(script_dir, filename)

        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                lines = f.read().splitlines()
        except FileNotFoundError:
            lines = []

        if missed_line not in lines:
            with open(file_path, 'a', encoding='utf-8-sig') as f:
                f.write(missed_line + "\n")

        current_mistakes_path = os.path.join(script_dir, "current_mistakes_TXT.txt")
        try:
            with open(current_mistakes_path, 'r', encoding='utf-8-sig') as f:
                current_mistakes = f.read().splitlines()
        except FileNotFoundError:
            current_mistakes = []
        except Exception as e:
            messagebox.showerror(
                "Mistake Save Error",
                f"Could not read the current mistakes file:\n{e}",
                parent=self.root,
            )
            return

        if missed_line.casefold() not in {line.strip().casefold() for line in current_mistakes}:
            try:
                with open(current_mistakes_path, 'a', encoding='utf-8-sig') as f:
                    f.write(missed_line + "\n")
            except Exception as e:
                messagebox.showerror(
                    "Mistake Save Error",
                    f"Could not save the missed word:\n{e}",
                    parent=self.root,
                )

    def revise_current_mistakes(self):
        """Load the accumulated mistakes and start a new vocabulary test."""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(script_dir, "current_mistakes_TXT.txt")

        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                mistakes = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            messagebox.showinfo(
                "No Current Mistakes",
                "No current mistakes have been saved yet.",
                parent=self.root,
            )
            return
        except Exception as e:
            messagebox.showerror(
                "Mistake Load Error",
                f"Could not load the current mistakes file:\n{e}",
                parent=self.root,
            )
            return

        if not mistakes:
            messagebox.showinfo(
                "No Current Mistakes",
                "The current mistakes file is empty.",
                parent=self.root,
            )
            return

        self.vocabulary = mistakes
        self.count_test_num = 0
        self.test_ended = False
        self.flip_mode = False
        self.total_questions = 0
        self.correct_answers = 0
        self.score = 0
        self.score_label.config(text="0%")
        self.test_filename_label.config(text=f"File is: {file_path}")
        self.display_random_word()

    def pass_vocabulary_through_filter(self):
        """Remove current vocabulary entries whose German headwords are in filter_VOC.txt."""
        try:
            current_content = self.vocabulary_textbox.get("1.0", "end-1c")
            top_visible_index = self.vocabulary_textbox.index("@0,0")
            top_visible_line, top_visible_column = (
                int(part) for part in top_visible_index.split(".", 1)
            )
        except tk.TclError as error:
            messagebox.showerror(
                "Vocabulary Error",
                f"Could not read Vocabulary (Current): {error}",
                parent=self.root,
            )
            return

        if not current_content.strip():
            messagebox.showinfo(
                "No vocabulary",
                "The Vocabulary (Current) textbox is empty.",
                parent=self.root,
            )
            return

        filter_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "filter_VOC.txt"
        )
        try:
            with open(filter_path, "r", encoding="utf-8-sig") as filter_file:
                filter_content = filter_file.read()
        except OSError as error:
            messagebox.showerror(
                "Filter Error",
                f"Could not read filter_VOC.txt:\n{error}",
                parent=self.root,
            )
            return

        def german_headword(entry):
            german_entry = entry.split("=", 1)[0].strip()
            return german_entry.split(",", 1)[0].strip().casefold()

        filter_headwords = set()
        for line in filter_content.splitlines():
            headword = german_headword(line)
            if headword:
                filter_headwords.add(headword)

        if not filter_headwords:
            messagebox.showinfo(
                "Empty filter",
                "filter_VOC.txt contains no vocabulary entries.",
                parent=self.root,
            )
            return

        remaining_lines = []
        removed_count = 0
        remaining_lines_before_view = 0
        top_line_was_removed = False
        for line_number, line in enumerate(
            current_content.splitlines(keepends=True), start=1
        ):
            entry = line.rstrip("\r\n")
            if german_headword(entry) in filter_headwords:
                removed_count += 1
                if line_number == top_visible_line:
                    top_line_was_removed = True
            else:
                remaining_lines.append(line)
                if line_number < top_visible_line:
                    remaining_lines_before_view += 1

        if not removed_count:
            messagebox.showinfo(
                "Filter complete",
                "No Vocabulary (Current) entries matched filter_VOC.txt.",
                parent=self.root,
            )
            return

        remaining_content = "".join(remaining_lines)
        if not any(line.strip() for line in remaining_content.splitlines()):
            remaining_content = ""

        self.vocabulary_textbox.delete("1.0", tk.END)
        self.vocabulary_textbox.insert("1.0", remaining_content)
        restored_line = remaining_lines_before_view + 1
        restored_column = 0 if top_line_was_removed else top_visible_column
        self.vocabulary_textbox.yview(f"{restored_line}.{restored_column}")
        self.vocabulary = [
            line.strip() for line in remaining_content.splitlines() if line.strip()
        ]

        messagebox.showinfo(
            "Filter complete",
            f"Removed {removed_count} entries from Vocabulary (Current). "
            f"{len(self.vocabulary)} entries remain.\n\n"
            "The original vocabulary file was not overwritten. Use SAVE-VOC to save the result.",
            parent=self.root,
        )

    def load_filter_vocabulary(self):
        """Load filter vocabulary from Voc-Filter_VOC.txt into the Vocabulary textbox"""
        filter_file_path = r'C:\Users\George\Desktop\MeinDeutsch_Windows\Voc-Filter_VOC.txt'
        
        try:
            with open(filter_file_path, 'r', encoding='utf-8-sig') as file:
                content = file.read()
        except FileNotFoundError:
            messagebox.showerror("File Not Found", f"Could not open file:\n{filter_file_path}")
            return
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read filter vocabulary file:\n{e}")
            return
        
        # Clear and load the vocabulary textbox
        self.vocabulary_textbox.delete(1.0, tk.END)
        self.vocabulary_textbox.insert(tk.END, content)
        self.vocabulary = [line.strip() for line in content.splitlines() if line.strip()]
        self.current_voc_file = filter_file_path
        
        # Update the vocabulary label
        try:
            self.update_vocabulary_label_path()
        except Exception:
            pass
        
        # Load test file if available
        self.load_current_voc += 1
        self.load_test_file()
        
        messagebox.showinfo("Success", "Filter vocabulary loaded successfully!")
    
    def load_revision_file(self):
        """Load revision file for mistake review"""
        # Always load the German revision file when Revise Mistakes is clicked
        filename = "revise-de_VOC.txt"
        script_dir = os.path.dirname(os.path.abspath(__file__))
        found_path = None
        for base in (script_dir, os.getcwd()):
            path = os.path.join(base, filename)
            if os.path.exists(path):
                found_path = path
                break

        self.vocabulary = []
        self.test_textbox.delete(1.0, tk.END)

        if not found_path:
            self.test_textbox.insert(tk.END, f"No revision file found: {filename}\n")
        else:
            try:
                with open(found_path, 'r', encoding='utf-8-sig') as f:
                    items = [line.strip() for line in f.readlines() if line.strip()]
                # preserve order and uniqueness
                seen = set()
                merged = []
                for it in items:
                    if it not in seen:
                        seen.add(it)
                        merged.append(it)
                self.vocabulary = merged
                if self.vocabulary:
                    self.test_textbox.insert(tk.END, f"Loaded {len(self.vocabulary)} revision items from {os.path.basename(found_path)}\n")
                else:
                    self.test_textbox.insert(tk.END, f"Revision file found but contains no items: {os.path.basename(found_path)}\n")
            except Exception as e:
                self.test_textbox.insert(tk.END, f"Failed to read revision file: {e}\n")

        # Show the next test word (or message if none)
        self.display_random_word()

    # === READING COMPREHENSION ===

    def show_reading_comprehension_options(self):
        """Show popup with options to read entire text or from clipboard"""
        options_window = tk.Toplevel(self.root)
        options_window.title("Reading Comprehension Options")
        options_window.configure(bg="#222")
        options_window.geometry("450x200")
        
        # Center the window
        options_window.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (options_window.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (options_window.winfo_height() // 2)
        options_window.geometry(f"+{x}+{y}")
        
        # Instructions label
        tk.Label(
            options_window,
            text="Choose which text to use for comprehension questions:",
            bg="#222",
            fg="white",
            font=("Arial", 11)
        ).pack(pady=15)
        
        # Button frame
        button_frame = tk.Frame(options_window, bg="#222")
        button_frame.pack(pady=20)
        
        # Button 1: Read entire text (warm peach pastel)
        btn_entire = tk.Button(
            button_frame,
            text="Read the\nEntire Text",
            bg="#FFDCC1",
            fg="#333333",
            font=("Arial", 11, "bold"),
            width=15,
            height=3,
            cursor="hand2",
            activebackground="#FFD4B4",
            activeforeground="#333333",
            command=lambda: self._handle_reading_selection("entire", options_window)
        )
        btn_entire.pack(side=tk.LEFT, padx=10)
        
        # Button 2: Read from clipboard (warm coral pastel)
        btn_clipboard = tk.Button(
            button_frame,
            text="Read from\nClipboard",
            bg="#FFCCBB",
            fg="#333333",
            font=("Arial", 11, "bold"),
            width=15,
            height=3,
            cursor="hand2",
            activebackground="#FFBAAA",
            activeforeground="#333333",
            command=lambda: self._handle_reading_selection("clipboard", options_window)
        )
        btn_clipboard.pack(side=tk.LEFT, padx=10)
        
        # Cancel button
        tk.Button(
            options_window,
            text="Cancel",
            bg="#666666",
            fg="white",
            font=("Arial", 10),
            width=15,
            cursor="hand2",
            command=options_window.destroy
        ).pack(pady=15)

    def _handle_reading_selection(self, source, popup_window):
        """Handle reading comprehension based on selected source"""
        popup_window.destroy()
        
        if source == "entire":
            text = self.study_textbox.get(1.0, tk.END).strip()
            if not text:
                messagebox.showwarning("No Text", "Please load some text into the Study Text Box first.")
                return
        elif source == "clipboard":
            try:
                text = self.root.clipboard_get().strip()
                if not text:
                    messagebox.showwarning("Empty Clipboard", "The clipboard is empty. Please copy some text first.")
                    return
            except Exception as e:
                messagebox.showerror("Clipboard Error", f"Could not read from clipboard: {e}")
                return
        
        self.generate_comprehension_questions(text)

    def generate_comprehension_questions(self, text):
        """Generate comprehension questions based on provided text"""
        if not text:
            messagebox.showwarning("No Text", "No text provided for comprehension questions.")
            return
        
        prompt = f"""
        Based on the following German text, create 2-5 comprehension questions in German. 
        The questions should test understanding of the text and should be appropriate for a German language learner.
        
        Text:
        {text}
        
        Please provide only the questions, numbered, without any additional text or explanations.
        """
        
        self.conversation_history.append({"role": "user", "content": prompt})
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-5.5",
                messages=self.conversation_history,
            )
            
            questions = response.choices[0].message.content.strip()
            # Parse and start a reading comprehension session
            self.parse_reading_questions(questions)
            self.start_reading_comprehension_session()
            
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {e}")

    # === HELPER METHODS ===

    def extract_title_from_text(self, text_content):
        """Extract title from first line if it starts with 'Title:' or 'URL:'"""
        lines = text_content.split('\n')
        if lines and (lines[0].startswith('Title:') or lines[0].startswith('URL:')):
            return lines[0].split(':', 1)[1].strip()
        return 'Title?'

    def remove_title_line(self, text_content):
        """Remove the first line if it contains Title: or URL:"""
        lines = text_content.split('\n')
        if lines and (lines[0].startswith('Title:') or lines[0].startswith('URL:')):
            return '\n'.join(lines[1:])
        return text_content

    def update_study_text_label(self, title):
        """Find and update the study text box label"""
        def search_widgets(widget):
            if isinstance(widget, tk.Label) and "Study Text Box" in widget.cget('text'):
                widget.config(text=f"Study Text Box: {title}")
                return True
            for child in widget.winfo_children():
                if search_widgets(child):
                    return True
            return False
        search_widgets(self.root)

    def update_translation_label(self, title):
        """Find and update the translation box label"""
        def search_widgets(widget):
            if isinstance(widget, tk.Label) and "Translation Box" in widget.cget('text'):
                widget.config(text=f"Translation Box: {title}")
                return True
            for child in widget.winfo_children():
                if search_widgets(child):
                    return True
            return False
        search_widgets(self.root)

    def check_content_and_warn(self, operation_callback, *args):
        """Check if study or translation boxes have content and warn user"""
        study_content = self.study_textbox.get(1.0, tk.END).strip()
        translation_content = self.translation_textbox.get(1.0, tk.END).strip()
        
        has_content = bool(study_content or translation_content)
        
        if has_content:
            message = "Warning: One or both text boxes already contain content:\n\n"
            
            if study_content:
                study_preview = study_content[:50] + "..." if len(study_content) > 50 else study_content
                message += f"• Study Box: '{study_preview}'\n"
            
            if translation_content:
                translation_preview = translation_content[:50] + "..." if len(translation_content) > 50 else translation_content
                message += f"• Translation Box: '{translation_preview}'\n\n"
            
            message += "Proceeding may overwrite this content. Continue?"
            
            result = messagebox.askyesno("Content Warning", message, icon="warning")
            
            if not result:
                return False
        
        operation_callback(*args)
        return True

    # === PLACEHOLDER METHODS FOR UNCHANGED FUNCTIONALITY ===

    def translate_study_text(self):
        """AI: Translate study file conditionally with content warning"""
        self.check_content_and_warn(self._translate_study_text_impl)

    def _translate_study_text_impl(self):
        """Actual implementation of translate_study_text (moved from original method)"""
        filename = filedialog.askopenfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if not filename:
            return
        try:
            with open(filename, 'r', encoding='utf-8-sig') as f:
                content = f.read()

            # Build the conditional translation prompt
            prompt = (
                "If the contents of the file are in German, then translate into English. "
                "However, if the contents of the file are in English then translate into German"
                "If the contents of the file are NEITHER in German or in English, then translate into English"
            )
            # Combine prompt and content
            full_prompt = f"{prompt}\n\n{content}"

            # Send to ChatGPT
            translated_text = self.ask_chatgpt(full_prompt, model_name="gpt-5.5")

            # Display the result
            self.translation_textbox.delete(1.0, tk.END)
            self.translation_textbox.insert(tk.END, translated_text)
        except FileNotFoundError:
            self.translation_textbox.delete(1.0, tk.END)
            self.translation_textbox.insert(tk.END, "Error: File not found.")
        except Exception as e:
            self.translation_textbox.delete(1.0, tk.END)
            self.translation_textbox.insert(tk.END, f"An error occurred: {e}")

    def en_to_de_translation(self):
        """Get the contents of a vocabulary file (_VOC) to construct sentences"""
        self.check_content_and_warn(self._en_to_de_translation_impl)

    def _en_to_de_translation_impl(self):
        """Actual implementation of en_to_de_translation"""
        filename = None
        word_pairs = []
        
        # First, check if we already have vocabulary loaded in the textbox
        vocab_content = self.vocabulary_textbox.get(1.0, tk.END).strip()
        
        if vocab_content:
            print("Using existing vocabulary from textbox")
            word_pairs = [line.strip() for line in vocab_content.splitlines() if line.strip()]
        else:
            vocabulary_directory = r"C:\Users\George\Desktop\German_Study_Files"
            if not os.path.isdir(vocabulary_directory):
                messagebox.showerror(
                    "Vocabulary Folder Not Found",
                    f"The vocabulary folder does not exist:\n{vocabulary_directory}",
                    parent=self.root
                )
                return

            messagebox.showwarning(
                "Vocabulary Required",
                "The Vocabulary (Current) textbox is empty. Select a _VOC.txt file of your choice.",
                parent=self.root
            )
            filename = filedialog.askopenfilename(
                title="Select a _VOC.txt vocabulary file",
                initialdir=vocabulary_directory,
                filetypes=[("Vocabulary files (*_VOC.txt)", "*_VOC.txt")],
                parent=self.root
            )
            
            if not filename:  # User cancelled the dialog
                return

            selected_directory = os.path.normcase(os.path.abspath(os.path.dirname(filename)))
            expected_directory = os.path.normcase(os.path.abspath(vocabulary_directory))
            try:
                is_in_vocabulary_directory = (
                    os.path.commonpath((expected_directory, selected_directory))
                    == expected_directory
                )
            except ValueError:
                is_in_vocabulary_directory = False

            if not is_in_vocabulary_directory:
                messagebox.showwarning(
                    "Invalid Folder",
                    "Please select a _VOC.txt file from the starting folder or one of its subfolders.",
                    parent=self.root
                )
                return

            if not os.path.basename(filename).lower().endswith("_voc.txt"):
                messagebox.showwarning(
                    "Invalid File Type",
                    "Only files ending in '_VOC.txt' are accepted.",
                    parent=self.root
                )
                return
                
            print(f"Selected file: {filename}")
            try:
                with open(filename, 'r', encoding='utf-8-sig') as file:
                    content = file.read()
                    word_pairs = [line.strip() for line in content.splitlines() if line.strip()]
            except Exception as e:
                messagebox.showerror("Error", f"Failed to process file: {str(e)}", parent=self.root)
                return

            self.current_voc_file = filename
            self.vocabulary_textbox.delete(1.0, tk.END)
            self.vocabulary_textbox.insert(tk.END, content)
            self.vocabulary = word_pairs.copy()
            self.update_vocabulary_label_path()
            self.set_baseline('Vocabulary (Current)')
        
        # Now create sentences from the word pairs
        if not word_pairs:
            messagebox.showwarning("Empty Vocabulary", "The vocabulary file or textbox is empty.")
            return
        
        # explain how to engage in this translation practice
        messagebox.showinfo("Instructions", 
                        "Study the sentences displayed in the 'Study Text Box'.\n\n"
                        "Use any other text box to write your translation per sentence.\n\n"
                        "DO NOT translate into the 'Translation Box' which can display "
                        "the correct translations by clicking 'Free-Hand Translation'")
        
        # Add a bit of random context to encourage varied responses
        variation_hints = [
            "Try to be creative and use different contexts.",
            "Give fresh and varied examples, avoid common textbook ones.",
            "Use different sentence structures or scenarios than before.",
            "Pick examples from different domains like travel, food, work, politics, science, fiction, etc.",
            "Avoid repeating any previous examples."
            "Your sentences should make sence in real life contexts."
        ]
        variation_hint = random.choice(variation_hints)

        # Build the specific prompt
        prompt = (
            "Use the English words or phrases from these vocabulary entries:\n" +
            "\n".join(word_pairs) +
            "\n\nCreate exactly 10 complete English sentences. "
            "Each sentence must naturally use one or more words or phrases from the vocabulary. "
            "Each sentence must contain at least 5 and no more than 15 words. "
            "Make every sentence meaningful, clear, grammatical, and natural. "
            "ONLY output the 10 sentences, with one sentence per line. "
            "Number the sentences but no translations, no explanations, no additional text. "
            "Example format:\n"
            "1) The cat sat on the mat\n"
            "2) She enjoys reading books beside the window\n"
            "... [8 more sentences]"
            f"{variation_hint}"
        )
        
        try:
            sentences = self.ask_chatgpt(prompt, model_name="gpt-5.5")
            self.study_textbox.delete(1.0, tk.END)
            self.study_textbox.insert(tk.END, sentences)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate sentences: {str(e)}", parent=self.root)
    
    def search_vocabulary(self, vocab_text, search_term, search_type, case_sensitive):
        """Search for terms in vocabulary text"""
        lines = vocab_text.split('\n')
        matches = []
        
        if not case_sensitive:
            search_term = search_term.lower()
        
        for i, line in enumerate(lines):
            if not line.strip() or '=' not in line:
                continue
                
            try:
                german, english = line.split('=', 1)
                german = german.strip()
                english = english.strip()
                
                if search_type in ["german", "both"]:
                    text_to_search = german if case_sensitive else german.lower()
                    if search_term in text_to_search:
                        matches.append((i, line, "german"))
                
                if search_type in ["english", "both"]:
                    text_to_search = english if case_sensitive else english.lower()
                    if search_term in text_to_search:
                        matches.append((i, line, "english"))
                        
            except ValueError:
                continue
        
        return matches
    
    def highlight_vocabulary_matches(self, matches, search_term, case_sensitive):
        """Highlight search matches in the vocabulary textbox"""
        self.clear_vocabulary_highlights()
        
        # Configure highlight tag
        self.vocabulary_textbox.tag_configure("search_highlight", background="yellow", foreground="black")
        
        for line_num, line, language in matches:
            # Calculate start position of the line
            start_pos = f"{line_num + 1}.0"
            
            if language == "german":
                # Highlight German part (before =)
                if '=' in line:
                    german_part = line.split('=', 1)[0]
                    start_idx = line.find(search_term) if case_sensitive else line.lower().find(search_term.lower())
                    if start_idx != -1 and start_idx < len(german_part):
                        start = f"{line_num + 1}.{start_idx}"
                        end = f"{line_num + 1}.{start_idx + len(search_term)}"
                        self.vocabulary_textbox.tag_add("search_highlight", start, end)
            else:
                # Highlight English part (after =)
                if '=' in line:
                    parts = line.split('=', 1)
                    if len(parts) > 1:
                        english_part = parts[1]
                        start_idx = line.find(search_term) if case_sensitive else line.lower().find(search_term.lower())
                        if start_idx != -1 and start_idx >= len(parts[0]):
                            # Adjust for the = sign
                            adjusted_start = start_idx
                            start = f"{line_num + 1}.{adjusted_start}"
                            end = f"{line_num + 1}.{adjusted_start + len(search_term)}"
                            self.vocabulary_textbox.tag_add("search_highlight", start, end)
        
        # Scroll to first match
        if matches:
            first_line = matches[0][0] + 1
            self.vocabulary_textbox.see(f"{first_line}.0")

    def clear_vocabulary_highlights(self):
        """Clear all search highlights"""
        self.vocabulary_textbox.tag_remove("search_highlight", "1.0", tk.END)

    def fetch_ai_examples(self, event=None):
        """
        Get up to two varied example sentences for a German word, with English translations.
        """
        import random

        entry = self.example_word_entry.get().strip()
        if not entry:
            return "break" if event else None

        # Add a bit of random context to encourage varied responses
        variation_hints = [
            "Try to be creative and use different contexts.",
            "Give fresh and varied examples, avoid common textbook ones.",
            "Use different sentence structures or scenarios than before.",
            "Pick examples from different domains like travel, food, or work.",
            "Avoid repeating any previous examples."
        ]
        variation_hint = random.choice(variation_hints)

        prompt = (
            "Please provide no more than two example sentences showing how the German word is used. "
            "Format each as: German sentence = English sentence, separated by a blank line."
            "DO NOT number the sentences."
            "Stick to the format. Always the equal sign should follow the German sentence and the English sentences follows the equal sign."
            f"{variation_hint}"
        )

        full_prompt = f"{prompt}\n\n{entry}"

        try:
            examples = self.ask_chatgpt(full_prompt, model_name="gpt-5.5")
            # Insert examples without a leading blank line
            self.example_sentences_textbox.insert(tk.END, examples)

        except Exception as e:
            self.root.after(0, messagebox.showerror, "Examples Error", f"An error occurred: {e}")
        return "break" if event else None

    def ai_translate_word(self):
        """
        Translate a single German or English word, applying specific formatting rules.
        """
        word = self.dictionary_entry.get().strip()
        if not word:
            return
        
        prompt = (
        "You will receive a word that is either in German or English.\n\n"
        "If the word is a **German noun**, respond in this format:\n"
        "Abfahrt, die, [Abfahrten, die] = departure, leaving, start\n\n"
        "If the word is an **English noun**, respond like this:\n"
        "fame = Berühmtheit, die; Ruhm, der\n\n"
        "If the word is a **German verb**, respond in this format:\n"
        "abfahren, [fuhr ab, abgefahren] = to depart, to leave, to set off\n\n"
        "If the word is an **English verb**, respond like this:\n"
        "depart = abfahren, [fuhr ab, abgefahren]\n\n"
        "If the word is an **English adjective**, give German equivalents separated by commas:\n"
        "happy = glücklich, froh, heiter\n\n"
        "Use 'to ' before each English verb meaning.\n"
        "Use semicolons between multiple German meanings when translating English nouns.\n"
        "If unsure of the language, assume it is German."
    )
        full_prompt = f"{prompt}\n\n{word}"


        try:
            translated_word = self.ask_chatgpt(full_prompt, model_name="gpt-5.5")
            if self.divert > 0:
                self.ai_responses_textbox.insert(tk.END, translated_word + "\n")
                self.divert = 0
            else:
                self.vocabulary_textbox.insert(tk.END, translated_word + "\n")
        except Exception as e:
            self.root.after(0, messagebox.showerror, "Translation Error", f"An error occurred: {e}")

    def search_own_vocab(self, event=None):
        """Search in own vocabulary"""
        # Get the word to search from the input field
        search_word = self.dictionary_entry.get().strip().lower()
        
        # Get the vocabulary content from the textbox
        vocab_content = self.vocabulary_textbox.get("1.0", tk.END)
        
        if not search_word or not vocab_content.strip():
            messagebox.showwarning("Warning", "Please enter a word to search and load vocabulary first")
            return
        
        # Initialize result
        result = ""
        
        # Search through each line of the vocabulary
        for line in vocab_content.split('\n'):
            if '=' in line:  # Only process lines with translations
                left_side = line.split('=')[0].strip()
                right_side = line.split('=')[1].strip()
                
                # Check if search word is German (left side)
                german_words = left_side.split(',')[0].strip().lower()
                if search_word == german_words.lower():
                    # Found German word, return English meanings
                    result = f"Found: {left_side}\nMeanings: {right_side}\n\n"
                    break
                    
                # Check if search word is English (right side)
                english_words = [w.strip().lower() for w in right_side.split(',')]
                if search_word in english_words:
                    # Found English word, return German equivalent
                    result = f"Found: {right_side}\nGerman: {left_side}\n\n"
                    break
        
        # Display results in AI responses textbox
        if result:
            self.ai_responses_textbox.insert(tk.END, result)
        else:
            self.divert += 1
            self.ai_translate_word()
            
        
        # Auto-scroll to the bottom
        self.ai_responses_textbox.see(tk.END)

    def search_filter(self, event=None):
        """Display all filter entries containing the searched word or phrase."""
        search_word = self.dictionary_entry.get().strip()
        if not search_word:
            messagebox.showwarning("Warning", "Please enter a word to search")
            return

        filter_file_path = r'C:\Users\George\Desktop\MeinDeutsch_Windows\Voc-Filter_VOC.txt'

        try:
            with open(filter_file_path, 'r', encoding='utf-8-sig') as file:
                filter_lines = file.readlines()
        except FileNotFoundError:
            messagebox.showerror("Error", f"Filter file not found: {filter_file_path}")
            return
        except Exception as e:
            messagebox.showerror("Error", f"Error reading filter file: {str(e)}")
            return

        search_term = re.sub(r"^to\s+", "", search_word, flags=re.IGNORECASE)
        if not search_term:
            search_term = search_word
        escaped_words = r"\s+".join(
            re.escape(part) for part in search_term.split()
        )
        search_pattern = re.compile(
            rf"(?<!\w){escaped_words}(?!\w)",
            flags=re.IGNORECASE,
        )

        matches = []
        for line in filter_lines:
            if "=" not in line:
                continue
            left_side, right_side = (part.strip() for part in line.split("=", 1))
            if not left_side or not right_side:
                continue

            if search_pattern.search(right_side):
                matches.append(f"[FILTER] Found: {right_side}\nGerman: {left_side}")
            elif search_pattern.search(left_side):
                matches.append(f"[FILTER] Found: {left_side}\nMeanings: {right_side}")

        if matches:
            self.ai_responses_textbox.insert(tk.END, "\n\n".join(matches) + "\n\n")
        else:
            self.ai_responses_textbox.insert(
                tk.END,
                f"[FILTER] Word not found: {search_word}\n\n",
            )

        self.ai_responses_textbox.see(tk.END)

    def show_vocabulary_search(self):
        """Simplified vocabulary search popup"""
        # Check if vocabulary textbox is empty
        vocab_content = self.vocabulary_textbox.get(1.0, tk.END).strip()
        if not vocab_content:
            messagebox.showwarning("Empty Vocabulary", "Please load a vocabulary file (_VOC.txt) first.")
            return
        
        # Only create the search window if vocabulary has content
        search_window = tk.Toplevel(self.root)
        search_window.title("Search Vocabulary")
        search_window.configure(bg="#222")
        search_window.geometry("450x200")  # Increased height to 200
        search_window.transient(self.root)
        
        # Center the window
        search_window.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (search_window.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (search_window.winfo_height() // 2)
        search_window.geometry(f"+{x+400}+{y-300}")
        
        # Variables for navigation
        self.current_match_index = 0
        self.search_matches = []
        self.current_search_term = ""
        
        # Simple layout without nested frames
        tk.Label(search_window, text="Search for word:", bg="#222", fg="white").pack(pady=(10, 5))
        
        search_var = tk.StringVar()
        search_entry = tk.Entry(search_window, textvariable=search_var, width=40, bg="#333", fg="white") # this is input field
        search_entry.pack(pady=5)
        search_entry.focus()
        
        # Navigation frame (initially hidden)
        nav_frame = tk.Frame(search_window, bg="#222")
        
        # Navigation label to show current position
        nav_label = tk.Label(nav_frame, text="", bg="#222", fg="yellow", font=("Arial", 9))
        nav_label.pack(pady=5)
        
        # Navigation buttons
        nav_btn_frame = tk.Frame(nav_frame, bg="#222")
        nav_btn_frame.pack(pady=5)
        
        # Simple button frame
        btn_frame = tk.Frame(search_window, bg="#222")
        btn_frame.pack(pady=10)
        
        def jump_to_match(match_info):
            """Jump to the specific match in the vocabulary textbox"""
            try:
                # match_info is a tuple: (line_number, line_text, language)
                line_number = match_info[0]  # This is the line index (0-based)
                match_text = match_info[1]   # This is the full line text
                
                # Convert 0-based line number to 1-based for tkinter
                start_index = f"{line_number + 1}.0"
                end_index = f"{line_number + 1}.{len(match_text)}"
                
                # Scroll to the match and set focus
                self.vocabulary_textbox.focus_set()
                self.vocabulary_textbox.tag_remove(tk.SEL, "1.0", tk.END)
                self.vocabulary_textbox.tag_add(tk.SEL, start_index, end_index)
                self.vocabulary_textbox.mark_set(tk.INSERT, start_index)
                self.vocabulary_textbox.see(start_index)
                
            except Exception as e:
                print(f"Error jumping to match: {e}")
                # Fallback: just show the beginning
                self.vocabulary_textbox.see("1.0")
        
        def navigate_match(direction):
            """Navigate to next or previous match"""
            if direction == "next":
                self.current_match_index = (self.current_match_index + 1) % len(self.search_matches)
            elif direction == "prev":
                self.current_match_index = (self.current_match_index - 1) % len(self.search_matches)
            
            # Update highlights and navigation label
            self.highlight_vocabulary_matches(self.search_matches, self.current_search_term, False)
            jump_to_match(self.search_matches[self.current_match_index])
            nav_label.config(text=f"Match {self.current_match_index + 1} of {len(self.search_matches)}")
        
        # Search function
        def perform_search():
            search_term = search_var.get().strip()
            if search_term:
                vocab_text = self.vocabulary_textbox.get(1.0, tk.END)
                matches = self.search_vocabulary(vocab_text, search_term, "both", False)
                
                if matches:
                    # Store matches and reset navigation
                    self.search_matches = matches
                    self.current_search_term = search_term
                    self.current_match_index = 0
                    
                    # Show navigation if multiple matches
                    if len(matches) > 1:
                        nav_frame.pack(pady=5)
                        nav_label.config(text=f"Match 1 of {len(matches)}")
                        # Jump to first match
                        jump_to_match(matches[0])
                    else:
                        nav_frame.pack_forget()  # Hide navigation for single match
                        jump_to_match(matches[0])
                    
                    self.highlight_vocabulary_matches(matches, search_term, False)
                    messagebox.showinfo("Search Results", f"Found {len(matches)} matches")
                else:
                    self.search_matches = []
                    nav_frame.pack_forget()  # Hide navigation
                    messagebox.showinfo("Search Results", "No matches found")

        def clear_highlights():
            """Clear the search highlights from vocabulary"""
            self.clear_vocabulary_highlights()
            self.search_matches = []
            nav_frame.pack_forget()  # Hide navigation
            # messagebox.showinfo("Cleared", "All highlights cleared")
        
        def new_entry():
            """Clear the input field to search for new word"""
            search_entry.delete(0, tk.END)

        
        # Navigation buttons
        ttk.Button(nav_btn_frame, text="◀ Previous", 
                command=lambda: navigate_match("prev")).pack(side=tk.LEFT, padx=5)
        ttk.Button(nav_btn_frame, text="Next ▶", 
                command=lambda: navigate_match("next")).pack(side=tk.LEFT, padx=5)
        
        # Main buttons
        ttk.Button(btn_frame, text="Search", command=perform_search).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Clear Word", command=new_entry).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Clear Highlights", command=clear_highlights).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Close", command=search_window.destroy).pack(side=tk.LEFT, padx=5)
        
        search_entry.bind('<Return>', lambda e: perform_search())

    # === FILE OPERATION PLACEHOLDERS ===

    def copy_study_text(self):
        """Show popup with copy options for Study Text Box."""
        content = self.study_textbox.get(1.0, tk.END).strip()
        
        if not content:
            messagebox.showwarning("No Text", "Study Text Box is empty.", parent=self.root)
            return
        
        # Create popup window
        popup = tk.Toplevel(self.root)
        popup.title("Copy Options")
        popup.configure(bg="#222")
        popup.geometry("350x140")
        
        # Center the window
        popup.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
        
        # Instructions label
        tk.Label(popup, text="Choose what to copy:", bg="#222", fg="white", font=("Arial", 11)).pack(pady=15)
        
        # Button frame
        button_frame = tk.Frame(popup, bg="#222")
        button_frame.pack(pady=10)
        
        def copy_entire():
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(content)
                messagebox.showinfo("Copied", "Entire text copied to clipboard!")
                popup.destroy()
            except Exception as e:
                messagebox.showerror("Copy Error", f"Failed to copy: {str(e)}")
        
        def copy_selected():
            try:
                selected_text = self.study_textbox.get(tk.SEL_FIRST, tk.SEL_LAST)
                if not selected_text:
                    messagebox.showwarning("No Selection", "Please select text first.")
                    return
                self.root.clipboard_clear()
                self.root.clipboard_append(selected_text)
                messagebox.showinfo("Copied", "Selected text copied to clipboard!")
                popup.destroy()
            except tk.TclError:
                messagebox.showwarning("No Selection", "Please select text first.")
        
        # Entire Text button
        btn_entire = tk.Button(
            button_frame,
            text="Entire Text",
            bg="#3498DB",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            command=copy_entire
        )
        btn_entire.pack(side=tk.LEFT, padx=5)
        
        # Selected Text button
        btn_selected = tk.Button(
            button_frame,
            text="Selected Text",
            bg="#2ECC71",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            command=copy_selected
        )
        btn_selected.pack(side=tk.LEFT, padx=5)
        
        # Cancel button
        btn_cancel = tk.Button(
            button_frame,
            text="Cancel",
            bg="#E74C3C",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            command=popup.destroy
        )
        btn_cancel.pack(side=tk.LEFT, padx=5)

    def scan_text(self):
        """Open the Scanmarker web app in Chrome for scanning German text."""
        try:
            # Show instruction dialog
            messagebox.showinfo(
                "Scanner Ready",
                "The Scanmarker scanning interface will open in a new Chrome window.\n\n"
                "Instructions:\n"
                "1. Press the scanner on the left margin of a sentence\n"
                "2. Trace the entire line quickly\n"
                "3. Release pressure at the end of the sentence\n"
                "4. The scanned text will be copied to clipboard\n"
                "5. Return to this window and click 'Insert Scanned Text' button",
                parent=self.root
            )
            
            scanner_url = "https://app.scanmarker.com/#/scanning?translate=false"
            
            # APPROACH 1: Try using subprocess to open URL directly in Chrome
            try:
                import subprocess
                import shlex
                
                # Find Chrome executable
                chrome_paths = [
                    os.path.expanduser("~\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe"),
                    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                    "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
                ]
                
                chrome_exe = None
                for path in chrome_paths:
                    if os.path.exists(path):
                        chrome_exe = path
                        break
                
                if chrome_exe:
                    # Open URL in Chrome directly using subprocess
                    subprocess.Popen([chrome_exe, scanner_url])
                    
                    messagebox.showinfo(
                        "Scanner Window Opened",
                        "The scanner interface is now open in Chrome. Perform your scan and the text will be copied to clipboard.\n\n"
                        "This window will remain open. When done scanning, click OK to return here and insert the text.",
                        parent=self.root
                    )
                    return
            except Exception as subprocess_error:
                print(f"Subprocess approach failed: {subprocess_error}")
                # Fall through to next approach
            
            # APPROACH 2: Try using Selenium with more robust error handling
            try:
                from selenium import webdriver
                from selenium.webdriver.chrome.options import Options
                
                chrome_options = Options()
                
                # Use the default Chrome profile to preserve authentication
                chrome_user_data = os.path.expanduser("~\\AppData\\Local\\Google\\Chrome\\User Data")
                if os.path.exists(chrome_user_data):
                    chrome_options.add_argument(f"user-data-dir={chrome_user_data}")
                
                chrome_options.add_argument("--disable-blink-features=AutomationControlled")
                
                try:
                    # Try with webdriver-manager
                    from selenium.webdriver.chrome.service import Service
                    from webdriver_manager.chrome import ChromeDriverManager
                    
                    service = Service(ChromeDriverManager().install())
                    driver = webdriver.Chrome(service=service, options=chrome_options)
                    driver.get(scanner_url)
                    
                    messagebox.showinfo(
                        "Scanner Window Opened",
                        "The scanner interface is now open. Perform your scan and the text will be copied to clipboard.\n\n"
                        "This window will remain open. When done scanning, click OK to return here and insert the text.",
                        parent=self.root
                    )
                    return
                except Exception as webdriver_mgr_error:
                    print(f"WebDriver Manager approach failed: {webdriver_mgr_error}")
                    
                    # Try without webdriver-manager (use system Chrome)
                    try:
                        driver = webdriver.Chrome(options=chrome_options)
                        driver.get(scanner_url)
                        
                        messagebox.showinfo(
                            "Scanner Window Opened",
                            "The scanner interface is now open. Perform your scan and the text will be copied to clipboard.\n\n"
                            "This window will remain open. When done scanning, click OK to return here and insert the text.",
                            parent=self.root
                        )
                        return
                    except Exception as selenium_error:
                        print(f"Selenium approach failed: {selenium_error}")
                        raise selenium_error
                        
            except Exception as selenium_error:
                print(f"All WebDriver approaches failed: {selenium_error}")
                # Fall through to manual approach
            
            # APPROACH 3: Fallback - Open in default browser and provide manual instructions
            import webbrowser
            webbrowser.open(scanner_url)
            
            messagebox.showinfo(
                "Scanner Opened",
                "The Scanmarker page has been opened in your default browser.\n\n"
                "If it didn't open, please manually navigate to:\n"
                f"{scanner_url}\n\n"
                "Log in to your Scanmarker account if needed, then perform your scan.\n"
                "When done, click 'Insert Scanned Text' to retrieve the text from clipboard.",
                parent=self.root
            )
            
        except Exception as e:
            messagebox.showerror(
                "Scanner Error",
                f"Failed to open scanner interface: {e}\n\n"
                f"Manual Workaround:\n"
                f"1. Open your Chrome browser\n"
                f"2. Go to: https://app.scanmarker.com/#/scanning?translate=false\n"
                f"3. Log in to your Scanmarker account\n"
                f"4. Perform your scan\n"
                f"5. Return to this window and click 'Insert Scanned Text'",
                parent=self.root
            )

    def insert_scanned_text(self):
        """Insert scanned text from clipboard into the Study Text Box."""
        try:
            # Try to get text from clipboard using pyperclip first
            scanned_text = pyperclip.paste()

            # If pyperclip returned empty, try tkinter clipboard as another fallback
            if not scanned_text or scanned_text.strip() == "":
                try:
                    scanned_text = self.root.clipboard_get()
                except Exception:
                    scanned_text = ""

            # If still empty, provide actionable instruction and do not change Study Text Box
            if not scanned_text or scanned_text.strip() == "":
                messagebox.showwarning(
                    "Empty Clipboard",
                    "Clipboard appears empty. Please follow these steps:\n\n"
                    "1. In the Scanmarker web app, ensure the scanned text is visible.\n"
                    "2. Select the entire scanned text (Ctrl+A) and copy it manually (Ctrl+C).\n"
                    "3. Return here and click 'Insert Scanned Text' again.\n\n"
                    "If Scanmarker auto-copies, make sure the app is allowed to access clipboard.",
                    parent=self.root
                )
                return

            # Normalize line endings optionally
            scanned_text = scanned_text.replace('\r\n', '\n')

            # Insert the scanned text at the end of Study Text Box
            current_content = self.study_textbox.get(1.0, tk.END)
            
            # Ask user if they want to append or replace
            if current_content.strip():
                result = messagebox.askyesnocancel(
                    "Study Text Box Not Empty",
                    "Study Text Box already contains text.\n\n"
                    "Click 'Yes' to APPEND the scanned text\n"
                    "Click 'No' to REPLACE the current text\n"
                    "Click 'Cancel' to do nothing",
                    parent=self.root
                )
                
                if result is None:  # Cancel
                    return
                elif result is False:  # No - Replace
                    self.study_textbox.delete(1.0, tk.END)
            
            # Insert the scanned text at the end
            self.study_textbox.insert(tk.END, scanned_text)
            
            messagebox.showinfo(
                "Text Inserted",
                f"Scanned text successfully inserted into Study Text Box.\n"
                f"Characters inserted: {len(scanned_text)}",
                parent=self.root
            )
            
        except Exception as e:
            messagebox.showerror(
                "Clipboard Error",
                f"Failed to retrieve text from clipboard: {e}\n\n"
                f"Please ensure:\n"
                f"1. Text was scanned using the 'SCAN Text' button\n"
                f"2. The scanned text is in the clipboard\n"
                f"3. Try copying manually to clipboard and try again",
                parent=self.root
            )

    def update_study_save_button_state(self):
        if hasattr(self, 'study_save_button'):
            self.study_save_button.config(text="SAVE/APP" if getattr(self, 'study_text_cleared', False) else "SAVE-TXT")

    def update_translation_save_button_state(self):
        if hasattr(self, 'translation_save_button'):
            self.translation_save_button.config(text="SAVE/APP" if getattr(self, 'translation_content_cleared', False) else "SAVE-TRA")

    def ensure_text_filename(self, filename, suffix):
        if not filename:
            return ""
        root, ext = os.path.splitext(filename)
        if not ext:
            filename = f"{filename}.txt"
            root, ext = os.path.splitext(filename)
        if ext.lower() != '.txt':
            filename = f"{root}.txt"
            root, _ = os.path.splitext(filename)
        if suffix not in os.path.basename(filename):
            filename = f"{root}{suffix}.txt"
        return filename

    def append_content_to_file(self, filename, content):
        if not filename:
            raise ValueError("No filename provided")

        payload = content
        if os.path.exists(filename) and os.path.getsize(filename) > 0:
            with open(filename, 'r', encoding='utf-8-sig') as file:
                existing_content = file.read()
            if existing_content and not existing_content.endswith("\n") and payload and not payload.startswith("\n"):
                payload = "\n" + payload

        with open(filename, 'a', encoding='utf-8-sig') as file:
            file.write(payload)

    def load_study_text(self):
        """Load study text file"""
        filename = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        if not filename:
            return

        if filename.endswith("_TXT.txt") or "_TXT.txt" in filename:
            self.current_study_file = filename
            self.study_text_cleared = False
            self.study_text_append_target = None
            self.serial_translation_sentences = []
            with open(filename, 'r', encoding='utf-8-sig') as file:
                content = file.read()

            # Extract title
            title = self.extract_title_from_text(content)
            self.update_study_text_label(title)

            # Remove title line and insert cleaned content
            cleaned_content = self.remove_title_line(content)
            self.study_textbox.delete(1.0, tk.END)
            self.study_textbox.insert(tk.END, cleaned_content)
            self.reset_box_dirty('Study Text Box')
            self.set_baseline('Study Text Box')
            self.update_study_save_button_state()
            return

        messagebox.showwarning(
            "Invalid File Type",
            "The selected file is not a study text file.\n\n"
            "Please select a file that contains '_TXT' in its name.\n\n"
        )

    def save_study_text(self):
        """Save study text to file, or append after the box has been cleared."""
        content = self.study_textbox.get(1.0, tk.END)

        if not content.strip():
            messagebox.showwarning("No Content", "Study text box is empty. Nothing to save.")
            return False

        if getattr(self, 'study_text_cleared', False):
            previous_file = getattr(self, 'study_text_append_target', None) or getattr(self, 'current_study_file', None)
            if previous_file:
                choice = messagebox.askyesnocancel(
                    "Save or Append",
                    f"Append to the previous file?\n{previous_file}\n\n"
                    "Yes = Append to previous file\n"
                    "No = Choose another file\n"
                    "Cancel = Abort"
                )
                if choice is None:
                    return False
                if choice:
                    filename = previous_file
                else:
                    filename = filedialog.asksaveasfilename(
                        defaultextension=".txt",
                        filetypes=[("Text files", "*.txt")],
                        initialfile=""
                    )
                    if not filename:
                        return False
            else:
                filename = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("Text files", "*.txt")],
                    initialfile=""
                )
                if not filename:
                    return False

            filename = self.ensure_text_filename(filename, '_TXT')
            try:
                self.append_content_to_file(filename, content)
                self.current_study_file = filename
                self.study_text_append_target = filename
                self.study_text_cleared = False
                self.set_baseline('Study Text Box')
                self.update_study_save_button_state()
                messagebox.showinfo("Success", f"Content appended to:\n{filename}")
                return True
            except Exception as e:
                messagebox.showerror("Error", f"Failed to append study text: {str(e)}")
                return False

        filename = self.current_study_file
        if not filename:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt")]
            )
            if not filename:
                return False
        else:
            choice = messagebox.askyesnocancel(
                "Save Options",
                f"Overwrite existing file?\n{filename}\n\n"
                "Yes = Overwrite\nNo = Save as new file\nCancel = Abort"
            )
            if choice is None:
                return False
            if not choice:
                filename = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("Text files", "*.txt")]
                )
                if not filename:
                    return False

        filename = self.ensure_text_filename(filename, '_TXT')
        with open(filename, 'w', encoding='utf-8-sig') as file:
            file.write(content)

        self.current_study_file = filename
        self.study_text_append_target = filename
        self.study_text_cleared = False
        self.set_baseline('Study Text Box')
        self.update_study_save_button_state()
        messagebox.showinfo("Success", f"File saved successfully at:\n{filename}")
        return True

    def clear_study_text(self):
        """Clear study text"""
        self.current_study_file = None
        self.study_textbox.delete(1.0, tk.END)
        self.current_study_file = None
        self.set_baseline('Study Text Box')

    def load_translation(self):
        """Load translation file"""
        filename = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        if not filename:
            return

        if filename.endswith("_TRA.txt") or "_TRA.txt" in filename:
            self.current_translation_file = filename  # Save the loaded filename
            self.translation_content_cleared = False  # Reset flag when file is loaded
            self.translation_append_target = None
            with open(filename, 'r', encoding='utf-8-sig') as file:
                content = file.read()
            self.translation_textbox.delete(1.0, tk.END)
            self.translation_textbox.insert(tk.END, content)
            self.set_baseline('Translation Box')
            self.update_translation_save_button_state()
            return

        messagebox.showwarning(
            "Invalid File Type",
            "The selected file is not a translation file.\n\n"
            "Please select a file that ends with '_TRA.txt'.\n\n"
        )

    def save_translation(self):
        """Save translation to file, or append after the box has been cleared."""
        content = self.translation_textbox.get(1.0, tk.END)

        if not content.strip():
            messagebox.showwarning("No Content", "Translation box is empty. Nothing to save.")
            return False

        if getattr(self, 'translation_content_cleared', False):
            previous_file = getattr(self, 'translation_append_target', None) or getattr(self, 'current_translation_file', None)
            if previous_file:
                choice = messagebox.askyesnocancel(
                    "Save or Append",
                    f"Append to the previous file?\n{previous_file}\n\n"
                    "Yes = Append to previous file\n"
                    "No = Choose another file\n"
                    "Cancel = Abort"
                )
                if choice is None:
                    return False
                if choice:
                    filename = previous_file
                else:
                    filename = filedialog.asksaveasfilename(
                        defaultextension=".txt",
                        filetypes=[("Text files", "*.txt")],
                        initialfile=""
                    )
                    if not filename:
                        return False
            else:
                filename = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("Text files", "*.txt")],
                    initialfile=""
                )
                if not filename:
                    return False

            filename = self.ensure_text_filename(filename, '_TRA')
            try:
                self.append_content_to_file(filename, content)
                self.current_translation_file = filename
                self.translation_append_target = filename
                self.translation_content_cleared = False
                self.set_baseline('Translation Box')
                self.update_translation_save_button_state()
                messagebox.showinfo("Success", f"Content appended to:\n{filename}")
                return True
            except Exception as e:
                messagebox.showerror("Error", f"Failed to append translation: {str(e)}")
                return False

        filename = self.current_translation_file
        if not filename:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt")],
                initialfile=""
            )
            if not filename:
                return False
        else:
            choice = messagebox.askyesnocancel(
                "Save Options",
                f"Overwrite existing file?\n{filename}\n\n"
                "Yes = Overwrite\nNo = Save as new file\nCancel = Abort"
            )
            if choice is None:
                return False
            if not choice:
                filename = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("Text files", "*.txt")],
                    initialfile=""
                )
                if not filename:
                    return False

        filename = self.ensure_text_filename(filename, '_TRA')
        try:
            with open(filename, 'w', encoding='utf-8-sig') as file:
                file.write(content)
            self.current_translation_file = filename
            self.translation_append_target = filename
            self.translation_content_cleared = False
            self.set_baseline('Translation Box')
            self.update_translation_save_button_state()
            messagebox.showinfo("Success", f"Translation saved to:\n{filename}")
            return True
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save translation: {str(e)}")
            return False

    def initialize_change_tracking(self):
        """Initialize dirty tracking for the top-left text boxes."""
        self.boxes = {
            'Vocabulary (Current)': self.vocabulary_textbox,
            'Study Text Box': self.study_textbox,
            'Translation Box': self.translation_textbox,
        }
        self.dirty_boxes = {name: False for name in self.boxes}
        self.baseline_contents = {name: box.get(1.0, tk.END) for name, box in self.boxes.items()}
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        for name, textbox in self.boxes.items():
            self.add_dirty_tracking(textbox, name)

    def add_dirty_tracking(self, textbox, box_name):
        textbox.bind('<<Modified>>', lambda event, name=box_name: self.on_text_modified(event, name))
        textbox.edit_modified(False)

    def on_text_modified(self, event, box_name):
        textbox = event.widget
        if textbox.edit_modified():
            content = textbox.get(1.0, tk.END)
            if box_name == 'Study Text Box':
                if not content.strip():
                    self.study_text_cleared = True
                    if not self.study_text_append_target:
                        self.study_text_append_target = self.current_study_file
                    self.update_study_save_button_state()
            elif box_name == 'Translation Box':
                if not content.strip():
                    self.translation_content_cleared = True
                    if not self.translation_append_target:
                        self.translation_append_target = self.current_translation_file
                    self.update_translation_save_button_state()
            self.dirty_boxes[box_name] = True
            textbox.edit_modified(False)

    def reset_box_dirty(self, box_name):
        if box_name in self.dirty_boxes:
            self.dirty_boxes[box_name] = False
            self.boxes[box_name].edit_modified(False)

    def set_baseline(self, box_name):
        if box_name in self.boxes:
            self.baseline_contents[box_name] = self.boxes[box_name].get(1.0, tk.END)
            self.reset_box_dirty(box_name)

    def get_modified_top_boxes(self):
        return [
            name for name, box in self.boxes.items()
            if self.dirty_boxes.get(name, False) or box.get(1.0, tk.END) != self.baseline_contents.get(name, '')
        ]

    def ask_save_disregard(self, box_name):
        """Ask the user whether to Save, Save As, or Disregard changes for a box."""
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Unsaved changes in {box_name}")
        dialog.configure(bg="#222")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        tk.Label(dialog, text=f"{box_name} has unsaved changes.", bg="#222", fg="white", font=("Segoe UI", 11)).pack(padx=20, pady=(20, 10))
        tk.Label(dialog, text="Do you want to save, save as a new file, or disregard changes?", bg="#222", fg="white", font=("Segoe UI", 10)).pack(padx=20, pady=(0, 15))

        result = {'choice': None}

        def choose(action):
            result['choice'] = action
            dialog.destroy()

        button_frame = tk.Frame(dialog, bg="#222")
        button_frame.pack(pady=(0, 20))

        tk.Button(button_frame, text="Save", bg="#4CAF50", fg="black", width=10,
                  command=lambda: choose('save')).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Save As", bg="#2196F3", fg="black", width=10,
                  command=lambda: choose('save_as')).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Disregard", bg="#F44336", fg="black", width=10,
                  command=lambda: choose('disregard')).pack(side=tk.LEFT, padx=5)

        dialog.protocol("WM_DELETE_WINDOW", lambda: choose(None))
        self.root.wait_window(dialog)
        return result['choice']

    def save_modified_box(self, box_name, save_as=False):
        if box_name == 'Vocabulary (Current)':
            return self.save_vocabulary_as() if save_as else self.save_vocabulary()
        if box_name == 'Study Text Box':
            return self.save_study_text_as() if save_as else self.save_study_text()
        if box_name == 'Translation Box':
            return self.save_translation_as() if save_as else self.save_translation()
        return False

    def save_vocabulary_as(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )
        if not filename:
            return False

        nwext = os.path.splitext(filename)[0]
        if '_VOC' not in filename:
            filename = nwext + '_VOC.txt'
        self.current_voc_file = filename
        with open(filename, 'w', encoding='utf-8-sig') as file:
            file.write(self.vocabulary_textbox.get(1.0, tk.END))
        self.update_vocabulary_label_path()
        self.set_baseline('Vocabulary (Current)')
        return True

    def save_study_text_as(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )
        if not filename:
            return False

        filename = self.ensure_text_filename(filename, '_TXT')
        self.current_study_file = filename
        self.study_text_append_target = filename
        self.study_text_cleared = False
        with open(filename, 'w', encoding='utf-8-sig') as file:
            file.write(self.study_textbox.get(1.0, tk.END))
        self.update_study_save_button_state()
        messagebox.showinfo("Success", f"File saved successfully at:\n{filename}")
        self.set_baseline('Study Text Box')
        return True

    def save_translation_as(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )
        if not filename:
            return False

        filename = self.ensure_text_filename(filename, '_TRA')
        self.current_translation_file = filename
        self.translation_append_target = filename
        self.translation_content_cleared = False
        with open(filename, 'w', encoding='utf-8-sig') as file:
            file.write(self.translation_textbox.get(1.0, tk.END))
        self.update_translation_save_button_state()
        messagebox.showinfo("Success", f"Translation saved to:\n{filename}")
        self.set_baseline('Translation Box')
        return True

    def process_unsaved_changes(self):
        modified_boxes = self.get_modified_top_boxes()
        if not modified_boxes:
            return True

        for box_name in modified_boxes:
            choice = self.ask_save_disregard(box_name)
            if choice is None:
                return False
            if choice == 'save':
                if not self.save_modified_box(box_name, save_as=False):
                    return False
            elif choice == 'save_as':
                if not self.save_modified_box(box_name, save_as=True):
                    return False
            elif choice == 'disregard':
                continue

        return True

    def confirm_reset_session(self):
        if self.process_unsaved_changes():
            self.reset_session()

    def reset_session(self):
        """Reset session: clear the main text boxes and reset file paths."""
        self.cancel_listening_comprehension()
        try:
            self.clear_vocabulary()
        except Exception:
            pass
        try:
            self.clear_study_text()
        except Exception:
            pass
        try:
            self.clear_translation()
        except Exception:
            pass

    def on_close(self):
        if self.process_unsaved_changes():
            self.root.destroy()

    def beautify_vocabulary(self):
        """Beautify only the vocabulary currently displayed in its textbox."""
        self.beautify_current_vocabulary()

    @staticmethod
    def _beautify_vocabulary_content(content, normalize_current_entries=False):
        """Clean vocabulary entries, preserving order and optional current-text formatting."""
        seen = set()
        unique_lines = []
        non_empty_line_count = 0

        for line in content.splitlines():
            stripped_line = line.strip()
            if not stripped_line:
                continue

            if normalize_current_entries:
                stripped_line = re.sub(
                    r'^(?:(?:\d+\s*[.):]\s*|\(\s*\d+\s*\)\s*|'
                    r'[A-Za-z]\s*[.)]\s*|\d+\s*[:]\s*|\d+\s*-\s+|'
                    r'[-*+•▪◦‣]\s*|>+\s*))+',
                    '',
                    stripped_line,
                )
                stripped_line = ' '.join(stripped_line.split())
                if not stripped_line:
                    continue
            else:
                stripped_line = re.sub(r'^\d+\.\s*', '', stripped_line)

            non_empty_line_count += 1

            if stripped_line not in seen:
                seen.add(stripped_line)
                unique_lines.append(stripped_line)

        return '\n'.join(unique_lines) + '\n', non_empty_line_count - len(unique_lines)

    def beautify_current_vocabulary(self):
        """Beautify the vocabulary currently displayed in its textbox."""
        content = self.vocabulary_textbox.get(1.0, tk.END)
        beautified_content, duplicate_count = self._beautify_vocabulary_content(
            content,
            normalize_current_entries=True,
        )
        self.vocabulary_textbox.delete(1.0, tk.END)
        self.vocabulary_textbox.insert(tk.END, beautified_content)

        if duplicate_count > 0:
            messagebox.showinfo(
                "Beautify Complete",
                f"Removed {duplicate_count} duplicate entries\n"
                "Removed blank lines and leading list prefixes; normalized spacing",
                parent=self.root,
            )
        else:
            messagebox.showinfo(
                "Beautify Complete",
                "Removed blank lines and leading list prefixes; normalized spacing",
                parent=self.root,
            )

    def beautify_vocabulary_file(self, filename):
        """Beautify and overwrite a selected vocabulary file."""
        try:
            with open(filename, "r", encoding="utf-8-sig") as file:
                content = file.read()
        except Exception as e:
            messagebox.showerror(
                "Beautify Error",
                f"Could not read the selected vocabulary file:\n{e}",
                parent=self.root,
            )
            return

        beautified_content, duplicate_count = self._beautify_vocabulary_content(content)
        try:
            with open(filename, "w", encoding="utf-8-sig") as file:
                file.write(beautified_content)
        except Exception as e:
            messagebox.showerror(
                "Beautify Error",
                f"Could not update the selected vocabulary file:\n{e}",
                parent=self.root,
            )
            return

        message = f"Beautified vocabulary file:\n{filename}"
        if duplicate_count > 0:
            message += f"\n\nRemoved {duplicate_count} duplicate entries."
        message += "\nRemoved preceding numbers from entries."
        messagebox.showinfo("Beautify Complete", message, parent=self.root)

    def fix_verbs(self):
        """Use the AI to find German verbs in the current Vocabulary textbox,
        convert them to the exact format required and replace the textbox contents
        with the AI-corrected content.
        """
        content = self.vocabulary_textbox.get(1.0, tk.END).strip()
        if not content:
            messagebox.showwarning("No Vocabulary", "The vocabulary box is empty.")
            return

        # Strategy:
        # 1) Ask the AI which numbered lines are verbs.
        # 2) Send only those verb lines to the AI to be fixed according to the CRITICAL VERB RULES.
        # 3) Append the corrected verb lines to the non-verb lines (preserving original order of non-verbs).
        try:
            lines = content.splitlines()

            rules = (
                "CRITICAL VERB RULES (MUST FOLLOW):\n\n"
                "- The part inside the square brackets MUST contain exactly TWO German forms:\n"
                "  1. First: Präteritum (1st/3rd person singular),\n"
                "  2. Second: Partizip II (past participle only, WITHOUT \"hat\"/\"ist\").\n"
                "- Do NOT include any auxiliary verbs in the brackets.\n"
                "- Always start each English translation with \"to\". Maximum three translations.\n"
                "- If uncertain, still give your best guess for [Präteritum, Partizip II] but ALWAYS keep the same format.\n"
                "- Examples and required output format: Infinitive, [Präteritum, Partizip II] = to ..., to ...\n"
            )

            # Step 1: Ask which lines are verbs
            numbered = "\n".join(f"{i+1}: {ln}" for i, ln in enumerate(lines))
            detect_prompt = (
                "Identify which lines in the numbered vocabulary are German verbs (including separable/prefixed/modal verbs).\n"
                + "Return ONLY the line numbers, one per line, in ascending order, no extra text.\n\n"
                + "Numbered Vocabulary:\n"
                + numbered
            )

            detect_resp = self.ask_chatgpt(detect_prompt, model_name="gpt-5.5")

            import re
            verb_indices = []
            for l in detect_resp.splitlines():
                l = l.strip()
                if not l:
                    continue
                m = re.match(r"^(\d+)$", l)
                if m:
                    idx = int(m.group(1)) - 1
                    if 0 <= idx < len(lines):
                        verb_indices.append(idx)

            if not verb_indices:
                messagebox.showinfo("Fix Verbs", "No verbs detected. No changes made.")
                return

            # Step 2: Collect verb lines and ask AI to correct them per rules
            verb_lines = [lines[i] for i in verb_indices]
            verbs_input = "\n".join(verb_lines)

            correction_prompt = (
                rules
                + "You will be given only verb lines (one per line). For each input line produce a single corrected output line in the exact format:\n"
                + "Infinitive, [Präteritum, Partizip II] = to ..., to ...\n"
                + "Return exactly the same number of non-empty lines as inputs, in the same order, and NO other text.\n\n"
                + "Verb lines:\n"
                + verbs_input
            )

            correction_resp = self.ask_chatgpt(correction_prompt, model_name="gpt-5.5")
            corrected_verbs = [ln.strip() for ln in correction_resp.splitlines() if ln.strip()]

            # Ensure we have at least as many corrected lines as inputs; otherwise try to salvage by taking first N non-empty
            if len(corrected_verbs) < len(verb_lines):
                # fallback: take first len(verb_lines) non-empty lines
                corrected_verbs = corrected_verbs[:len(verb_lines)]

            # Step 3: Build merged output: non-verb lines (in original order) followed by corrected verbs
            non_verb_lines = [lines[i] for i in range(len(lines)) if i not in verb_indices]
            final_lines = non_verb_lines + corrected_verbs

            merged = "\n".join(final_lines) + ("\n" if final_lines and not final_lines[-1].endswith("\n") else "")
            self.vocabulary_textbox.delete(1.0, tk.END)
            self.vocabulary_textbox.insert(tk.END, merged)
            messagebox.showinfo("Fix Verbs", "Verbs processed and appended to the vocabulary.")

        except Exception as e:
            messagebox.showerror("Fix Verbs Error", f"An error occurred while fixing verbs: {e}")

    def clear_vocabulary(self):
        """Clear vocabulary"""
        self.current_voc_file = None
        self.vocabulary_textbox.delete(1.0, tk.END)
        # Update the vocabulary label to remove the path
        try:
            self.update_vocabulary_label_path()
        except Exception:
            pass
        self.current_voc_file = None
        self.set_baseline('Vocabulary (Current)')

    def confirm_clear_vocabulary(self):
        if not self.vocabulary_textbox.get(1.0, tk.END).strip():
            self.clear_vocabulary()
            return

        if self.vocabulary_textbox.get(1.0, tk.END) == self.baseline_contents.get('Vocabulary (Current)', ''):
            self.clear_vocabulary()
            return

        choice = self.ask_save_disregard('Vocabulary (Current)')
        if choice is None:
            return
        if choice == 'save':
            if not self.save_modified_box('Vocabulary (Current)', save_as=False):
                return
        elif choice == 'save_as':
            if not self.save_modified_box('Vocabulary (Current)', save_as=True):
                return
        self.clear_vocabulary()

    def clear_study_text(self):
        """Clear study text"""
        self.study_text_append_target = self.current_study_file
        self.study_text_cleared = True
        self.serial_translation_sentences = []
        self.current_study_file = None
        self.study_textbox.delete(1.0, tk.END)
        self.set_baseline('Study Text Box')
        self.update_study_save_button_state()

    def confirm_clear_study_text(self):
        if not self.study_textbox.get(1.0, tk.END).strip():
            self.clear_study_text()
            return

        if self.study_textbox.get(1.0, tk.END) == self.baseline_contents.get('Study Text Box', ''):
            self.clear_study_text()
            return

        choice = self.ask_save_disregard('Study Text Box')
        if choice is None:
            return
        if choice == 'save':
            if not self.save_modified_box('Study Text Box', save_as=False):
                return
        elif choice == 'save_as':
            if not self.save_modified_box('Study Text Box', save_as=True):
                return
        self.clear_study_text()

    def clear_translation(self):
        """Clear translation"""
        self.translation_append_target = self.current_translation_file
        self.translation_content_cleared = True  # Set flag to indicate content was cleared
        self.serial_translation_sentences = []
        self.translation_textbox.delete(1.0, tk.END)
        self.current_translation_file = None
        self.set_baseline('Translation Box')
        self.update_translation_save_button_state()

    def confirm_clear_translation(self):
        if not self.translation_textbox.get(1.0, tk.END).strip():
            self.clear_translation()
            return

        if self.translation_textbox.get(1.0, tk.END) == self.baseline_contents.get('Translation Box', ''):
            self.clear_translation()
            return

        choice = self.ask_save_disregard('Translation Box')
        if choice is None:
            return
        if choice == 'save':
            if not self.save_modified_box('Translation Box', save_as=False):
                return
        elif choice == 'save_as':
            if not self.save_modified_box('Translation Box', save_as=True):
                return
        self.clear_translation()

    def capture_text(self):
        """Translate text using AI"""
        original_text = self.study_textbox.get("1.0", tk.END).strip()
        if not original_text:
            messagebox.showwarning("Input Empty", "Please enter text in the 'Study Text' box.")
            return

        self._translate_text(original_text)

    def translate_clipboard(self):
        """Translate the current clipboard text using AI."""
        try:
            original_text = self.root.clipboard_get().strip()
        except tk.TclError as e:
            messagebox.showerror(
                "Clipboard Error",
                f"Could not read text from the clipboard: {e}",
                parent=self.root
            )
            return

        if not original_text:
            messagebox.showwarning(
                "Clipboard Empty",
                "Please copy text to the clipboard before translating.",
                parent=self.root
            )
            return

        self._translate_text(original_text)

    def _translate_text(self, original_text):
        """Translate text and append the result to the Translation Text Box."""
        try:
            prompt = (
                """You are an expert translator, fluent in English and German. If the given text is in German, translate it into English.
                If the given text is in English then translate it into German. Just give me the most common expression for everyday speech \
                    unless the English is more formal or uses scientific jargon:\n\n"""
                f"English: \"{original_text}\"\n\nGerman:"
            )
            translated = self.ask_chatgpt(prompt, model_name="gpt-5.5")

            self.translation_textbox.insert(tk.END, translated)
        except Exception as e:
            self.root.after(0, messagebox.showerror, "Translation Error", f"An error occurred: {e}")

    def translate_last_english_sentence(self):
        """Translate the next newly added English sentence into German."""
        study_text = self.study_textbox.get("1.0", tk.END).strip()
        if not study_text:
            self.serial_translation_sentences = []
            messagebox.showwarning("Input Empty", "Please enter an English sentence in the Study Text Box.")
            return

        sentences = [
            sentence.strip()
            for sentence in re.split(r"(?<=[.!?])\s+|\n+", study_text)
            if sentence.strip()
        ]
        translated_prefix = self.serial_translation_sentences
        if sentences[:len(translated_prefix)] != translated_prefix:
            translated_prefix = []

        if len(translated_prefix) >= len(sentences):
            messagebox.showinfo("Already Translated", "There is no new sentence to translate.")
            return

        sentence = sentences[len(translated_prefix)]
        prompt = (
            "Translate the following English sentence into natural, everyday German. "
            "Return only the German translation, without explanations or quotation marks:\n\n"
            f"{sentence}"
        )

        try:
            translated = self.ask_chatgpt(prompt, model_name="gpt-5.5").strip()
            if not translated:
                messagebox.showwarning("No Translation", "The translation service returned no text.")
                return

            existing_translation = self.translation_textbox.get("1.0", tk.END)
            if existing_translation.strip() and not existing_translation.endswith("\n"):
                self.translation_textbox.insert(tk.END, "\n")
            self.translation_textbox.insert(tk.END, translated + "\n")
            self.serial_translation_sentences = sentences[:len(translated_prefix) + 1]
        except Exception as e:
            messagebox.showerror("Translation Error", f"Could not translate the sentence: {e}")

    def copy_translation_text(self):
        """Show popup with copy options for Translation Box."""
        content = self.translation_textbox.get(1.0, tk.END).strip()
        
        if not content:
            messagebox.showwarning("No Text", "Translation Box is empty.", parent=self.root)
            return
        
        # Create popup window
        popup = tk.Toplevel(self.root)
        popup.title("Copy Options")
        popup.configure(bg="#222")
        popup.geometry("350x140")
        
        # Center the window
        popup.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (self.root.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")
        
        # Instructions label
        tk.Label(popup, text="Choose what to copy:", bg="#222", fg="white", font=("Arial", 11)).pack(pady=15)
        
        # Button frame
        button_frame = tk.Frame(popup, bg="#222")
        button_frame.pack(pady=10)
        
        def copy_entire():
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(content)
                messagebox.showinfo("Copied", "Entire text copied to clipboard!")
                popup.destroy()
            except Exception as e:
                messagebox.showerror("Copy Error", f"Failed to copy: {str(e)}")
        
        def copy_selected():
            try:
                selected_text = self.translation_textbox.get(tk.SEL_FIRST, tk.SEL_LAST)
                if not selected_text:
                    messagebox.showwarning("No Selection", "Please select text first.")
                    return
                self.root.clipboard_clear()
                self.root.clipboard_append(selected_text)
                messagebox.showinfo("Copied", "Selected text copied to clipboard!")
                popup.destroy()
            except tk.TclError:
                messagebox.showwarning("No Selection", "Please select text first.")
        
        # Entire Text button
        btn_entire = tk.Button(
            button_frame,
            text="Entire Text",
            bg="#9B59B6",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            command=copy_entire
        )
        btn_entire.pack(side=tk.LEFT, padx=5)
        
        # Selected Text button
        btn_selected = tk.Button(
            button_frame,
            text="Selected Text",
            bg="#F39C12",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            command=copy_selected
        )
        btn_selected.pack(side=tk.LEFT, padx=5)
        
        # Cancel button
        btn_cancel = tk.Button(
            button_frame,
            text="Cancel",
            bg="#E74C3C",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            command=popup.destroy
        )
        btn_cancel.pack(side=tk.LEFT, padx=5)

    def add_notes(self):
        """Open notes editor"""
        NotesEditor(self.root)

    def end_test(self):
        """End the current vocabulary test and optionally save its score."""
        if self.test_ended:
            return

        self.test_ended = True
        score = self.score if self.total_questions else 0
        self.answer_entry.delete(0, tk.END)

        popup = tk.Toplevel(self.root)
        popup.title("Test Complete")
        popup.configure(bg="#222")
        popup.transient(self.root)
        popup.grab_set()
        popup.resizable(False, False)

        tk.Label(
            popup,
            text=f"Your score: {score}% ({self.correct_answers}/{self.total_questions})",
            bg="#222",
            fg="white",
            font=("Arial", 11, "bold")
        ).pack(padx=24, pady=(18, 8))
        tk.Label(popup, text="Save Score?", bg="#222", fg="white").pack(pady=(0, 12))

        button_frame = tk.Frame(popup, bg="#222")
        button_frame.pack(pady=(0, 18), padx=18, fill=tk.X)

        def close_popup():
            popup.grab_release()
            popup.destroy()

        ttk.Button(
            button_frame,
            text="Yes",
            style='SmallGreen.TButton',
            command=lambda: [close_popup(), self.save_score()]
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=3)
        ttk.Button(
            button_frame,
            text="No / Exit",
            style='SmallRed.TButton',
            command=close_popup
        ).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=3)

        popup.protocol("WM_DELETE_WINDOW", close_popup)

    def get_score_file_path(self):
        """Choose the score folder and derive its filename from the vocabulary name."""
        vocabulary_name = os.path.basename(self.current_voc_file or "")
        if not vocabulary_name:
            label_text = self.test_filename_label.cget("text").replace("File is: ", "").strip()
            vocabulary_name = os.path.basename(label_text)

        if not vocabulary_name:
            vocabulary_text = self.vocabulary_textbox.get("1.0", tk.END).strip()
            if vocabulary_text.lower().endswith((".json", ".txt")) and "\n" not in vocabulary_text:
                vocabulary_name = os.path.basename(vocabulary_text)

        vocabulary_stem = os.path.splitext(vocabulary_name)[0] or "vocabulary"
        folder = filedialog.askdirectory(title="Choose folder for test scores")
        if not folder:
            return None
        return os.path.join(folder, f"{vocabulary_stem}_scores.json")

    def save_score(self):
        """Append the completed test score to a vocabulary-specific JSON array."""
        filename = self.get_score_file_path()
        if not filename:
            return

        history = []
        if os.path.exists(filename):
            try:
                with open(filename, 'r', encoding='utf-8') as file:
                    saved_data = json.load(file)
                history = saved_data if isinstance(saved_data, list) else []
                if not isinstance(history, list):
                    history = []
            except (OSError, json.JSONDecodeError):
                history = []

        history.append({
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "score": self.correct_answers,
            "total": self.total_questions,
            "language_pair": "EN -> DE" if self.flip_mode else "DE -> EN"
        })

        try:
            with open(filename, 'w', encoding='utf-8') as file:
                json.dump(history, file, indent=2)
            messagebox.showinfo("Score Saved", f"Score saved to:\n{filename}", parent=self.root)
        except OSError as error:
            messagebox.showerror("Save Error", f"Could not save the score:\n{error}", parent=self.root)

    def load_score_file(self):
        """Load a JSON score history and display it as a bar graph."""
        filename = filedialog.askopenfilename(
            title="Load Test Scores",
            filetypes=[("Score files", "*.json"), ("All files", "*.*")]
        )
        if not filename:
            return

        try:
            with open(filename, 'r', encoding='utf-8') as file:
                scores = json.load(file)
            scores = [
                item for item in scores
                if isinstance(item, dict)
                and isinstance(item.get("score"), (int, float))
                and isinstance(item.get("total"), (int, float))
            ] if isinstance(scores, list) else []
            if not scores:
                raise ValueError("The selected file contains no scores.")
            self.show_score_chart(scores, os.path.basename(filename))
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror("Load Error", f"Could not load score history:\n{error}", parent=self.root)

    def show_score_chart(self, scores, chart_title):
        """Display score history as a Matplotlib progress chart."""
        timestamps = [datetime.fromisoformat(item["timestamp"]) for item in scores]
        session_numbers = list(range(1, len(scores) + 1))
        date_labels = [timestamp.strftime("%d%m%y") for timestamp in timestamps]
        percentages = [
            (item["score"] / item["total"] * 100) if item["total"] else 0
            for item in scores
        ]
        language_pairs = [item.get("language_pair", "DE -> EN") for item in scores]
        bar_colors = ["#8b5a2b" if pair == "EN -> DE" else "#4caf50" for pair in language_pairs]

        figure, axis = plt.subplots(figsize=(9, 5))
        bars = axis.bar(session_numbers, percentages, width=0.72, color=bar_colors)
        axis.set_title(f"Vocabulary Test Progress - {chart_title}")
        axis.set_xlabel("Test date (ddmmyy)")
        axis.set_ylabel("Score (%)")
        axis.set_ylim(0, 100)
        axis.set_xticks(session_numbers, date_labels)
        axis.grid(axis="y", alpha=0.3)
        axis.set_axisbelow(True)
        axis.legend(handles=[
            Patch(facecolor="#4caf50", label="DE -> EN"),
            Patch(facecolor="#8b5a2b", label="EN -> DE")
        ])

        for bar, item, percentage in zip(bars, scores, percentages):
            axis.text(
                bar.get_x() + bar.get_width() / 2,
                percentage + 2,
                f"{item['score']}/{item['total']} ({percentage:.0f}%)",
                ha="center",
                va="bottom",
                fontsize=9
            )

        figure.tight_layout()
        plt.show(block=False)

    def clear_test(self):
        """Clear test section"""
        self.vocabulary = []
        self.current_word = None
        self.flip_mode = False
        self.test_ended = False
        self.count_test_num = 0
        self.score_label.config(text="0%")
        self.score = 0
        self.total_questions = 0  # Total number of questions asked
        self.correct_answers = 0  # Number of correct answers
        self.test_filename_label.config(text="File is: ")
        self.test_textbox.delete(1.0, tk.END)

    def clear_entry(self):
        """Clear dictionary entry"""
        self.dictionary_entry.delete(0, tk.END)

    def load_examples(self):
        """Load example sentences"""
        filename = r"C:\Users\George\Desktop\German_Study_Files\example-sentences_VOC.txt"
        # filename = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        if filename:
            self.current_example_sentences_file = filename  # Save the loaded filename
            with open(filename, 'r', encoding='utf-8-sig') as file:
                content = file.read()
                self.example_sentences_textbox.delete(1.0, tk.END)  # Clear before inserting
                self.example_sentences_textbox.insert(tk.END, content)
                #self.vocabulary = [line.strip() for line in content.splitlines() if line.strip()]

    def save_examples(self):
        """Save example sentences"""
        filename = r"C:\Users\George\Desktop\German_Study_Files\example-sentences_VOC.txt"
        try:
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            with open(filename, 'a+', encoding='utf-8-sig') as file:
                content = self.example_sentences_textbox.get(1.0, tk.END)
                file.write("\n\n")  # Add separation from previous content
                file.write(content)
            messagebox.showinfo("Append Complete", f"Sentences appended to:\n{filename}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to append to file:\n{str(e)}")

    def clear_example_sentences(self):
        """Clear example sentences"""
        self.current_example_sentences_file = None
        self.example_sentences_textbox.delete(1.0, tk.END)

    def clear_examples_input(self):
        """Clear examples input"""
        self.example_word_entry.delete(0, tk.END)

    def save_ai_responses(self):
        if not self.current_ai_responses_file:
            # First save - ask for filename
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt")])
            if not filename:  # User cancelled
                return

            self.current_ai_responses_file = filename
            with open(filename, 'w', encoding='utf-8-sig') as file:
                content = self.ai_responses_textbox.get(1.0, tk.END)
                file.write(content)
            messagebox.showinfo("Success", f"New file created at:\n{filename}")
        else:
            # Subsequent saves - ask whether to overwrite or create new
            choice = messagebox.askyesnocancel(
                "Save Options",
                f"Overwrite existing file?\n{self.current_ai_responses_file}\n\n"
                "Yes = Overwrite\nNo = Save as new file\nCancel = Abort")

            if choice is None:  # User cancelled
                return
            elif choice:  # Overwrite
                with open(self.current_ai_responses_file, 'w', encoding='utf-8-sig') as file:
                    content = self.ai_responses_textbox.get(1.0, tk.END)
                    file.write(content)
                messagebox.showinfo("Success", f"File overwritten at:\n{self.current_ai_responses_file}")
            else:  # Save as new file
                filename = filedialog.asksaveasfilename(
                    defaultextension=".txt",
                    filetypes=[("Text files", "*.txt")])
                if filename:
                    self.current_ai_responses_file = filename
                    with open(filename, 'w', encoding='utf-8-sig') as file:
                        content = self.ai_responses_textbox.get(1.0, tk.END)
                        file.write(content)
                        messagebox.showinfo("Success", f"New file created at:\n{filename}")

    def append_ai_responses_to_file(self):
        # Ask user to select file (can navigate directories and create new folders)
        filename = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt")],
            title="Select file to append to"
        )

        if filename:
            try:
                with open(filename, 'a+', encoding='utf-8-sig') as file:
                    content = self.ai_responses_textbox.get(1.0, tk.END)
                    file.write("\n\n")  # Add separation from previous content
                    file.write(content)
                messagebox.showinfo("Success", f"Content appended to:\n{filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to append to file:\n{str(e)}")

    def copy_ai_responses(self):
        """Copy AI responses to clipboard"""
        try:
            # Get the text from the textbox
            content = self.ai_responses_textbox.get(1.0, tk.END).strip()

            # Clear the clipboard and append the content
            self.root.clipboard_clear()
            self.root.clipboard_append(content)

            # Optional: Show a brief success message
            messagebox.showinfo("Copied", "AI responses copied to clipboard!", parent=self.root)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy text: {str(e)}", parent=self.root)

    def clear_ai_responses_textbox(self):
        """Clear AI responses textbox"""
        self.ai_responses_textbox.delete(1.0, tk.END)


class NotesEditor:
    def __init__(self, parent):
        self.parent = parent
        self.window = tk.Toplevel(parent)
        self.window.title("Notes Editor")
        self.window.geometry("500x400")
        self.current_notes_file = None

        # Text area
        self.text = scrolledtext.ScrolledText(self.window, wrap=tk.WORD, width=60, height=20)
        self.text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # Button frame
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=5)

        # Buttons
        tk.Button(btn_frame, text="Open Default File", command=self.open_default_file).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Save", command=self.save_file).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Exit", command=self.window.destroy).pack(side=tk.LEFT, padx=5)

    def open_default_file(self):
        filename = notes_filename
        self.current_notes_file = filename
        if filename:
            with open(filename, 'r', encoding='utf-8-sig') as file:
                content = file.read()
                self.text.insert(tk.END, content)
        
    def save_file(self):
        """Save to current file or prompt for new file if none exists"""
        if not self.current_notes_file:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt")]
            )
            if filename:
                self.current_notes_file = filename
        else:
            filename = self.current_notes_file

        if filename:
            with open(filename, 'w', encoding='utf-8-sig') as file:
                content = self.text.get(1.0, tk.END)
                file.write(content)
            messagebox.showinfo("Success", f"File saved successfully at:\n{filename}")


if __name__ == "__main__":
    root = tk.Tk()
    app = VocabularyApp(root)
    root.mainloop()