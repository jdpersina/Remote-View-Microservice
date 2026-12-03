### Note: This file was adapted directly from teammate Jacob's Weather Service test file

"""Small integration demo: request each remote view operation and print its JSON response."""
import sys
import requests

BASE_URL = "http://127.0.0.1:5051"


def call_service(label, path, params):
    print(f"\n--- {label} ---")
    try:
        response = requests.get(
            f"{BASE_URL}{path}", params=params, timeout=30
        )
        print("Request:", response.url)
        print("HTTP status:", response.status_code)
        print("Response JSON:", response.json())
        response.raise_for_status()
        return True
    except (requests.RequestException, ValueError) as error:
        print("Request failed:", error)
        return False


if __name__ == "__main__":
    results = [
        call_service(
            "Health check",
            "/health",
            {},
        ),
        call_service(
            "All cameras",
            "/api/cameras",
            {},
        ),
        call_service(
            "One camera",
            "/api/cameras/test_camera",
            {},
        ),
    ]
    sys.exit(0 if all(results) else 1)
