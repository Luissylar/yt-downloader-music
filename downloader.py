"""
Módulo de descarga de música de YouTube Music
Maneja toda la lógica de descarga y procesamiento de archivos
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Callable
import re

from yt_dlp import YoutubeDL


class MusicDownloader:
    """Clase para gestionar descargas de música desde YouTube Music"""
    
    def __init__(self):
        self.current_video_info = {}
        self.available_formats = []
        self.is_downloading = False
        self.download_progress = 0
        self.last_download_path: Optional[Path] = None
        self.last_download_error: Optional[str] = None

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
        Descarga la música y confirma que el archivo final existe.
        
        Args:
            url: URL del video
            output_path: Ruta donde guardar el archivo
            format_choice: Diccionario con la opción de formato
            progress_callback: Función para reportar progreso
        """
        self.is_downloading = True
        self.last_download_path = None
        self.last_download_error = None
        try:
            format_choice_copy = format_choice or {
                "name": "MP3 (Calidad Automática)",
                "format": "bestaudio/best",
                "extension": "mp3",
                "codec": "mp3",
            }
            destination = Path(output_path).resolve()
            extension = format_choice_copy.get("extension", "mp3").lower()
            os.makedirs(destination, exist_ok=True)
            output_template = os.path.join(str(destination), "%(title)s.%(ext)s")
            bitrate = format_choice_copy.get("bitrate", "192")

            for attempt in range(2):
                completed_paths = []

                def _postprocessor_hook(data: Dict):
                    if data.get("status") != "finished":
                        return
                    info = data.get("info_dict") or {}
                    filepath = info.get("filepath")
                    if filepath:
                        completed_paths.append(filepath)

                try:
                    if progress_callback:
                        if attempt == 0:
                            progress_callback("Iniciando descarga...", 0)
                        else:
                            progress_callback(
                                "No se encontró el archivo descargado. Reintentando...",
                                0,
                            )

                    ydl_opts = self._build_ydl_options(
                        output_template=output_template,
                        progress_callback=progress_callback,
                        audio_format=format_choice_copy.get("codec", "mp3"),
                        audio_quality=bitrate,
                    )
                    ydl_opts["postprocessor_hooks"] = [_postprocessor_hook]

                    with YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(url, download=True)

                    if isinstance(info, dict):
                        filepath = info.get("filepath")
                        if filepath:
                            completed_paths.append(filepath)

                    for filepath in reversed(completed_paths):
                        file_path = Path(filepath)
                        if not file_path.is_absolute():
                            file_path = destination / file_path
                        try:
                            file_path = file_path.resolve()
                            if (
                                file_path.parent == destination
                                and file_path.suffix.lower() == f".{extension}"
                                and file_path.is_file()
                                and file_path.stat().st_size > 0
                            ):
                                self.last_download_path = file_path
                                if progress_callback:
                                    progress_callback("✓ Descarga verificada", 100)
                                return True
                        except OSError:
                            continue

                    error_message = (
                        f"yt-dlp terminó, pero no se encontró un archivo "
                        f".{extension} válido en {destination}"
                    )
                except Exception as error:
                    error_message = str(error)

                if attempt == 1:
                    self.last_download_error = error_message
                    if progress_callback:
                        progress_callback(f"✗ Error: {error_message}", 0)
                    return False

            return False
        finally:
            self.is_downloading = False
    
    def is_url_valid(self, url: str) -> bool:
        """Verifica si la URL es válida"""
        return bool(self.extract_video_id(url))
