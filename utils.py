"""
Utilidades generales para la aplicación
"""

import os
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import List, Dict
import platform

from mutagen import File as MutagenFile


class Utils:
    """Clase con funciones utilitarias"""

    _NOISE_PATTERNS = [
        r"\bofficial\b",
        r"\bofficial audio\b",
        r"\bofficial video\b",
        r"\baudio oficial\b",
        r"\bvideo oficial\b",
        r"\blyrics?\b",
        r"\blyric video\b",
        r"\bvisualizer\b",
        r"\bhd\b",
        r"\b4k\b",
        r"\bremastered\b",
        r"\bremaster\b",
        r"\bclean version\b",
        r"\bexplicit\b",
        r"\baudio only\b",
    ]
    
    @staticmethod
    def get_system_info() -> Dict:
        """Obtiene información del sistema"""
        return {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "python_version": platform.python_version()
        }
    
    @staticmethod
    def ensure_directory(path: str) -> bool:
        """Asegura que el directorio exista"""
        try:
            os.makedirs(path, exist_ok=True)
            return True
        except Exception as e:
            print(f"Error al crear directorio: {e}")
            return False
    
    @staticmethod
    def get_directory_size(path: str) -> str:
        """Calcula el tamaño total de un directorio"""
        try:
            total = 0
            for entry in os.scandir(path):
                if entry.is_file():
                    total += entry.stat().st_size
                elif entry.is_dir():
                    total += Utils.get_dir_size_bytes(entry.path)
            
            return Utils.format_bytes(total)
        except Exception:
            return "N/A"
    
    @staticmethod
    def get_dir_size_bytes(path: str) -> int:
        """Calcula el tamaño en bytes"""
        total = 0
        try:
            for entry in os.scandir(path):
                if entry.is_file():
                    total += entry.stat().st_size
                elif entry.is_dir():
                    total += Utils.get_dir_size_bytes(entry.path)
        except:
            pass
        return total
    
    @staticmethod
    def format_bytes(bytes_size: int) -> str:
        """Formatea bytes a formato legible"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.2f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.2f} PB"
    
    @staticmethod
    def format_duration(seconds: int) -> str:
        """Formatea segundos a formato MM:SS o HH:MM:SS"""
        if not isinstance(seconds, int) or seconds < 0:
            return "00:00"
        
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"
    
    @staticmethod
    def count_files(path: str, extension: str = None) -> int:
        """Cuenta archivos en un directorio"""
        try:
            if not os.path.exists(path):
                return 0
            
            count = 0
            for entry in os.scandir(path):
                if entry.is_file():
                    if extension is None or entry.name.endswith(extension):
                        count += 1
                elif entry.is_dir():
                    count += Utils.count_files(entry.path, extension)
            return count
        except Exception:
            return 0
    
    @staticmethod
    def get_files_list(path: str, extension: str = None) -> List[str]:
        """Obtiene lista de archivos"""
        files = []
        try:
            if not os.path.exists(path):
                return files
            
            for entry in os.scandir(path):
                if entry.is_file():
                    if extension is None or entry.name.endswith(extension):
                        files.append(entry.name)
        except Exception:
            pass
        return sorted(files)
    
    @staticmethod
    def validate_filename(filename: str) -> str:
        """Valida y limpia un nombre de archivo"""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        return filename.strip()

    @staticmethod
    def _extract_tag_value(tags, keys: List[str]):
        """Obtiene el primer valor útil de una lista de posibles claves de metadatos."""
        if not tags:
            return None

        for key in keys:
            if key not in tags:
                continue
            value = tags[key]
            if isinstance(value, (list, tuple)):
                value = value[0] if value else None
            if hasattr(value, "text"):
                value = value.text[0] if value.text else None
            if value is not None:
                text = str(value).strip()
                if text:
                    return text
        return None

    @staticmethod
    def _extract_audio_metadata(file_path: str) -> Dict:
        """Extrae título, artista y duración desde las etiquetas de audio."""
        metadata = {
            "title": None,
            "artist": None,
            "album": None,
            "duration": None,
        }

        try:
            audio = MutagenFile(file_path, easy=False)
        except Exception:
            audio = None

        if audio:
            tags = getattr(audio, "tags", None) or audio
            metadata["title"] = Utils._extract_tag_value(tags, ["title", "TIT2", "\xa9nam", "TITLE"])
            metadata["artist"] = Utils._extract_tag_value(tags, ["artist", "TPE1", "\xa9ART", "ARTIST", "albumartist", "TPE2"])
            metadata["album"] = Utils._extract_tag_value(tags, ["album", "TALB", "\xa9alb", "ALBUM"])

            duration = None
            try:
                info = getattr(audio, "info", None)
                if info and getattr(info, "length", None):
                    duration = int(round(float(info.length)))
            except Exception:
                duration = None
            metadata["duration"] = duration

        return metadata

    @staticmethod
    def _extract_name_signature(file_name: str) -> Dict:
        """Construye una firma rápida a partir del nombre del archivo."""
        stem = Path(file_name).stem
        normalized = Utils._normalize_text(stem)
        if not normalized:
            return {
                "title": "",
                "artist": "",
                "album": "",
                "duration": None,
                "duration_bucket": None,
                "base_key": "",
                "filename_candidates": [],
            }

        candidates = Utils._filename_to_candidates(file_name)
        title = Utils._select_best_candidate(candidates) if candidates else normalized
        if not title:
            title = normalized

        return {
            "title": title,
            "artist": "",
            "album": "",
            "duration": None,
            "duration_bucket": None,
            "base_key": title,
            "filename_candidates": candidates,
        }

    @staticmethod
    def _normalize_text(value: str) -> str:
        """Normaliza texto para comparación robusta de nombres de música."""
        if not value:
            return ""

        text = unicodedata.normalize("NFKD", str(value))
        text = text.encode("ascii", "ignore").decode("ascii")
        text = text.lower()
        text = text.replace("&", " and ")
        text = re.sub(r"\bft\.?\b", "feat", text)
        text = re.sub(r"\bfeat\.?\b", "feat", text)

        for pattern in Utils._NOISE_PATTERNS:
            text = re.sub(pattern, " ", text)

        # Quita bloques entre paréntesis/corchetes si solo agregan ruido comercial
        for _ in range(2):
            text = re.sub(r"[\(\[\{][^\)\]\}]{0,80}[\)\]\}]", " ", text)

        text = re.sub(r"[^a-z0-9]+", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @staticmethod
    def _filename_to_candidates(file_name: str) -> List[str]:
        """Genera candidatos de normalización desde un nombre de archivo."""
        stem = Path(file_name).stem
        normalized = Utils._normalize_text(stem)
        if not normalized:
            return []

        candidates: List[str] = []
        if re.search(r"[-–—|_]", stem):
            parts = [part.strip() for part in re.split(r"\s*[-–—|_]\s*", stem) if part.strip()]
            for part in parts:
                normalized_part = Utils._normalize_text(part)
                if normalized_part and normalized_part not in candidates:
                    candidates.append(normalized_part)

        if normalized not in candidates:
            candidates.append(normalized)

        return candidates

    @staticmethod
    def _candidate_score(value: str) -> tuple:
        """Puntúa un candidato para preferir el fragmento más útil del nombre."""
        if not value:
            return (-1, 0, 0)

        tokens = value.split()
        noise_hits = sum(1 for token in tokens if token in {"official", "audio", "video", "lyrics", "lyric", "visualizer", "hd", "4k", "remastered", "remaster", "clean", "explicit"})
        return (len(tokens) - noise_hits, -len(value), -noise_hits)

    @staticmethod
    def _select_best_candidate(candidates: List[str]) -> str:
        """Selecciona el candidato más probable para representar el título."""
        best_candidate = ""
        best_score = (-1, -1, 0)

        for candidate in candidates:
            score = Utils._candidate_score(candidate)
            if score >= best_score:
                best_candidate = candidate
                best_score = score

        return best_candidate

    @staticmethod
    def _build_track_signature(file_path: str) -> Dict:
        """Construye una firma inteligente basada en metadata y nombre del archivo."""
        metadata = Utils._extract_audio_metadata(file_path)
        file_name = Path(file_path).name
        stem_candidates = Utils._filename_to_candidates(file_name)

        title = Utils._normalize_text(metadata.get("title") or "")
        artist = Utils._normalize_text(metadata.get("artist") or "")
        album = Utils._normalize_text(metadata.get("album") or "")

        # Si no hay metadata útil, usa el nombre del archivo
        if not title and stem_candidates:
            title = Utils._select_best_candidate(stem_candidates)

        duration = metadata.get("duration")
        duration_bucket = None if not duration else int(round(duration / 2.0) * 2)

        key_parts = []
        if artist and artist != title and artist not in title and title not in artist:
            key_parts.append(artist)
        if title:
            key_parts.append(title)
        elif stem_candidates:
            key_parts.append(stem_candidates[0])
        if album and album not in key_parts and album not in title:
            key_parts.append(album)

        if not key_parts and stem_candidates:
            key_parts = [stem_candidates[0]]

        base_key = " | ".join(key_parts)
        if duration_bucket:
            base_key = f"{base_key} | {duration_bucket}s"

        return {
            "title": title,
            "artist": artist,
            "album": album,
            "duration": duration,
            "duration_bucket": duration_bucket,
            "base_key": base_key,
            "filename_candidates": stem_candidates,
        }

    @staticmethod
    def _is_similar_signature(left: Dict, right: Dict) -> bool:
        """Decide si dos firmas representan la misma pista con variaciones de nombre."""
        left_key = left.get("base_key", "")
        right_key = right.get("base_key", "")
        if not left_key or not right_key:
            return False

        if left_key == right_key:
            return True

        left_tokens = set(left_key.split())
        right_tokens = set(right_key.split())
        if not left_tokens or not right_tokens:
            return False

        overlap = len(left_tokens & right_tokens) / float(max(len(left_tokens), len(right_tokens)))
        return overlap >= 0.80

    @staticmethod
    def _group_records_by_key(records: List[Dict]) -> List[Dict]:
        """Agrupa registros por una clave ya calculada."""
        grouped_records: Dict[str, List[Dict]] = defaultdict(list)
        for record in records:
            grouped_records[record["signature"]["base_key"]].append(record)

        duplicate_groups: List[Dict] = []
        for base_key, grouped in grouped_records.items():
            if len(grouped) < 2:
                continue

            files_info = sorted(grouped, key=lambda item: (item["modified"], item["name"]))
            duplicate_groups.append({
                "match_type": "metadata" if any(item["signature"].get("artist") or item["signature"].get("album") for item in files_info) else "name",
                "key": base_key,
                "hash": files_info[0].get("hash"),
                "size": max(item["size"] for item in files_info),
                "size_formatted": Utils.format_bytes(max(item["size"] for item in files_info)),
                "count": len(files_info),
                "files": files_info,
                "reference": files_info[0]["signature"],
            })

        return duplicate_groups

    @staticmethod
    def scan_duplicate_media_files(path: str, extensions: tuple = ('.mp3', '.m4a', '.wav', '.aac', '.flac', '.opus')) -> List[Dict]:
        """Busca archivos duplicados usando metadata, normalización y hash de respaldo."""
        if not os.path.exists(path):
            return []

        records: List[Dict] = []
        records_by_size: Dict[int, List[Dict]] = defaultdict(list)
        for root, _, files in os.walk(path):
            for file_name in files:
                if not file_name.lower().endswith(extensions):
                    continue
                full_path = os.path.join(root, file_name)
                try:
                    file_size = os.path.getsize(full_path)
                except OSError:
                    continue
                try:
                    stat = os.stat(full_path)
                except OSError:
                    continue

                signature = Utils._extract_name_signature(file_name)

                record = {
                    "path": full_path,
                    "name": os.path.basename(full_path),
                    "size": file_size,
                    "size_formatted": Utils.format_bytes(file_size),
                    "modified": stat.st_mtime,
                    "hash": None,
                    "signature": signature,
                }

                records.append(record)
                records_by_size[file_size].append(record)

        duplicate_groups: List[Dict] = []
        # 1) Primero agrupa por nombre normalizado, que es barato y captura la mayoría de variantes.
        duplicate_groups.extend(Utils._group_records_by_key(records))

        # 2) Si siguen existiendo archivos con el mismo tamaño, usa una agrupación difusa más barata que el hash.
        used_paths = {
            item["path"]
            for group in duplicate_groups
            for item in group["files"]
        }
        remaining_records = [record for record in records if record["path"] not in used_paths]
        fuzzy_groups: List[Dict] = []
        size_buckets = [group for group in records_by_size.values() if len(group) > 1]
        for size_group in size_buckets:
            size_group = sorted(size_group, key=lambda item: item["signature"]["base_key"])
            while size_group:
                seed = size_group.pop(0)
                cluster = [seed]
                rest = []

                for candidate in size_group:
                    if Utils._is_similar_signature(seed["signature"], candidate["signature"]):
                        cluster.append(candidate)
                    else:
                        rest.append(candidate)

                size_group = rest
                if len(cluster) > 1:
                    files_info = sorted(cluster, key=lambda item: (item["modified"], item["name"]))
                    fuzzy_groups.append({
                        "match_type": "fuzzy",
                        "key": files_info[0]["signature"]["base_key"],
                        "hash": None,
                        "size": max(item["size"] for item in files_info),
                        "size_formatted": Utils.format_bytes(max(item["size"] for item in files_info)),
                        "count": len(files_info),
                        "files": files_info,
                        "reference": files_info[0]["signature"],
                    })

        duplicate_groups.extend(fuzzy_groups)

        duplicate_groups.sort(key=lambda group: (group["count"], group["size"]), reverse=True)
        return duplicate_groups
    
    @staticmethod
    def open_file_explorer(path: str) -> bool:
        """Abre el explorador de archivos"""
        try:
            if not os.path.exists(path):
                return False
            
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":  # macOS
                os.system(f"open '{path}'")
            else:  # Linux
                os.system(f"xdg-open '{path}'")
            return True
        except Exception:
            return False
    
    @staticmethod
    def get_recent_downloads(path: str, limit: int = 10) -> List[Dict]:
        """Obtiene las descargas más recientes"""
        try:
            files = []
            if not os.path.exists(path):
                return files
            
            for entry in os.scandir(path):
                if entry.is_file() and entry.name.endswith(('.mp3', '.m4a', '.wav', '.aac')):
                    stat = entry.stat()
                    files.append({
                        "name": entry.name,
                        "path": entry.path,
                        "size": stat.st_size,
                        "size_formatted": Utils.format_bytes(stat.st_size),
                        "modified": stat.st_mtime
                    })
            
            # Ordenar por fecha de modificación
            files.sort(key=lambda x: x["modified"], reverse=True)
            return files[:limit]
        except Exception:
            return []
    
    @staticmethod
    def save_config(config: Dict, path: str) -> bool:
        """Guarda configuración en JSON"""
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
            return True
        except Exception:
            return False
    
    @staticmethod
    def load_config(path: str) -> Dict:
        """Carga configuración desde JSON"""
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            pass
        return {}
