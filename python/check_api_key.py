"""Check whether a Cloudbeds API key can connect to the PMS API.

    python check_api_key.py <API_KEY> [PROPERTY_ID]

Sends a single read-only request (GET getHotels) and prints the result.
PROPERTY_ID is added to the URL as ?propertyID=. It is needed when the login has access to more than one
property, otherwise the request may be rejected even though the key is valid.
Python 3.8+, standard library only. The full API key is never printed.
Exit code: 0 = connected, 1 = failed, 2 = wrong usage.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

URL = "https://api.cloudbeds.com/api/v1.2/getHotels"
PARAMS = {"pageNumber": 1, "pageSize": 20}
TIMEOUT_SECONDS = 30


def send_request(url, api_key):
    """Return (HTTP status, x-request-id, raw body), for error statuses too."""
    request = urllib.request.Request(url, headers={
        "x-api-key": api_key,
        "Accept": "application/json",
        "User-Agent": "cloudbeds-api-key-check/1.0",
    })
    try:
        response = urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS)
    except urllib.error.HTTPError as error:
        response = error  # 4xx/5xx still carry headers and a body
    with response:
        return response.getcode(), response.headers.get("x-request-id"), response.read().decode("utf-8", "replace")


def fail(reason, status=None, request_id=None):
    print("\nFAILED")
    if status is not None:
        print(f"  HTTP status : {status}")
    print(f"  Error       : {reason}")
    if request_id:
        print(f"  x-request-id: {request_id}")
    return 1


def main(argv):
    if len(argv) not in (2, 3) or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    api_key = argv[1].strip()
    if not api_key or not all("!" <= char <= "~" for char in api_key):
        print("The API key is empty or has spaces/unsupported characters. Please copy it again.")
        return 2

    property_id = argv[2].strip() if len(argv) == 3 else None
    if property_id is not None and not (property_id.isascii() and property_id.isdigit()):
        print("The property ID must contain digits only.")
        return 2

    params = dict(PARAMS)
    if property_id:
        params["propertyID"] = property_id
    url = f"{URL}?{urllib.parse.urlencode(params)}"
    masked_key = "****" + api_key[-4:] if len(api_key) > 8 else "****"
    print(f"Time (UTC) : {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}")
    print(f"Request    : GET {url}")
    print(f"Header     : x-api-key: {masked_key}")

    try:
        status, request_id, text = send_request(url, api_key)
    except OSError as error:  # DNS, TLS, refused connection, timeout
        return fail(f"could not reach the API: {getattr(error, 'reason', error)}")

    try:
        body = json.loads(text)
    except ValueError:
        body = None
    if not isinstance(body, dict):
        return fail(f"response is not a JSON object: {text[:200]!r}", status, request_id)
    if status != 200 or body.get("success") is not True:
        reason = body.get("message") or body.get("detail") or "no error message in the response"
        code = fail(reason, status, request_id)
        if not property_id and "does not have access" in str(reason):
            print("\nHINT: If your login has access to more than one property, pass the property ID as the second argument.")
        return code

    properties = body.get("data")
    if not isinstance(properties, list):
        properties = []
    print("\nSUCCESS")
    print(f"  HTTP status : {status}")
    print(f"  Properties  : {len(properties)}")
    for item in properties:
        print(f"    - propertyID {item.get('propertyID')}: {item.get('propertyName')}")
    if request_id:
        print(f"  x-request-id: {request_id}")
    if len(properties) != 1:
        print("\nWARNING: our integration expects the API key to see exactly 1 property.")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # property names may not fit the console encoding
    sys.exit(main(sys.argv))
