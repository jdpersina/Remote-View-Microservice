# Remote View Microservice

A Flask service that lists your IP cameras and returns the links to watch each one live.

The video itself is handled by [MediaMTX](https://github.com/bluenviron/mediamtx), a free media server. MediaMTX connects to each camera's RTSP stream and repackages it as WebRTC and HLS, which browsers on most internet enabled devices can play. This service never touches the video. It asks MediaMTX which cameras exist and whether they are online, then hands out the stream links.

```
camera (RTSP) --> MediaMTX --> WebRTC / HLS --> browser on internet-emabled device
                     ^
                     | camera list + online status
              this microservice <-- Main Program
```

## Setup

Requires Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Download MediaMTX for your computer from the [MediaMTX releases page](https://github.com/bluenviron/mediamtx/releases). Unzip it and move the `mediamtx` program into this folder. It is listed in `.gitignore`, so it will not be committed.

## Adding cameras

Camera addresses include the camera's password, so they go in a `.env` file, which git ignores. Copy the example and fill it in:

```bash
cp .env.example .env
```

The same file holds the MediaMTX settings this service reads. The example uses MediaMTX's defaults: the control API on this computer, and watch links aimed at this computer.

```bash
MEDIAMTX_API="http://127.0.0.1:9997"
STREAM_HOST="127.0.0.1"
WEBRTC_PORT="8889"
HLS_PORT="8888"
```

`MEDIAMTX_API` is where this service asks MediaMTX for the camera list. `STREAM_HOST` is the address written into each watch link. `WEBRTC_PORT` and `HLS_PORT` are the WebRTC and HLS ports in those links.

Add one line per camera:

```bash
MTX_PATHS_FRONTDOOR_SOURCE="rtsp://USERNAME:PASSWORD@192.168.1.50:554/stream1"
```

MediaMTX reads each `MTX_PATHS_<ID>_SOURCE` line and adds a camera whose id is `<ID>` in lowercase (`frontdoor` here). The id must be **one word with no underscores**, because MediaMTX treats an underscore as the end of the id. Your camera's RTSP address is usually in its app or manual.

The `test_camera` in `mediamtx.yml` lets you try everything without a real camera.

## Running

Start MediaMTX first, then the service, in two terminals:

```bash
./run_mediamtx.sh
```

This loads your cameras from `.env` and starts MediaMTX with `mediamtx.yml`.

```bash
python app.py
```

The service listens at `http://127.0.0.1:5051`.

### Testing without a camera

With MediaMTX running, this sends a moving test pattern to `test_camera` (install ffmpeg with `brew install ffmpeg` if needed):

```bash
ffmpeg -re -f lavfi -i testsrc=size=1280x720:rate=30 -c:v libx264 -pix_fmt yuv420p -f rtsp rtsp://127.0.0.1:8554/test_camera
```

Then open `http://127.0.0.1:8889/test_camera/` in a browser to watch it.

## Cameras

`GET /api/cameras` returns every camera, sorted by name:

```json
[
  {
    "id": "test_camera",
    "name": "Test Camera",
    "online": true,
    "webrtc_url": "http://127.0.0.1:8889/test_camera/",
    "hls_url": "http://127.0.0.1:8888/test_camera/index.m3u8"
  }
]
```

`GET /api/cameras/<id>` returns one camera in the same format.

| Field | Description |
|---|---|
| `id` | The camera's id from `.env` (or `mediamtx.yml` for `test_camera`) |
| `name` | `id` made readable (`frontdoor` becomes `Frontdoor`, `test_camera` becomes `Test Camera`) |
| `online` | `true` when MediaMTX is receiving video from the camera |
| `webrtc_url` | A ready-made player page. Use it as an `<iframe>` src for the lowest delay |
| `hls_url` | An HLS stream for a `<video>` tag. Plays natively in Safari, with a few seconds more delay |

## Health

`GET /health` returns:

```json
{"status": "ok", "service": "remote-view-microservice"}
```

## Errors

Errors return `{"error": "..."}`.

| Status | When |
|---|---|
| 404 | No camera has that id |
| 503 | MediaMTX is not running, or its API is turned off |

## Test script

With MediaMTX and the service running, `test_remote_view_service.py` calls `/health`, `/api/cameras`, and `/api/cameras/test_camera`. It prints each request URL, status code, and JSON response, and exits with a non-zero status if a request fails.

```bash
python test_remote_view_service.py
```
