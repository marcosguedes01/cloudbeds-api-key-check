/*
Check whether a Cloudbeds API key can connect to the PMS API.

    node check_api_key.js <API_KEY> [PROPERTY_ID]

Sends a single read-only request (GET getHotels) and prints the result.
PROPERTY_ID is added to the URL as ?propertyID=. It is needed when the login has access to more than one
property, otherwise the request may be rejected even though the key is valid.
Node.js 18+, no dependencies. The full API key is never printed.
Exit code: 0 = connected, 1 = failed, 2 = wrong usage.
*/
"use strict";

const URL_TO_CHECK = "https://api.cloudbeds.com/api/v1.2/getHotels?pageNumber=1&pageSize=20";
const TIMEOUT_MS = 30000;
const USAGE = `Check whether a Cloudbeds API key can connect to the PMS API.

    node check_api_key.js <API_KEY> [PROPERTY_ID]`;

function fail(reason, status, requestId) {
  console.log("\nFAILED");
  if (status !== undefined) console.log(`  HTTP status : ${status}`);
  console.log(`  Error       : ${reason}`);
  if (requestId) console.log(`  x-request-id: ${requestId}`);
  return 1;
}

async function main(args) {
  if (args.length < 1 || args.length > 2 || args[0] === "-h" || args[0] === "--help") {
    console.log(USAGE);
    return 2;
  }
  const apiKey = args[0].trim();
  if (!/^[\x21-\x7e]+$/.test(apiKey)) {
    console.log("The API key is empty or has spaces/unsupported characters. Please copy it again.");
    return 2;
  }

  const propertyId = args.length === 2 ? args[1].trim() : null;
  if (propertyId !== null && !/^\d+$/.test(propertyId)) {
    console.log("The property ID must contain digits only.");
    return 2;
  }
  const url = propertyId ? `${URL_TO_CHECK}&propertyID=${propertyId}` : URL_TO_CHECK;

  const maskedKey = apiKey.length > 8 ? `****${apiKey.slice(-4)}` : "****";
  console.log(`Time (UTC) : ${new Date().toISOString().slice(0, 19).replace("T", " ")}`);
  console.log(`Request    : GET ${url}`);
  console.log(`Header     : x-api-key: ${maskedKey}`);

  let response;
  let text;
  try {
    response = await fetch(url, {
      headers: {
        "x-api-key": apiKey,
        "Accept": "application/json",
        "User-Agent": "cloudbeds-api-key-check/1.0",
      },
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    text = await response.text();
  } catch (error) { // DNS, TLS, refused connection, timeout
    return fail(`could not reach the API: ${error.cause?.message || error.message}`);
  }

  const requestId = response.headers.get("x-request-id");
  let body = null;
  try {
    body = JSON.parse(text);
  } catch {
    // handled below
  }
  if (body === null || typeof body !== "object" || Array.isArray(body)) {
    return fail(`response is not a JSON object: ${JSON.stringify(text.slice(0, 200))}`, response.status, requestId);
  }
  if (response.status !== 200 || body.success !== true) {
    const reason = body.message || body.detail || "no error message in the response";
    const code = fail(reason, response.status, requestId);
    if (!propertyId && String(reason).includes("does not have access")) {
      console.log("\nHINT: If your login has access to more than one property, pass the property ID as the second argument.");
    }
    return code;
  }

  const properties = Array.isArray(body.data) ? body.data : [];
  console.log("\nSUCCESS");
  console.log(`  HTTP status : ${response.status}`);
  console.log(`  Properties  : ${properties.length}`);
  for (const item of properties) {
    console.log(`    - propertyID ${item.propertyID}: ${item.propertyName}`);
  }
  if (requestId) console.log(`  x-request-id: ${requestId}`);
  if (properties.length !== 1) {
    console.log("\nWARNING: our integration expects the API key to see exactly 1 property.");
  }
  return 0;
}

main(process.argv.slice(2)).then((code) => {
  process.exitCode = code;
});
