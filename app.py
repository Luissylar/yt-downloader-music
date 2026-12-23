"""
Aplicación de Descarga de Música de YouTube Music
Interfaz gráfica moderna usando CustomTkinter
"""

import customtkinter as ctk
from tkinter import BooleanVar, filedialog, messagebox, simpledialog
import threading
from pathlib import Path
from typing import Optional
import os
import sys

# Agregar el directorio actual al path para importaciones cuando está empaquetado
sys.path.insert(0, os.path.dirname(__file__))

from config import APP_TITLE, WINDOW_WIDTH, WINDOW_HEIGHT, THEME_MODE, COLOR_THEME, DEFAULT_DOWNLOAD_FOLDER
from downloader import MusicDownloader
from utils import Utils

# Configuración de tema
ctk.set_appearance_mode(THEME_MODE)
ctk.set_default_color_theme(COLOR_THEME)


class YouTubeMusicDownloaderApp(ctk.CTk):
    """Aplicación principal para descargar música de YouTube Music"""
    
    def __init__(self):
        super().__init__()
        
        self.downloader = MusicDownloader()
        self.config_path = str(Path.home() / ".yt_music_dw_config.json")
        self.selected_format = None
        self.output_directory = str(Path.home() / DEFAULT_DOWNLOAD_FOLDER)
        self.duplicate_scan_running = False
        self.auto_duplicate_scan = False
        self.info_window = None
        self.settings_window = None
        self.current_url = ""
        self.info_text = None
        self.info_title_label = None
        self.format_options = None
        self.format_radios = []
        self.download_btn = None
        self.settings_path_label = None
        self.auto_duplicate_scan_var = None
        self.main_busy = False
        self.main_busy_animation_step = 0
        self.main_busy_animation_job = None
        self.main_controls = []

        self._load_saved_settings()
        
        # Configuración de la ventana
        self.title(APP_TITLE)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        
        # Crear la interfaz
        self._setup_ui()
        self.center_window()
        
    def center_window(self):
        """Centra la ventana en la pantalla"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

    def _load_saved_settings(self):
        """Carga la configuración persistente si existe."""
        saved_config = Utils.load_config(self.config_path)
        self.output_directory = saved_config.get("output_directory", self.output_directory)
        self.auto_duplicate_scan = bool(saved_config.get("auto_duplicate_scan", False))

    def _save_current_settings(self):
        """Guarda la configuración persistente actual."""
        config = {
            "output_directory": self.output_directory,
            "auto_duplicate_scan": self.auto_duplicate_scan,
        }
        return Utils.save_config(config, self.config_path)

    def _on_close(self):
        """Cierra ventanas secundarias y guarda la configuración."""
        self._save_current_settings()
        if self.info_window is not None and self.info_window.winfo_exists():
            self.info_window.destroy()
        if self.settings_window is not None and self.settings_window.winfo_exists():
            self.settings_window.destroy()
        self.destroy()

    def _safe_after(self, callback):
        """Ejecuta una acción en el hilo de la interfaz."""
        try:
            self.after(0, callback)
        except Exception:
            pass

    def _safe_configure_widget(self, widget, **kwargs):
        """Configura un widget solo si sigue existiendo."""
        if widget is None:
            return

        try:
            if widget.winfo_exists():
                widget.configure(**kwargs)
        except Exception:
            pass

    def _set_widget_state(self, widget, state: str):
        """Cambia el estado de un widget si sigue activo."""
        self._safe_configure_widget(widget, state=state)

    def _set_main_busy_state(self, busy: bool):
        """Bloquea o desbloquea los controles principales durante la descarga."""
        self.main_busy = busy

        for widget in self.main_controls:
            self._set_widget_state(widget, "disabled" if busy else "normal")

        if busy:
            self.main_busy_animation_step = 0
            self._animate_main_busy()
        else:
            if self.main_busy_animation_job is not None:
                try:
                    self.after_cancel(self.main_busy_animation_job)
                except Exception:
                    pass
                self.main_busy_animation_job = None
            self._safe_configure_widget(self.start_btn, text="▶ Empezar")

    def _animate_main_busy(self):
        """Anima el texto de descarga en el botón principal."""
        if not self.main_busy:
            return

        dots = "." * (self.main_busy_animation_step % 4)
        self._safe_configure_widget(self.start_btn, text=f"⏳ Descargando{dots}")
        self.main_busy_animation_step += 1

        try:
            self.main_busy_animation_job = self.after(350, self._animate_main_busy)
        except Exception:
            self.main_busy_animation_job = None

    def _set_progress(self, message: str, progress: int):
        """Actualiza el estado visual de descarga."""
        if hasattr(self, "progress_text"):
            self.progress_text.configure(text=message)
        if hasattr(self, "progress_bar"):
            self.progress_bar.set(max(0, min(progress, 100)) / 100.0)

    def _set_main_status(self, message: str):
        """Actualiza el texto de estado del panel principal."""
        if hasattr(self, "main_status_label"):
            self.main_status_label.configure(text=message)

    def _refresh_settings_window(self):
        """Refresca los campos visibles de la ventana de configuración."""
        if self.settings_window is None or not self.settings_window.winfo_exists():
            return

        self.settings_path_label.configure(text=self.output_directory)
        self.auto_duplicate_scan_var.set(self.auto_duplicate_scan)

    def _refresh_info_window(self):
        """Refresca la información visible de la ventana de detalles."""
        if self.info_window is None or not self.info_window.winfo_exists():
            return

        video_info = self.downloader.current_video_info
        if not video_info:
            return

        self.info_title_label.configure(text=video_info.get("title", "Sin título"))

        duration_minutes = video_info.get("duration", 0) // 60
        duration_seconds = video_info.get("duration", 0) % 60
        info_content = f"""🎤 Artista: {video_info.get('channel', 'N/A')}
