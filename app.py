import json
import os
import secrets
import urllib.error
import urllib.request

from flask import Flask, jsonify, request

from settings import require_port, require_setting

app = Flask(__name__)

# MediaMTX handles video. This service only asks MediaMTX which cameras exist
# and hands out the links to watch them.
MEDIAMTX_API = require_setting("MEDIAMTX_API")
# Empty means each caller gets links that use the host it used to reach this service.
STREAM_HOST = os.environ.get("STREAM_HOST", "").strip()
WEBRTC_PORT = require_port("WEBRTC_PORT")
HLS_PORT = require_port("HLS_PORT")
# 0.0.0.0 accepts calls from a client
API_HOST = os.environ.get("API_HOST", "0.0.0.0").strip() or "0.0.0.0"
API_PORT = require_port("API_PORT") if os.environ.get("API_PORT", "").strip() else 5051
API_TOKEN = require_setting("API_TOKEN")
API_TIMEOUT = 3     # seconds to wait for MediaMTX before giving up


class MediaMTXError(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


#
### Formatting functions
#

def display_name(camera_id):
    """
    Turn a MediaMTX path name like front_door into Front Door
    """
    return camera_id.replace("_", " ").replace("-", " ").title()

def viewer_host():
    """
    Address a viewer's device uses to reach MediaMTX.

    A set STREAM_HOST is used as-is. Otherwise the host is taken from the
    request, so a call to 192.168.1.20 gets links on 192.168.1.20 and a call
    to 127.0.0.1 still gets links that work on this computer.
    """
    if STREAM_HOST:
        return STREAM_HOST
    return request.host.split(":")[0]

def to_camera(path):
    """
    Convert one MediaMTX path into the camera JSON this service returns
    """
    camera_id = path["name"]
    host = viewer_host()
    return {
        "id": camera_id,
        "name": display_name(camera_id),
        # newer MediaMTX versions say "online", older ones say "ready"
        "online": bool(path.get("online", path.get("ready", False))),
        "webrtc_url": f"http://{host}:{WEBRTC_PORT}/{camera_id}/",
        "hls_url": f"http://{host}:{HLS_PORT}/{camera_id}/index.m3u8",
    }

def media_error(error):
    """
    Refused connection means MediaMTX is not running.
    Timeout means it did not answer.
    Anything else means it answered in a way this service could not use.
    """
    if isinstance(error, (ValueError, urllib.error.HTTPError)):
        return MediaMTXError("Video server returned an unexpected response", 502)
    reason = getattr(error, "reason", error)
    if isinstance(reason, TimeoutError):
        return MediaMTXError("Video server did not respond in time", 503)
    return MediaMTXError("Video server is not running", 503)


#
### Fetching functions
#

def list_cameras():
    """
    Ask MediaMTX for configured paths, raise an error if it is not running
    """
    try:
        with urllib.request.urlopen(f"{MEDIAMTX_API}/v3/paths/list", timeout=API_TIMEOUT) as response:
            data = json.load(response)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as error:
        raise media_error(error) from error
    cameras = [to_camera(path) for path in data.get("items", [])]
    return sorted(cameras, key=lambda camera: camera["name"])

def presented_token():
    """
    Authorization token from a Bearer header or empty string.
    """
    header = request.headers.get("Authorization", "")
    prefix = "Bearer "
    if header.startswith(prefix):
        return header[len(prefix):].strip()
    return ""

def camera_list_or_error():
    try:
        return list_cameras(), None
    except MediaMTXError as error:
        return None, (jsonify({"error": str(error)}), error.status)


#
### API endpoints
#

@app.before_request
def require_api_token():
    """
    The camera list is available only to a caller that knows API_TOKEN.
    /health stays open
    """
    if not request.path.startswith("/api/"):
        return None
    provided = presented_token()
    if not provided or not secrets.compare_digest(provided, API_TOKEN):
        return jsonify({"error": "Unauthorized"}), 401
    return None

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "remote-view-microservice"}), 200

@app.get("/api/cameras")
def cameras():
    found, error = camera_list_or_error()
    if error is not None:
        return error
    return jsonify(found), 200

@app.get("/api/cameras/<camera_id>")
def camera(camera_id):
    found, error = camera_list_or_error()
    if error is not None:
        return error
    for one in found:
        if one["id"] == camera_id:
            return jsonify(one), 200
    return jsonify({"error": f"Unknown camera: {camera_id}"}), 404

if __name__ == "__main__":
    app.run(host=API_HOST, port=API_PORT, debug=False)
