### NOTE: Claude Code was used to generate this startup script. ###
### Prompt: Write a bash script that starts MediaMTX for this project. Export required 
###     variables from .env and start ./mediamtx mediamtx.yml. Reject any MTX_PATHS_<ID>_SOURCE, 
###     where <ID> contains an underscore or is not one word, print an error message when this is detected. 


#!/bin/bash
# This script loads camera addresses from .env, then starts MediaMTX.
cd "$(dirname "$0")"
if [ -f .env ]; then
    # MediaMTX treats an underscore in MTX_PATHS_<ID>_SOURCE as the end of the id.
    while IFS= read -r line || [ -n "$line" ]; do
        case "$line" in
            \#*|"") continue ;;
        esac
        key="${line%%=*}"
        case "$key" in
            MTX_PATHS_*_SOURCE) ;;
            *) continue ;;
        esac
        id="${key#MTX_PATHS_}"
        id="${id%_SOURCE}"
        case "$id" in
            *_*|"")
                echo "$key is not a usable camera id. The id cannot contain an underscore. Use a name like MTX_PATHS_FRONTDOOR_SOURCE." >&2
                exit 1
                ;;
        esac
    done < .env
    set -a
    source .env
    set +a
fi
# When watch links are pinned to one address, tell WebRTC clients that
# address too. Otherwise MediaMTX advertises this computer's own interface IPs.
if [ -n "${STREAM_HOST}" ] && [ -z "${MTX_WEBRTCADDITIONALHOSTS}" ]; then
    export MTX_WEBRTCADDITIONALHOSTS="$STREAM_HOST"
fi
exec ./mediamtx mediamtx.yml
