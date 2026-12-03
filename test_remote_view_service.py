### Note: This file was adapted directly from teammate Jacob's Weather Service test file

"""Call the running service and check each response, including test_camera."""
import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()

API_PORT = os.environ.get("API_PORT", "5051").strip() or "5051"
API_TOKEN = os.environ.get("API_TOKEN", "").strip()
STREAM_HOST = os.environ.get("STREAM_HOST", "").strip()
BASE_URL = f"http://127.0.0.1:{API_PORT}"
EXPECTED_LINK_HOST = STREAM_HOST or "127.0.0.1"


def call_service(label, path, expected_status):
    print(f"\n--- {label} ---")
    headers = {"Authorization": f"Bearer {API_TOKEN}"}
    try:
        response = requests.get(f"{BASE_URL}{path}", headers=headers, timeout=30)
    except requests.RequestException as error:
        print("Request failed:", error)
        return False
    print("Request:", response.url)
    print("HTTP status:", response.status_code)
    try:
        body = response.json()
    except ValueError as error:
        print("Response was not JSON:", error)
        return False
    print("Response JSON:", body)
    if response.status_code != expected_status:
        print(f"Expected HTTP {expected_status}")
        return False
    return body


if __name__ == "__main__":
    if not API_TOKEN:
        print("Missing API_TOKEN. Set it in .env.")
        sys.exit(1)

    health = call_service("Health check", "/health", 200)
    cameras = call_service("All cameras", "/api/cameras", 200)
    one = call_service("Test camera", "/api/cameras/test_camera", 200)
    missing = call_service("Missing camera", "/api/cameras/not_a_camera", 404)

    links_ok = True
    if isinstance(cameras, list):
        for camera in cameras:
            for field in ("webrtc_url", "hls_url"):
                if f"://{EXPECTED_LINK_HOST}:" not in camera.get(field, ""):
                    print(f"{field} for {camera.get('id')} does not use {EXPECTED_LINK_HOST}")
                    links_ok = False
    else:
        links_ok = False

    test_camera_ok = isinstance(one, dict) and one.get("id") == "test_camera"
    if not test_camera_ok:
        print("The test camera was not returned.")

    ok = all((health, cameras, one, missing, links_ok, test_camera_ok))
    sys.exit(0 if ok else 1)