⏱️ Duración: {duration_minutes:02d}:{duration_seconds:02d}
👀 Vistas: {video_info.get('view_count', 0):,}
📅 Fecha: {video_info.get('upload_date', 'N/A')}"""

        self.info_text.configure(state="normal")
        self.info_text.delete("1.0", "end")
        self.info_text.insert("1.0", info_content)
        self.info_text.configure(state="disabled")
        self.update_format_options(video_info.get("formats", []))

    def _open_window(self, window_attr: str, factory):
        """Crea o trae al frente una ventana secundaria."""
        window = getattr(self, window_attr)
        if window is not None and window.winfo_exists():
            window.deiconify()
            window.lift()
            window.focus_force()
            return window

        window = factory()
        setattr(self, window_attr, window)
        return window
    
    def _setup_ui(self):
        """Configura la interfaz de usuario"""
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.pack(side="top", fill="both", expand=True, padx=18, pady=18)

        shell = ctk.CTkFrame(self.main_frame, fg_color=("gray96", "gray15"), corner_radius=18)
        shell.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.92, relheight=0.82)

        top_row = ctk.CTkFrame(shell, fg_color="transparent")
        top_row.pack(fill="x", padx=18, pady=(16, 0))

        title_block = ctk.CTkFrame(top_row, fg_color="transparent")
        title_block.pack(side="left", fill="x", expand=True)

        title_label = ctk.CTkLabel(
            title_block,
            text="YouTube Music Downloader",
            font=("Arial", 26, "bold")
        )
        title_label.pack(anchor="w")

        subtitle_label = ctk.CTkLabel(
            title_block,
            text="Pega un enlace, obtiene la información y elige el formato antes de descargar.",
            font=("Arial", 12),
            text_color="gray",
            justify="left"
        )
        subtitle_label.pack(anchor="w", pady=(4, 0))

        self.settings_btn = ctk.CTkButton(
            top_row,
            text="⚙",
            command=self.open_settings_window,
            width=42,
            height=42,
            corner_radius=21,
            font=("Arial", 18, "bold"),
            fg_color="gray60"
        )
        self.settings_btn.pack(side="right", padx=(10, 0))

        center_block = ctk.CTkFrame(shell, fg_color="transparent")
        center_block.pack(fill="both", expand=True, padx=18, pady=18)

        url_label = ctk.CTkLabel(
            center_block,
            text="Enlace de música",
            font=("Arial", 13, "bold")
        )
        url_label.pack(anchor="w", pady=(0, 8))

        url_row = ctk.CTkFrame(center_block, fg_color="transparent")
        url_row.pack(fill="x")

        self.url_entry = ctk.CTkEntry(
            url_row,
            placeholder_text="https://music.youtube.com/watch?v=...",
            height=46,
            font=("Arial", 12)
        )
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.url_entry.bind("<Return>", lambda e: self.fetch_info())

        clear_btn = ctk.CTkButton(
            url_row,
            text="✕",
            command=self.clear_info,
            width=46,
            height=46,
            corner_radius=14,
            font=("Arial", 14, "bold"),
            fg_color="gray60"
        )
        clear_btn.pack(side="right")

        self.start_btn = ctk.CTkButton(
            center_block,
            text="▶ Empezar",
            command=self.fetch_info,
            height=52,
            font=("Arial", 14, "bold"),
            fg_color=("#0066CC", "#0066CC")
        )
        self.start_btn.pack(fill="x", pady=(18, 10))

        self.main_status_label = ctk.CTkLabel(
            center_block,
            text="Listo para analizar el enlace.",
            font=("Arial", 11),
            text_color="gray"
        )
        self.main_status_label.pack(anchor="w")

        footer_frame = ctk.CTkFrame(shell, fg_color="transparent")
        footer_frame.pack(fill="x", padx=18, pady=(0, 18))

        self.progress_bar = ctk.CTkProgressBar(footer_frame, height=14)
        self.progress_bar.pack(fill="x", pady=(0, 6))
        self.progress_bar.set(0)

        self.progress_text = ctk.CTkLabel(
            footer_frame,
            text="Esperando acción.",
            font=("Arial", 10),
            text_color="gray"
        )
        self.progress_text.pack(anchor="w")

        self.log_text = ctk.CTkTextbox(
            footer_frame,
            height=90,
            font=("Courier New", 9),
            fg_color=("gray90", "gray25")
        )
        self.log_text.pack(fill="both", expand=True, pady=(10, 0))
        self.log_text.configure(state="disabled")

        self.main_controls = [self.url_entry, clear_btn, self.settings_btn, self.start_btn]

    def open_info_window(self, info: dict):
        """Abre o actualiza la ventana de información y formatos."""
        def factory():
            window = ctk.CTkToplevel(self)
            window.title("Información y formatos")
            window.geometry("760x540")
            window.transient(self)
            window.grab_set()

            container = ctk.CTkScrollableFrame(window, fg_color="transparent")
            container.pack(fill="both", expand=True, padx=16, pady=16)

            header = ctk.CTkFrame(container, fg_color=("gray95", "gray18"), corner_radius=18)
            header.pack(fill="x", pady=(0, 12))

            self.info_title_label = ctk.CTkLabel(
                header,
                text=info.get("title", "Sin título"),
                font=("Arial", 20, "bold"),
                wraplength=680,
                justify="left"
            )
            self.info_title_label.pack(anchor="w", padx=16, pady=(16, 8))

            self.info_text = ctk.CTkTextbox(header, height=110, font=("Arial", 11), fg_color=("gray90", "gray25"))
            self.info_text.pack(fill="x", padx=16, pady=(0, 16))
            self.info_text.configure(state="disabled")

            info_actions = ctk.CTkFrame(container, fg_color="transparent")
            info_actions.pack(fill="x", pady=(0, 10))

            info_actions_title = ctk.CTkLabel(info_actions, text="Formatos disponibles", font=("Arial", 13, "bold"))
            info_actions_title.pack(anchor="w", pady=(0, 8))

            self.format_var = ctk.StringVar(value="")
            self.format_options = ctk.CTkFrame(info_actions, fg_color=("gray95", "gray18"), corner_radius=14)
            self.format_options.pack(fill="x")
            self.format_radios = []

            self.download_btn = ctk.CTkButton(
                container,
                text="Descargar",
                command=self.start_download,
                height=52,
                font=("Arial", 14, "bold"),
                fg_color=("#0066CC", "#0066CC")
            )
            self.download_btn.pack(fill="x", pady=(14, 0))

            hint = ctk.CTkLabel(
                container,
                text="La descarga usará la carpeta guardada en ajustes.",
                font=("Arial", 10),
                text_color="gray"
            )
            hint.pack(anchor="w", pady=(8, 0))

            return window

        window = self._open_window("info_window", factory)
        self.downloader.current_video_info = info
        self._refresh_info_window()
        return window

    def open_settings_window(self):
        """Abre la ventana de configuración de carpeta y duplicados."""
        def factory():
            window = ctk.CTkToplevel(self)
            window.title("Configuración")
            window.geometry("640x460")
            window.transient(self)
            window.grab_set()

            root = ctk.CTkFrame(window, fg_color="transparent")
            root.pack(fill="both", expand=True, padx=16, pady=16)

            title = ctk.CTkLabel(root, text="Configuración", font=("Arial", 22, "bold"))
            title.pack(anchor="w")

            subtitle = ctk.CTkLabel(
                root,
                text="Elige la carpeta de descarga, abre la carpeta actual y define cómo manejar duplicados.",
                font=("Arial", 11),
                text_color="gray",
                wraplength=580,
                justify="left"
            )
            subtitle.pack(anchor="w", pady=(4, 14))

            folder_card = ctk.CTkFrame(root, fg_color=("gray95", "gray18"), corner_radius=16)
            folder_card.pack(fill="x", pady=(0, 14))

            folder_label = ctk.CTkLabel(folder_card, text="Carpeta de descarga", font=("Arial", 13, "bold"))
            folder_label.pack(anchor="w", padx=14, pady=(14, 6))

            self.settings_path_label = ctk.CTkLabel(
                folder_card,
                text=self.output_directory,
                font=("Arial", 10),
                text_color="gray",
                wraplength=550,
                justify="left"
            )
            self.settings_path_label.pack(anchor="w", padx=14, pady=(0, 10))

            folder_buttons = ctk.CTkFrame(folder_card, fg_color="transparent")
            folder_buttons.pack(fill="x", padx=14, pady=(0, 14))

            select_btn = ctk.CTkButton(
                folder_buttons,
                text="Seleccionar carpeta",
                command=self.browse_directory,
                height=40,
                font=("Arial", 11, "bold")
            )
            select_btn.pack(side="left", expand=True, fill="x", padx=(0, 8))

            open_btn = ctk.CTkButton(
                folder_buttons,
                text="Abrir carpeta",
                command=self.open_directory,
                height=40,
                font=("Arial", 11, "bold"),
                fg_color="gray60"
            )
            open_btn.pack(side="left", expand=True, fill="x")

            duplicates_card = ctk.CTkFrame(root, fg_color=("gray95", "gray18"), corner_radius=16)
            duplicates_card.pack(fill="x", pady=(0, 14))

            duplicates_label = ctk.CTkLabel(duplicates_card, text="Duplicados", font=("Arial", 13, "bold"))
            duplicates_label.pack(anchor="w", padx=14, pady=(14, 8))

            self.auto_duplicate_scan_var = ctk.BooleanVar(value=self.auto_duplicate_scan)
            duplicate_toggle = ctk.CTkCheckBox(
                duplicates_card,
                text="Detectar duplicados automáticamente después de descargar",
                variable=self.auto_duplicate_scan_var,
                font=("Arial", 11)
            )
            duplicate_toggle.pack(anchor="w", padx=14, pady=(0, 8))

            scan_btn = ctk.CTkButton(
                duplicates_card,
                text="Detectar duplicados ahora",
                command=self.find_duplicates_in_output_directory,
                height=40,
                font=("Arial", 11, "bold"),
                fg_color="gray60"
            )
            scan_btn.pack(fill="x", padx=14, pady=(0, 14))

            save_btn = ctk.CTkButton(
                root,
                text="Guardar",
                command=self.save_settings,
                height=46,
                font=("Arial", 13, "bold"),
                fg_color=("#0066CC", "#0066CC")
            )
            save_btn.pack(fill="x")

            return window

        window = self._open_window("settings_window", factory)
        self._refresh_settings_window()
        return window

    def save_settings(self):
        """Guarda la configuración de carpeta y duplicados."""
        if getattr(self, "auto_duplicate_scan_var", None) is not None:
            self.auto_duplicate_scan = bool(self.auto_duplicate_scan_var.get())

        if not self._save_current_settings():
            messagebox.showerror("Error", "No se pudo guardar la configuración")
            return

        self._refresh_settings_window()
        messagebox.showinfo("Configuración", "La configuración se guardó correctamente")
        self.log_message(f"⚙️ Configuración guardada: {self.output_directory}")

        if self.settings_window is not None and self.settings_window.winfo_exists():
            self.settings_window.destroy()
            self.settings_window = None

    def _update_info_window_after_fetch(self, info: dict):
        """Abre la ventana de información con los datos obtenidos."""
        self.open_info_window(info)
        self._set_main_status("Información lista. Revisa la nueva ventana para elegir formato y descargar.")
        self.start_btn.configure(state="normal")
        self._set_progress("Listo para descargar.", 0)
        self.log_message(f"✓ Información obtenida: {info.get('title', 'Sin título')}")

    def _handle_fetch_error(self, error_message: str):
        """Muestra el error de forma segura en el hilo UI."""
        messagebox.showerror("Error", error_message)
        self.log_message(f"❌ Error: {error_message}")
        self.start_btn.configure(state="normal")
        self._set_main_status("No se pudo obtener la información del enlace.")

    def _handle_download_finished(
        self,
        success: bool,
        downloaded_path: Optional[Path] = None,
        error_message: Optional[str] = None,
    ):
        """Finaliza la descarga en la interfaz."""
        self._safe_configure_widget(self.download_btn, state="normal")
        self._set_main_busy_state(False)
        if success:
            self.log_message("✅ Descarga completada exitosamente")
            messagebox.showinfo(
                "Éxito",
                f"La música se descargó correctamente en:\n{downloaded_path or self.output_directory}",
            )
            self._set_progress("Descarga completada.", 100)
            if self.auto_duplicate_scan:
                self.find_duplicates_in_output_directory()
        else:
            error_text = error_message or "No se pudo verificar el archivo descargado."
            self.log_message(f"❌ La descarga falló: {error_text}")
            messagebox.showerror("Error", f"La descarga falló:\n{error_text}")
            self._set_progress("La descarga falló.", 0)

    def _handle_download_error(self, error_message: str):
        """Muestra un error de descarga en la interfaz."""
        self._safe_configure_widget(self.download_btn, state="normal")
        self._set_main_busy_state(False)
        self.log_message(f"❌ Error: {error_message}")
        messagebox.showerror("Error", f"Error en la descarga: {error_message}")
        self._set_progress("Error en la descarga.", 0)
    
    def log_message(self, message: str):
        """Añade un mensaje al log"""
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")
        self.update()
    
    def fetch_info(self):
        """Obtiene la información del video"""
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showwarning("Advertencia", "Por favor ingresa una URL")
            return
        
        if not self.downloader.is_url_valid(url):
            messagebox.showerror("Error", "URL no válida. Asegúrate que sea una URL de YouTube")
            return
        
        self.current_url = url
        self.log_message(f"🔍 Obteniendo información de: {url}")
        self.start_btn.configure(state="disabled")
        self._set_main_status("Analizando el enlace...")
        self._set_progress("Obteniendo información...", 0)
        
        def fetch_thread():
            try:
                info = self.downloader.get_video_info(url)
                
                if "error" in info:
                    self._safe_after(lambda: self._handle_fetch_error(info["error"]))
                else:
                    self._safe_after(lambda: self._update_info_window_after_fetch(info))
                    
            except Exception as e:
                self._safe_after(lambda error=str(e): self._handle_fetch_error(f"Error al obtener información: {error}"))
            finally:
                self._safe_after(lambda: self.start_btn.configure(state="normal"))
        
        thread = threading.Thread(target=fetch_thread, daemon=True)
        thread.start()
    
    def update_format_options(self, formats: list):
        """Actualiza las opciones de formato disponibles"""
        if getattr(self, "format_options", None) is None:
            return

        for radio in getattr(self, "format_radios", []):
            radio.destroy()
        self.format_radios = []
        
        if not formats:
            formats = [{
                "name": "MP3 (Calidad Automática)",
                "format": "bestaudio/best",
                "extension": "mp3",
                "codec": "mp3"
            }]
        
        for fmt in formats:
            radio = ctk.CTkRadioButton(
                self.format_options,
                text=fmt["name"],
                variable=self.format_var,
                value=fmt["name"],
                command=lambda f=fmt: self.select_format(f),
                font=("Arial", 11)
            )
            radio.pack(anchor="w", padx=20, pady=5)
            self.format_radios.append(radio)
        
        if formats:
            self.selected_format = formats[0]
            self.format_var.set(formats[0]["name"])
    
    def select_format(self, format_info: dict):
        """Selecciona un formato"""
        self.selected_format = format_info
        self.log_message(f"✓ Formato seleccionado: {format_info['name']}")
    
    def browse_directory(self):
        """Abre el diálogo para seleccionar directorio"""
        directory = filedialog.askdirectory(
            title="Selecciona directorio para guardar las descargas",
            initialdir=self.output_directory
        )
        
        if directory:
            self.output_directory = directory
            self._refresh_settings_window()
            self.log_message(f"📁 Directorio cambiado a: {self.output_directory}")

    def _get_expected_download_path(self) -> Path:
        """Calcula la ruta esperada del archivo a descargar."""
        title = self.downloader.current_video_info.get("title", "")
        extension = self.selected_format.get("extension", "mp3") if self.selected_format else "mp3"
        filename = Utils.validate_filename(title) if title else "download"
        return Path(self.output_directory) / f"{filename}.{extension}"

    def find_duplicates_in_output_directory(self):
        """Analiza la carpeta seleccionada y muestra archivos duplicados."""
        if not os.path.exists(self.output_directory):
            messagebox.showwarning("Advertencia", "Selecciona primero una carpeta de descarga válida")
            return

        if self.duplicate_scan_running:
            messagebox.showinfo("Duplicados", "Ya hay un análisis de duplicados en curso")
            return

        self.duplicate_scan_running = True
        self.progress_text.configure(text="Analizando duplicados...")
        self.log_message("🧹 Analizando duplicados en segundo plano")

        def scan_thread():
            try:
                duplicate_groups = Utils.scan_duplicate_media_files(self.output_directory)
                self.after(0, lambda: self._finish_duplicate_scan(duplicate_groups))
            except Exception as error:
                self.after(0, lambda: self._duplicate_scan_failed(error))

        threading.Thread(target=scan_thread, daemon=True).start()

    def _finish_duplicate_scan(self, duplicate_groups: list):
        """Finaliza el análisis de duplicados en el hilo de la interfaz."""
        self.duplicate_scan_running = False
        self.progress_text.configure(text="Listo para descargar")

        if not duplicate_groups:
            messagebox.showinfo("Duplicados", "No se encontraron archivos duplicados en la carpeta seleccionada")
            self.log_message("🧹 No se encontraron duplicados")
            return

        self.log_message(f"🧹 Duplicados encontrados: {len(duplicate_groups)} grupos")
        self.show_duplicate_results_window(duplicate_groups)

    def _duplicate_scan_failed(self, error: Exception):
        """Restaura la interfaz si el escaneo falla."""
        self.duplicate_scan_running = False
        self.progress_text.configure(text="Listo para descargar")
        messagebox.showerror("Error", f"No se pudo analizar duplicados: {error}")
        self.log_message(f"❌ Error analizando duplicados: {error}")

    def show_duplicate_results_window(self, duplicate_groups: list):
        """Muestra una ventana con los grupos de duplicados."""
        window = ctk.CTkToplevel(self)
        window.title("Duplicados detectados")
        window.geometry("980x700")
        window.transient(self)
        window.grab_set()

        header = ctk.CTkLabel(
            window,
            text="",
            font=("Arial", 18, "bold")
        )
        header.pack(pady=(15, 8), padx=20, anchor="w")

        hint = ctk.CTkLabel(
            window,
            text="Marca los archivos duplicados que quieres eliminar y usa el botón inferior. El archivo conservado queda protegido.",
            text_color="gray",
            wraplength=920,
            justify="left"
        )
        hint.pack(pady=(0, 10), padx=20, anchor="w")

        scroll = ctk.CTkScrollableFrame(window, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=15, pady=(0, 10))

        footer = ctk.CTkFrame(window, fg_color="transparent")
        footer.pack(fill="x", padx=15, pady=(0, 15))

        selection_label = ctk.CTkLabel(
            footer,
            text="0 archivo(s) seleccionados",
            text_color="gray"
        )
        selection_label.pack(anchor="w", padx=5, pady=(0, 8))

        button_row = ctk.CTkFrame(footer, fg_color="transparent")
        button_row.pack(fill="x")

        checkbox_items = []

        def get_selected_files():
            return [item["file_info"] for item in checkbox_items if item["var"].get()]

        def update_selection_state():
            selected_count = len(get_selected_files())
            selection_label.configure(text=f"{selected_count} archivo(s) seleccionados")
            delete_selected_btn.configure(state="normal" if selected_count else "disabled")
            clear_selection_btn.configure(state="normal" if selected_count else "disabled")

        def set_all_selection(checked: bool):
            for item in checkbox_items:
                item["var"].set(checked)
            update_selection_state()

        def render_groups(groups: list):
            nonlocal checkbox_items
            checkbox_items = []

            for child in scroll.winfo_children():
                child.destroy()

            header.configure(text=f"🧹 Duplicados detectados: {len(groups)} grupo(s)")

            if not groups:
                empty_label = ctk.CTkLabel(
                    scroll,
                    text="No quedan duplicados pendientes.",
                    text_color="gray",
                    font=("Arial", 14)
                )
                empty_label.pack(pady=30, padx=20)
                select_all_btn.configure(state="disabled")
                clear_selection_btn.configure(state="disabled")
                delete_selected_btn.configure(state="disabled")
                selection_label.configure(text="0 archivo(s) seleccionados")
                return

            for index, group in enumerate(groups, start=1):
                group_frame = ctk.CTkFrame(scroll, fg_color=("gray92", "gray18"))
                group_frame.pack(fill="x", padx=5, pady=8)

                title = ctk.CTkLabel(
                    group_frame,
                    text=f"Grupo {index} | {group['count']} archivos | {group['size_formatted']}",
                    font=("Arial", 12, "bold")
                )
                title.pack(pady=(10, 6), padx=12, anchor="w")

                canonical = group["files"][0]
                canonical_label = ctk.CTkLabel(
                    group_frame,
                    text=f"Conservado: {canonical['name']}  ({canonical['size_formatted']})",
                    text_color="gray"
                )
                canonical_label.pack(padx=12, anchor="w")

                for file_info in group["files"]:
                    if file_info is canonical:
                        continue

                    row = ctk.CTkFrame(group_frame, fg_color="transparent")
                    row.pack(fill="x", padx=12, pady=4)

                    file_var = BooleanVar(value=False)
                    checkbox = ctk.CTkCheckBox(
                        row,
                        text=f"{file_info['name']}  ({file_info['size_formatted']})",
                        variable=file_var,
                        command=update_selection_state
                    )
                    checkbox.pack(anchor="w")

                    checkbox_items.append({"var": file_var, "file_info": file_info})

                rename_btn = ctk.CTkButton(
                    group_frame,
                    text="✏️ Renombrar conservado",
                    command=lambda g=group, w=window: self.rename_duplicate_file(g, w),
                    height=38,
                    font=("Arial", 11, "bold")
                )
                rename_btn.pack(fill="x", padx=12, pady=(10, 12))

            update_selection_state()

        def delete_selected_files():
            selected_files = get_selected_files()
            if not selected_files:
                messagebox.showwarning("Duplicados", "Selecciona al menos un archivo para eliminar")
                return

            confirm = messagebox.askyesno(
                "Eliminar duplicados",
                f"Se eliminarán {len(selected_files)} archivo(s) seleccionado(s). ¿Deseas continuar?"
            )
            if not confirm:
                return

            deleted = self._delete_duplicate_files(selected_files)
            self.log_message(f"🗑️ Eliminados {deleted} archivo(s) duplicado(s)")
            messagebox.showinfo("Duplicados", f"Se eliminaron {deleted} archivo(s) duplicado(s)")

            updated_groups = Utils.scan_duplicate_media_files(self.output_directory)
            render_groups(updated_groups)

        select_all_btn = ctk.CTkButton(
            button_row,
            text="Seleccionar todo",
            command=lambda: set_all_selection(True),
            height=40,
            fg_color="gray60"
        )
        select_all_btn.pack(side="left", expand=True, fill="x", padx=(0, 8))

        clear_selection_btn = ctk.CTkButton(
            button_row,
            text="Limpiar selección",
            command=lambda: set_all_selection(False),
            height=40,
            fg_color="gray60"
        )
        clear_selection_btn.pack(side="left", expand=True, fill="x", padx=(0, 8))

        delete_selected_btn = ctk.CTkButton(
            button_row,
            text="🗑️ Eliminar seleccionados",
            command=delete_selected_files,
            height=40,
            font=("Arial", 11, "bold"),
            fg_color="gray60"
        )
        delete_selected_btn.pack(side="left", expand=True, fill="x")

        close_btn = ctk.CTkButton(
            footer,
            text="Cerrar",
            command=window.destroy,
            height=40,
            fg_color="gray60"
        )
        close_btn.pack(padx=5, pady=(10, 0), fill="x")

        render_groups(list(duplicate_groups))

    def _delete_duplicate_files(self, file_infos: list) -> int:
        """Elimina una lista de archivos y devuelve cuántos se borraron."""
        deleted = 0
        for file_info in file_infos:
            try:
                os.remove(file_info["path"])
                deleted += 1
            except OSError as error:
                self.log_message(f"⚠️ No se pudo eliminar {file_info['name']}: {error}")

        return deleted

    def delete_duplicate_group(self, group: dict, window=None):
        """Elimina las copias duplicadas de un grupo conservando el primer archivo."""
        duplicate_files = group["files"][1:]
        if not duplicate_files:
            return

        confirm = messagebox.askyesno(
            "Eliminar duplicados",
            f"Se eliminarán {len(duplicate_files)} copia(s) y se conservará el primer archivo. ¿Deseas continuar?"
        )
        if not confirm:
            return

        deleted = self._delete_duplicate_files(duplicate_files)

        self.log_message(f"🗑️ Eliminadas {deleted} copia(s) duplicada(s)")
        messagebox.showinfo("Duplicados", f"Se eliminaron {deleted} archivo(s) duplicado(s)")

    def rename_duplicate_file(self, group: dict, window=None):
        """Renombra el archivo conservado de un grupo duplicado."""
        target_file = group["files"][0]
        current_path = Path(target_file["path"])
        new_base_name = simpledialog.askstring(
            "Renombrar archivo",
            "Nuevo nombre del archivo sin extensión:",
            initialvalue=current_path.stem,
            parent=self
        )

        if not new_base_name:
            return

        clean_name = Utils.validate_filename(new_base_name)
        new_path = current_path.with_name(f"{clean_name}{current_path.suffix}")

        if new_path == current_path:
            return

        if new_path.exists():
            messagebox.showwarning("Renombrar archivo", "Ya existe un archivo con ese nombre")
            return

        try:
            os.rename(current_path, new_path)
            self.log_message(f"✏️ Renombrado: {current_path.name} -> {new_path.name}")
            messagebox.showinfo("Renombrado", f"Archivo renombrado a:\n{new_path.name}")
            if window:
                window.destroy()
        except OSError as error:
            messagebox.showerror("Renombrar archivo", f"No se pudo renombrar el archivo: {error}")
    
    def open_directory(self):
        """Abre la carpeta de descargas"""
        try:
            os.makedirs(self.output_directory, exist_ok=True)
            os.startfile(self.output_directory)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la carpeta: {e}")
    
    def start_download(self):
        """Inicia la descarga"""
        url = self.current_url or self.url_entry.get().strip()
        
        if not url:
            messagebox.showwarning("Advertencia", "Por favor ingresa una URL")
            return
        
        if not self.downloader.current_video_info:
            messagebox.showwarning("Advertencia", "Por favor obtén la información primero")
            return
        
        if not self.selected_format:
            messagebox.showwarning("Advertencia", "Por favor selecciona un formato")
            return

        if self.info_window is not None and self.info_window.winfo_exists():
            self.info_window.destroy()
            self.info_window = None

        self._set_main_busy_state(True)

        expected_path = self._get_expected_download_path()
        if expected_path.exists():
            proceed = messagebox.askyesno(
                "Duplicado detectado",
                f"Ya existe un archivo con el mismo nombre:\n{expected_path.name}\n\n¿Quieres seguir descargando de todos modos?"
            )
            if not proceed:
                self._set_main_busy_state(False)
                self.find_duplicates_in_output_directory()
                return
        
        self._safe_configure_widget(self.download_btn, state="disabled")
        self.log_message(f"⬇️ Iniciando descarga: {self.downloader.current_video_info['title']}")
        self.log_message(f"📁 Destino: {self.output_directory}")
        self.log_message(f"🎧 Formato: {self.selected_format['name']}")

        def progress_callback(message: str, progress: int):
            """Callback para actualizar el progreso"""
            self._safe_after(lambda: self._set_progress(message, progress))
            if progress > 0:
                self._safe_after(lambda: self.log_message(f"{message}"))
        
        def download_thread():
            try:
                success = self.downloader.download(
                    url,
                    self.output_directory,
                    self.selected_format,
                    progress_callback,
                )
                downloaded_path = self.downloader.last_download_path
                error_message = self.downloader.last_download_error
                self._safe_after(
                    lambda: self._handle_download_finished(
                        success,
                        downloaded_path,
                        error_message,
                    )
                )
                    
            except Exception as e:
                self._safe_after(lambda error=str(e): self._handle_download_error(error))
            finally:
                self._safe_after(lambda: self._safe_configure_widget(self.download_btn, state="normal"))
        
        thread = threading.Thread(target=download_thread, daemon=True)
        thread.start()
    
    def clear_info(self):
        """Limpia la información"""
        self.url_entry.delete(0, "end")
        self.current_url = ""
        self.selected_format = None
        self.downloader.current_video_info = {}
        if self.info_window is not None and self.info_window.winfo_exists():
            self.info_window.destroy()
            self.info_window = None
        self._set_progress("Esperando acción.", 0)
        self._set_main_status("Listo para analizar el enlace.")
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.log_message("🗑️ Información limpiada")


def main():
    """Función principal"""
    app = YouTubeMusicDownloaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
