# Cloudbeds API key check

A single-file example of how we validate a Cloudbeds API key before using it in our integration.

## What it does

It sends one read-only request and nothing else:

```
GET https://api.cloudbeds.com/api/v1.2/getHotels?pageNumber=1&pageSize=20&propertyID=<PROPERTY_ID>
x-api-key: <API_KEY>
Accept: application/json
```

The key is considered valid when the response is HTTP 200 with `"success": true`. Our integration also expects
the key to see exactly one property.

## Requirements

Python 3.8 or later. No packages to install.

## How to run

Pass the API key and, optionally, the property ID.

Windows:

```
python check_api_key.py <API_KEY> [PROPERTY_ID]
```

macOS / Linux:

```
python3 check_api_key.py <API_KEY> [PROPERTY_ID]
```

### When to pass the property ID

If the Cloudbeds login that created the key has access to more than one property, and those properties are
hosted on different Cloudbeds servers, a request without `propertyID` may be routed to the wrong server and
rejected. The property ID must be in the URL: sending it in a request header does not work.

The key is printed masked (last 4 characters only). Note that a key typed on the command line stays in your
terminal history.

## Output

Successful connection (sample values):

```
Time (UTC) : 2026-01-15 14:00:00
Request    : GET https://api.cloudbeds.com/api/v1.2/getHotels?pageNumber=1&pageSize=20&propertyID=000000
Header     : x-api-key: ****AB12

SUCCESS
  HTTP status : 200
  Properties  : 1
    - propertyID 000000: Sample Hotel
  x-request-id: <request id>
```

Failed connection (a valid key used without the property ID):

```
Time (UTC) : 2026-01-15 14:00:00
Request    : GET https://api.cloudbeds.com/api/v1.2/getHotels?pageNumber=1&pageSize=20
Header     : x-api-key: ****CD34

FAILED
  HTTP status : 200
  Error       : User associated with access_token does not have access to provided (or any) properties
  x-request-id: <request id>

HINT: If your login has access to more than one property, pass the property ID as the second argument.
```

Note that this error comes with HTTP status 200, so checking the status code alone is not enough.

Exit code: `0` connected, `1` failed, `2` wrong usage.
