# 🎵 YouTube Music Downloader

Una aplicación completa y moderna en Python para descargar música de YouTube Music con interfaz gráfica intuitiva.

## ✨ Características

- **Interfaz Moderna**: Interfaz gráfica moderna y responsiva con CustomTkinter
- **Descarga de Alta Calidad**: Soporta múltiples formatos y bitrates
- **Información Detallada**: Obtén información del video antes de descargar
- **Múltiples Formatos**: MP3, AAC, WAV con diferentes calidades
- **Selector de Directorios**: Elige dónde guardar tus descargas
- **Barra de Progreso**: Visualiza el progreso en tiempo real
- **Log de Eventos**: Historial completo de descargas
- **URLs Flexibles**: Soporta youtube.com, youtu.be, shorts y más

## 🛠️ Requisitos

- Python 3.11 o superior
- FFmpeg instalado en tu sistema
- Deno 2.3 o superior, necesario para resolver los desafíos JavaScript de YouTube
- Las librerías en `requirements.txt`

En Windows, instala Deno con:

```powershell
winget install DenoLand.Deno
```

En macOS o Linux, consulta las [instrucciones oficiales de instalación de Deno](https://docs.deno.com/runtime/getting_started/installation/).

### Instalar FFmpeg

#### En Windows (usando Chocolatey o descarga directa):

```bash
# Con Chocolatey
choco install ffmpeg

# O descarga desde: https://ffmpeg.org/download.html
```

#### En macOS:

```bash
brew install ffmpeg
```

#### En Linux:

```bash
sudo apt-get install ffmpeg
```

## 📦 Instalación

1. **Clonar o descargar el repositorio**

```bash
cd c:\Users\PC\Desktop\dev\python\yt-music-dw
```

2. **Crear un entorno virtual (recomendado)**

```bash
python -m venv venv
venv\Scripts\activate  # En Windows
# source venv/bin/activate  # En macOS/Linux
```

3. **Instalar las dependencias**

```bash
pip install -r requirements.txt
```

## 🚀 Uso

### Ejecutar la aplicación

```bash
python app.py
```

### Pasos para descargar:

1. **Ingresa la URL**: Pega la URL de YouTube Music en el campo de entrada
2. **Obtén Información**: Haz clic en "🔍 Obtener Información" para ver detalles
3. **Selecciona Formato**: Elige el formato y calidad deseada
4. **Elige Directorio**: Selecciona dónde guardar la música (opcional)
5. **Descarga**: Haz clic en "⬇️ DESCARGAR MÚSICA"

## 📋 Formatos Soportados

- **MP3 (Mejor Calidad)** - Calidad automática
- **MP3 128 kbps** - Para ahorrar espacio
- **MP3 192 kbps** - Calidad media
- **MP3 320 kbps** - Alta calidad
- **AAC 128 kbps** - Alternativa de Apple
- **WAV** - Sin compresión (usa mucho espacio)

## 📁 Estructura del Proyecto

```
yt-music-dw/
├── app.py              # Aplicación principal con GUI
├── downloader.py       # Lógica de descarga
├── requirements.txt    # Dependencias del proyecto
├── README.md          # Este archivo
└── LICENSE            # Licencia del proyecto
```

## 🔧 Configuración Avanzada

### Cambiar directorio por defecto

En `app.py`, modifica:

```python
self.output_directory = str(Path.home() / "Descargas" / "MisMusicas")
```

### Agregar más formatos

En `downloader.py`, en el método `_get_available_formats()`, agrega más diccionarios al array `formats`.

## 🐛 Solución de Problemas

### "yt-dlp not found"

```bash
python -m pip install -r requirements.txt
```

### Error HTTP 403 al descargar

Actualiza las dependencias con el comando anterior e instala Deno. Después, abre una terminal nueva y comprueba que está disponible:

```powershell
deno --version
```

### "FFmpeg not found"

Asegúrate de tener FFmpeg instalado y en el PATH del sistema.

### La descarga es muy lenta

- Intenta con un bitrate menor (128 kbps)
- Verifica tu conexión a internet
- Algunos videos pueden estar geobloqueados

### Error: "Invalid URL"

- Verifica que la URL sea correcta
- Asegúrate que el video esté disponible en tu país
- Intenta con https://youtu.be/[ID_VIDEO]

## 📝 Licencia

Este proyecto está bajo licencia MIT. Ver `LICENSE` para más detalles.

## 🙏 Créditos

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - Descargador de videos
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) - Interfaz moderna
- [FFmpeg](https://ffmpeg.org) - Procesamiento de audio

## 💡 Consejos de Uso

- **Organiza tus descargas**: Crea subcarpetas por artista o género
- **Verifica metadatos**: Los metadatos se descarga automáticamente
- **Usa MP3 320kbps**: Para la mejor calidad de audio sin perder demasiado espacio
- **Actualiza yt-dlp**: Hazlo regularmente para compatibilidad con nuevas URLs

## 📧 Contacto y Soporte

Si encuentras problemas o tienes sugerencias, por favor abre un issue en el repositorio.

---

**Hecho con ❤️ para los amantes de la música** 🎵
