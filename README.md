# Remote View Microservice

A Flask service that lists your IP cameras and returns the links to watch each one live.

The video itself is handled by [MediaMTX](https://github.com/bluenviron/mediamtx), a free media server. MediaMTX connects to each camera's RTSP stream and repackages it as WebRTC and HLS, which browsers on most internet enabled devices can play. This service never touches the video. It asks MediaMTX which cameras exist and whether they are online, then hands out the stream links.

```
camera (RTSP) --> MediaMTX --> WebRTC / HLS --> browser on an internet-enabled device
                     ^
                     | camera list + online status
              this microservice <-- Main Program
```

## Setup

Requires Python 3.10 or newer.

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows, in Command Prompt or PowerShell:

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Download MediaMTX for your computer from the [MediaMTX releases page](https://github.com/bluenviron/mediamtx/releases). Unzip it and move the program into this folder: `mediamtx` on macOS or Linux, `mediamtx.exe` on Windows. It is listed in `.gitignore`, so it will not be committed.

### ffmpeg

`test_camera` runs ffmpeg to draw a test pattern. ffmpeg is a separate program, not a Python package, so it is not in `requirements.txt`. After installing it, open a new terminal so the command is found.

macOS, with [Homebrew](https://brew.sh):

```bash
brew install ffmpeg
```

Windows:

```bat
winget install Gyan.FFmpeg
```

If `winget` is not available, download a Windows build from [ffmpeg.org](https://ffmpeg.org/download.html) and add its `bin` folder to your PATH.

## Configuration

Settings live in `.env`, which git ignores. Copy the example once and edit that copy:

macOS or Linux:

```bash
cp .env.example .env
```

Windows:

```bat
copy .env.example .env
```

`python app.py` reads this file for the service. `./run_mediamtx.sh` reads it for camera addresses and, when `STREAM_HOST` is set, also passes that address to MediaMTX for WebRTC. `mediamtx.yml` only turns on MediaMTX's control API and adds `test_camera`. Every port not listed there stays at MediaMTX's default.

### Service

| Variable | Default | What to set |
|---|---|---|
| `MEDIAMTX_API` | `http://127.0.0.1:9997` | Where this service asks MediaMTX for the camera list. Leave it on localhost. MediaMTX allows that API only from this computer, so a client never calls port `9997`. Change it only if you also change MediaMTX's `apiAddress`. |
| `API_HOST` | `0.0.0.0` | Address this service binds to. `0.0.0.0` accepts a client on another computer. `127.0.0.1` accepts this computer only. |
| `API_PORT` | `5051` | Port this service listens on. |
| `API_TOKEN` | none, and the service will not start without one | Secret callers send as `Authorization: Bearer <token>`. This is required for `/api/cameras`. `/health` does not use it. The watch links themselves are still served by MediaMTX to anyone who can reach them. |
| `STREAM_HOST` | empty | Host written into `webrtc_url` and `hls_url`. Empty uses the host the caller used. A value forces that host for every caller. |
| `WEBRTC_PORT` | `8889` | Port written into `webrtc_url`. This is MediaMTX's default. Change it only together with MediaMTX's `webrtcAddress`. |
| `HLS_PORT` | `8888` | Port written into `hls_url`. This is MediaMTX's default. Change it only together with MediaMTX's `hlsAddress`. |

`STREAM_HOST` depends on who fetches the links and who opens them:

| Caller | Viewer | `STREAM_HOST` | Address the caller uses |
|---|---|---|---|
| This computer | This computer | empty | `http://127.0.0.1:5051` |
| A client on another computer | That same client | empty | `http://<this-computer's-LAN-address>:5051` |
| A program on this computer | A client | This computer's LAN address, such as `192.168.1.20` | `http://127.0.0.1:5051` |
| Either of the above, away from home | A device on Tailscale | Empty if that device calls this computer's Tailscale address itself. Set the Tailscale address if a program on this computer fetches the links. | The Tailscale address, or `127.0.0.1` when a local program fetches the links |

With `STREAM_HOST` empty, a call to `192.168.1.20` returns links on `192.168.1.20`, and a call to `127.0.0.1` returns links on `127.0.0.1`. With `STREAM_HOST` set, every response uses that host, which is what you want when this computer fetches the list and a client opens the links. Restart MediaMTX after changing `STREAM_HOST`. The run script tells WebRTC to advertise it. Away from home, Tailscale carries the video between your devices, and no ports are opened on the router.

### Ports a viewer must reach

| Port | Protocol | When it is needed |
|---|---|---|
| `5051` | TCP | Calling this service. This is `API_PORT`. |
| `8889` | TCP | Opening `webrtc_url`, the player page. This is `WEBRTC_PORT`. |
| `8189` | UDP | The WebRTC video after that page loads. It is not written into the URL and it is not a `.env` setting. MediaMTX's default is `8189`. |
| `8888` | TCP | Opening `hls_url`. This is `HLS_PORT`. |
| `9997` | TCP | This computer only. This service calls MediaMTX here. |

On a home network MediaMTX already listens on `8888`, `8889`, and `8189` on every interface and tells the viewer this computer's own addresses. macOS or Windows Defender may ask to allow incoming connections for Python and MediaMTX the first time another device connects.

`MTX_WEBRTCADDITIONALHOSTS` is optional. Set it when WebRTC should advertise a different address than `STREAM_HOST`. When it is unset and `STREAM_HOST` is set, `./run_mediamtx.sh` uses `STREAM_HOST`.

The service stops at startup when `MEDIAMTX_API`, `WEBRTC_PORT`, `HLS_PORT`, or `API_TOKEN` is missing, and when a port is not a whole number from 1 to 65535.

### Cameras

There is no real camera configured. `test_camera` in `mediamtx.yml` is the camera to use. When a viewer opens it, MediaMTX runs ffmpeg and publishes a moving test pattern. Install ffmpeg first, using the steps in [Setup](#setup).

Add a real camera later with one line in `.env`. The address includes the camera password, so it stays in that file:

```bash
MTX_PATHS_FRONTDOOR_SOURCE="rtsp://USERNAME:PASSWORD@192.168.1.50:554/stream1"
```

MediaMTX reads each `MTX_PATHS_<ID>_SOURCE` line and adds a camera whose id is `<ID>` in lowercase (`frontdoor` here). The id must be **one word with no underscores**, because MediaMTX treats an underscore as the end of the id. `./run_mediamtx.sh` refuses to start when an id contains one. Your camera's RTSP address is usually in its app or manual.

## Running

Start MediaMTX first, then the service, in two terminals.

macOS, Linux, or Windows Git Bash:

```bash
./run_mediamtx.sh
```

Windows Command Prompt, from this folder. Git for Windows supplies the `bash` program this script needs:

```bat
bash run_mediamtx.sh
```

The script loads your cameras from `.env` and starts MediaMTX with `mediamtx.yml`.

Then start the service:

```bash
python app.py
```

With the defaults, the service listens on port `5051` on every network interface. This computer calls `http://127.0.0.1:5051`. A client on another computer calls `http://<this-computer's-address>:5051`. `API_HOST` and `API_PORT` change that.

### Testing without a camera

Start MediaMTX and this service, then open `http://127.0.0.1:8889/test_camera/` in a browser. MediaMTX starts the test pattern when that page connects. From another device, open the `webrtc_url` returned by the API instead of `127.0.0.1`.

Camera requests need the token from `.env`:

```bash
curl -H "Authorization: Bearer <token>" http://127.0.0.1:5051/api/cameras
```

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

`GET /api/cameras/<id>` returns one camera in the same format. The host in both URLs follows the rules in [Configuration](#configuration): this example is what a call to `127.0.0.1` returns when `STREAM_HOST` is empty.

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
| 401 | The request calls `/api/` without `API_TOKEN`, or the token is wrong |
| 404 | No camera has that id |
| 502 | MediaMTX answered, but not with a camera list this service could read |
| 503 | MediaMTX is not running, or it did not respond in time |

## Test script

With MediaMTX and the service running, `test_remote_view_service.py` calls `/health`, `/api/cameras`, `/api/cameras/test_camera`, and a missing camera id. It reads `API_TOKEN` and `API_PORT` from `.env`, checks that a local call gets watch links on `127.0.0.1` unless `STREAM_HOST` is set, and exits with a non-zero status if a request is not what it should be.

```bash
python test_remote_view_service.py
```
