"""
Módulo de descarga de música de YouTube Music
Maneja toda la lógica de descarga y procesamiento de archivos
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Callable
import threading
import re

from yt_dlp import YoutubeDL


class MusicDownloader:
    """Clase para gestionar descargas de música desde YouTube Music"""
    
    def __init__(self):
        self.current_video_info = {}
        self.available_formats = []
        self.is_downloading = False
        self.download_progress = 0

    def _detect_ffmpeg_location(self) -> Optional[str]:
        """Busca una instalación usable de ffmpeg/ffprobe en PATH o en WinGet."""
        ffmpeg_path = shutil.which("ffmpeg")
        ffprobe_path = shutil.which("ffprobe")
        if ffmpeg_path and ffprobe_path:
            return str(Path(ffmpeg_path).resolve().parent)

        local_appdata = os.environ.get("LOCALAPPDATA")
        if local_appdata:
            winget_packages = Path(local_appdata) / "Microsoft" / "WinGet" / "Packages"
            candidates = sorted(winget_packages.glob("**/ffmpeg-*/bin/ffmpeg.exe"), reverse=True)
            for candidate in candidates:
                if candidate.exists():
                    probe_candidate = candidate.with_name("ffprobe.exe")
                    if probe_candidate.exists():
                        return str(candidate.parent)

        return None

    def _build_ydl_options(
        self,
        output_template: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
        audio_format: str = "mp3",
        audio_quality: str = "192",
    ) -> Dict:
        """Construye opciones de yt-dlp reutilizables."""
        options: Dict = {
            "quiet": True,
            "no_warnings": True,
            "ignoreconfig": True,
            "retries": 10,
            "fragment_retries": 10,
            "socket_timeout": 30,
            "noplaylist": True,
            "extractor_args": {
                "youtube": {
                    "player_client": ["android", "web", "mweb"],
                },
                "youtubetab": {
                    "skip": ["webpage"],
                },
            },
        }

        if output_template:
            options["outtmpl"] = output_template

        if progress_callback:
            def _hook(data: Dict):
                status = data.get("status")
                if status == "downloading":
                    downloaded = data.get("downloaded_bytes", 0)
                    total = data.get("total_bytes") or data.get("total_bytes_estimate")
                    percent = int((downloaded / total) * 100) if total else 0
                    progress_callback(f"Descargando... {percent}%", percent)
                elif status == "finished":
                    progress_callback("Procesando archivo...", 95)

            options["progress_hooks"] = [_hook]

        if audio_format:
            options["format"] = "bestaudio/best"
            options["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": audio_format,
                "preferredquality": audio_quality,
            }]

        ffmpeg_location = self._detect_ffmpeg_location()
        if ffmpeg_location:
            options["ffmpeg_location"] = ffmpeg_location

        return options
        
    def extract_video_id(self, url: str) -> Optional[str]:
        """Extrae el ID del video de una URL de YouTube"""
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]+)',
            r'(?:youtube\.com\/shorts\/)([a-zA-Z0-9_-]+)',
            r'([a-zA-Z0-9_-]{11})'  # ID directo
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    def get_video_info(
        self,
        url: str,
    ) -> Dict:
        """
        Obtiene información del video/canción
        Retorna diccionario con detalles de la música y formatos disponibles
        """
        try:
            video_id = self.extract_video_id(url)
            if not video_id:
                return {"error": "URL inválida"}
            info = None
            with YoutubeDL(self._build_ydl_options(audio_format="", audio_quality="")) as ydl:
                info = ydl.extract_info(url, download=False)

            if not info:
                return {"error": "No se pudo obtener información del video"}

            self.available_formats = self._get_available_formats(video_id)
            
            self.current_video_info = {
                "title": info.get("title", "Sin título"),
                "channel": info.get("channel", "Desconocido"),
                "duration": info.get("duration", 0),
                "thumbnail": info.get("thumbnail", ""),
                "url": url,
                "video_id": video_id,
                "description": info.get("description", ""),
                "upload_date": info.get("upload_date", ""),
                "view_count": info.get("view_count", 0),
                "formats": self.available_formats
            }
            
            return self.current_video_info
            
        except json.JSONDecodeError:
            return {"error": "Error al procesar la información del video"}
        except Exception as e:
            return {"error": f"Error inesperado: {str(e)}"}
    
    def _get_available_formats(
        self,
        video_id: str,
    ) -> List[Dict]:
        """Devuelve formatos de audio estables para la interfaz."""
        return [
            {
                "name": "MP3 (Mejor Calidad)",
                "format": "bestaudio/best",
                "extension": "mp3",
                "codec": "mp3"
            },
            {
                "name": "MP3 (128 kbps)",
                "format": "bestaudio/best",
                "extension": "mp3",
                "codec": "mp3",
                "bitrate": "128"
            },
            {
                "name": "MP3 (192 kbps)",
                "format": "bestaudio/best",
                "extension": "mp3",
                "codec": "mp3",
                "bitrate": "192"
            },
            {
                "name": "MP3 (320 kbps)",
                "format": "bestaudio/best",
                "extension": "mp3",
                "codec": "mp3",
                "bitrate": "320"
            },
            {
                "name": "AAC (128 kbps)",
                "format": "bestaudio/best",
                "extension": "m4a",
                "codec": "aac"
            },
            {
                "name": "WAV (Sin compresión)",
                "format": "bestaudio/best",
                "extension": "wav",
                "codec": "wav"
            }
        ]
    
    def download(
        self,
        url: str,
        output_path: str,
        format_choice: Dict = None,
        progress_callback: Callable = None,
    ) -> bool:
        """
        Descarga la música en un hilo separado
        
        Args:
            url: URL del video
            output_path: Ruta donde guardar el archivo
            format_choice: Diccionario con la opción de formato
            progress_callback: Función para reportar progreso
        """
        def _download_thread():
            self.is_downloading = True
            try:
                if not format_choice:
                    format_choice_copy = {
                        "name": "MP3 (Calidad Automática)",
                        "format": "bestaudio/best",
                        "extension": "mp3",
                        "codec": "mp3"
                    }
                else:
                    format_choice_copy = format_choice
                
                # Asegurar que la carpeta existe
                os.makedirs(output_path, exist_ok=True)
                
                output_template = os.path.join(output_path, '%(title)s.%(ext)s')
                bitrate = format_choice_copy.get("bitrate", "192")
                if progress_callback:
                    progress_callback("Iniciando descarga...", 0)

                ydl_opts = self._build_ydl_options(
                    output_template=output_template,
                    progress_callback=progress_callback,
                    audio_format=format_choice_copy.get("codec", "mp3"),
                    audio_quality=bitrate,
                )

                with YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])

                if progress_callback:
                    progress_callback("✓ Descarga completada", 100)
                return True
                    
            except Exception as e:
                if progress_callback:
                    progress_callback(f"✗ Error: {str(e)}", 0)
                return False
            finally:
                self.is_downloading = False
        
        # Ejecutar en hilo separado
        thread = threading.Thread(target=_download_thread, daemon=True)
        thread.start()
        return True
    
    def is_url_valid(self, url: str) -> bool:
        """Verifica si la URL es válida"""
        return bool(self.extract_video_id(url))
