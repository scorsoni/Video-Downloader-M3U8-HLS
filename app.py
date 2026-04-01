from flask import Flask, render_template, request, jsonify, send_from_directory, abort
from flask_socketio import SocketIO
import subprocess
import threading
import os
import re
import json
import uuid
import urllib.parse as up

app = Flask(__name__)
app.config['SECRET_KEY'] = 'vd-secret-2024'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

DOWNLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads")

if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)


def limpar_url(url):
    if "videohls.php" in url:
        parsed = up.urlparse(url)
        query = up.parse_qs(parsed.query)
        return query.get("d", [url])[0]
    return url


def get_duration(url):
    """Returns total video duration in seconds via ffprobe, or 0 on failure."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-headers", "Referer: https://api.anivideo.net\r\nUser-Agent: Mozilla/5.0",
        url
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        data = json.loads(result.stdout)
        return float(data.get("format", {}).get("duration", 0))
    except Exception:
        return 0


def baixar_ffmpeg(url, output_path, sid, task_id, total_duration):
    cmd = [
        "ffmpeg", "-y",
        "-headers", "Referer: https://api.anivideo.net\r\nUser-Agent: Mozilla/5.0",
        "-i", url,
        "-c", "copy",
        "-loglevel", "error",
        "-progress", "pipe:1",
        output_path
    ]
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        bufsize=1
    )

    for line in process.stdout:
        line = line.strip()
        if not line or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()

        if key == "out_time_ms" and total_duration > 0:
            try:
                out_sec = int(value) / 1_000_000
                percent = min(int(out_sec / total_duration * 100), 99)
                socketio.emit("progress", {"task_id": task_id, "percent": percent}, room=sid)
            except ValueError:
                pass

        elif key == "progress" and value == "end":
            break

    process.wait()
    if process.returncode not in (0, None):
        raise subprocess.CalledProcessError(process.returncode, cmd)


def baixar_ytdlp(url, output_path, sid, task_id):
    cmd = [
        "yt-dlp",
        "--newline",
        "-o", output_path,
        url
    ]
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    for line in process.stdout:
        match = re.search(r"\[download\]\s+([\d.]+)%", line)
        if match:
            percent = min(int(float(match.group(1))), 99)
            socketio.emit("progress", {"task_id": task_id, "percent": percent}, room=sid)

    process.wait()
    if process.returncode != 0:
        raise subprocess.CalledProcessError(process.returncode, cmd)


def proximo_episodio():
    """Retorna o próximo número disponível para episodio_N.mp4."""
    existentes = set()
    for name in os.listdir(DOWNLOAD_FOLDER):
        match = re.match(r"episodio_(\d+)\.mp4$", name)
        if match:
            existentes.add(int(match.group(1)))
    n = 1
    while n in existentes:
        n += 1
    return n


def process_downloads(urls, sid, job_id):
    next_num = proximo_episodio()
    for i, raw_url in enumerate(urls):
        url = limpar_url(raw_url)
        task_id = f"{job_id}_{i}"
        filename = f"episodio_{next_num + i}.mp4"
        output_path = os.path.join(DOWNLOAD_FOLDER, filename)

        socketio.emit("download_start", {
            "task_id": task_id,
            "index": i,
            "filename": filename,
            "url": raw_url
        }, room=sid)

        try:
            duration = get_duration(url)
            baixar_ffmpeg(url, output_path, sid, task_id, duration)
            socketio.emit("download_done", {
                "task_id": task_id,
                "status": "ok (ffmpeg)",
                "filename": filename
            }, room=sid)

        except Exception:
            try:
                baixar_ytdlp(url, output_path, sid, task_id)
                socketio.emit("download_done", {
                    "task_id": task_id,
                    "status": "ok (yt-dlp)",
                    "filename": filename
                }, room=sid)

            except Exception:
                socketio.emit("download_done", {
                    "task_id": task_id,
                    "status": "erro",
                    "filename": None
                }, room=sid)

    socketio.emit("all_done", {"job_id": job_id}, room=sid)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/download", methods=["POST"])
def download():
    data = request.json
    urls = data.get("urls", [])
    sid = data.get("sid", "")
    job_id = uuid.uuid4().hex[:8]

    thread = threading.Thread(target=process_downloads, args=(urls, sid, job_id), daemon=True)
    thread.start()

    return jsonify({"job_id": job_id, "count": len(urls)})


@app.route("/files")
def list_files():
    files = []
    for name in sorted(os.listdir(DOWNLOAD_FOLDER)):
        if name.endswith(".mp4"):
            size = os.path.getsize(os.path.join(DOWNLOAD_FOLDER, name))
            files.append({"name": name, "size": size})
    return jsonify(files)


@app.route("/files/<filename>")
def serve_file(filename):
    safe_name = os.path.basename(filename)
    if not os.path.exists(os.path.join(DOWNLOAD_FOLDER, safe_name)):
        abort(404)
    return send_from_directory(DOWNLOAD_FOLDER, safe_name, as_attachment=True)


if __name__ == "__main__":
    socketio.run(app, debug=True, use_reloader=False, allow_unsafe_werkzeug=True)
