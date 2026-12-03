import json
import os
import urllib.error
import urllib.request

from dotenv import load_dotenv
from flask import Flask, jsonify

load_dotenv()

app = Flask(__name__)

# MediaMTX dhandles video. This service only asks MediaMTX which cameras exist and hands 
# out the links to watch them.
MEDIAMTX_API = os.environ["MEDIAMTX_API"]
STREAM_HOST = os.environ["STREAM_HOST"]
WEBRTC_PORT = int(os.environ["WEBRTC_PORT"])
HLS_PORT = int(os.environ["HLS_PORT"])
API_TIMEOUT = 3     # seconds to wait for MediaMTX before giving up


class MediaMTXUnavailable(Exception):
    pass


#
### Formatting functions
#

def display_name(camera_id):
    """
    Turn a MediaMTX path name like front_door into Front Door
    """
    return camera_id.replace("_", " ").replace("-", " ").title()

def to_camera(path):
    """
    Convert one MediaMTX path into the camera JSON this service returns
    """
    camera_id = path["name"]
    return {
        "id": camera_id,
        "name": display_name(camera_id),
        # newer MediaMTX versions say "online", older ones say "ready"
        "online": bool(path.get("online", path.get("ready", False))),
        "webrtc_url": f"http://{STREAM_HOST}:{WEBRTC_PORT}/{camera_id}/",
        "hls_url": f"http://{STREAM_HOST}:{HLS_PORT}/{camera_id}/index.m3u8",
    }


#
### Fetching functions
#

def list_cameras():
    """
    Ask MediaMTX for configured paths, raises an error if it is not running
    """
    try:
        with urllib.request.urlopen(f"{MEDIAMTX_API}/v3/paths/list", timeout=API_TIMEOUT) as response:
            data = json.load(response)
    except (OSError, ValueError) as error:   # connection refused, timeout, bad JSON
        raise MediaMTXUnavailable() from error
    cameras = [to_camera(path) for path in data.get("items", [])]
    return sorted(cameras, key=lambda camera: camera["name"])


#
### API endpoints
#

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "remote-view-microservice"}), 200


@app.get("/api/cameras")
def cameras():
    try:
        return jsonify(list_cameras()), 200
    except MediaMTXUnavailable:
        return jsonify({"error": "Video server is not running"}), 503


@app.get("/api/cameras/<camera_id>")
def camera(camera_id):
    try:
        all_cameras = list_cameras()
    except MediaMTXUnavailable:
        return jsonify({"error": "Video server is not running"}), 503
    for found in all_cameras:
        if found["id"] == camera_id:
            return jsonify(found), 200
    return jsonify({"error": f"Unknown camera: {camera_id}"}), 404


if __name__ == "__main__":
    app.run(debug=False, port=5051)
