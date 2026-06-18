import requests
from requests.auth import HTTPBasicAuth
import os

ASSETS_API_URL = "https://api.atlassian.com/jsm/assets"

# Jira Cloud details
JIRA_URL = os.getenv("JIRA_URL", "https://gotofoods-sandbox-326.atlassian.net")
EMAIL = os.getenv("JIRA_EMAIL", "con_rsuresh01@gotofoods.com")
API_TOKEN = os.getenv("JIRA_API_TOKEN")

# Assets Workspace ID
WORKSPACE_ID = os.getenv("JIRA_WORKSPACE_ID", "5cc69db2-65dc-415e-b82b-de5a0feefb36")
OBJECT_TYPE_ID = os.getenv("JIRA_OBJECT_TYPE_ID", "37")
AQL_QUERY = os.getenv("JIRA_AQL_QUERY", f"objectTypeId = {OBJECT_TYPE_ID}")
PAGE_SIZE = int(os.getenv("JIRA_PAGE_SIZE", "1000"))
MAX_OBJECTS = int(os.getenv("JIRA_MAX_OBJECTS", "0"))
OUTPUT_FILE = os.getenv("JIRA_OUTPUT_FILE", "assets_results.txt")

# Authentication
if not API_TOKEN:
    raise SystemExit("Set JIRA_API_TOKEN before running this script.")

auth = HTTPBasicAuth(EMAIL, API_TOKEN)

headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}

def get_attribute_names():
    url = f"{ASSETS_API_URL}/workspace/{WORKSPACE_ID}/v1/objecttype/{OBJECT_TYPE_ID}/attributes"
    response = requests.get(url, headers=headers, auth=auth)
    response.raise_for_status()

    return {
        str(attribute.get("id")): attribute.get("name")
        for attribute in response.json()
        if attribute.get("id") and attribute.get("name")
    }


def get_objects():
    url = f"{ASSETS_API_URL}/workspace/{WORKSPACE_ID}/v1/object/aql"
    start_at = 0
    fetched = 0

    while True:
        params = {
            "startAt": start_at,
            "maxResults": PAGE_SIZE,
        }
        payload = {"qlQuery": AQL_QUERY}

        response = requests.post(url, params=params, headers=headers, auth=auth, json=payload)
        response.raise_for_status()

        data = response.json()
        values = data.get("values", [])

        for obj in values:
            yield obj
            fetched += 1

            if MAX_OBJECTS and fetched >= MAX_OBJECTS:
                return

        if not values or data.get("isLast") or data.get("last"):
            break

        start_at = data.get("startAt", start_at) + len(values)


def get_attribute_values(attribute):
    values = []

    for value in attribute.get("objectAttributeValues", []):
        if "value" in value:
            values.append(str(value["value"]))
        elif "displayValue" in value:
            values.append(str(value["displayValue"]))

    return ", ".join(values)


def get_attribute_name(attribute, attribute_names):
    attribute_id = str(attribute.get("objectTypeAttributeId") or attribute.get("id"))

    return (
        attribute_names.get(attribute_id)
        or attribute.get("objectTypeAttribute", {}).get("name")
        or attribute_id
        or "Unknown attribute"
    )


def write_text_file(objects, attribute_names):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as text_file:
        text_file.write(f"Objects Fetched: {len(objects)}\n")
        text_file.write(f"AQL Query: {AQL_QUERY}\n")

        for obj in objects:
            text_file.write("\n----------------------\n")
            text_file.write(f"Object ID: {obj.get('id')}\n")
            text_file.write(f"Label: {obj.get('label')}\n")
            text_file.write(f"Object Key: {obj.get('objectKey')}\n")

            for attribute in obj.get("attributes", []):
                attr_name = get_attribute_name(attribute, attribute_names)
                text_file.write(f"{attr_name}: {get_attribute_values(attribute)}\n")


try:
    attribute_names = get_attribute_names()
    objects = list(get_objects())

    write_text_file(objects, attribute_names)

    print(f"Status Code: 200")
    print(f"Objects Fetched: {len(objects)}")
    print(f"Text File: {OUTPUT_FILE}")

    for obj in objects[:10]:
        print("\n----------------------")
        print(f"Object ID: {obj.get('id')}")
        print(f"Label: {obj.get('label')}")

        for attribute in obj.get("attributes", []):
            attr_name = get_attribute_name(attribute, attribute_names)

            print(f"{attr_name}: {get_attribute_values(attribute)}")

    if len(objects) > 10:
        print(f"\nOnly showing first 10 objects in the console. Full results are in {OUTPUT_FILE}.")
except requests.HTTPError as error:
    response = error.response
    print(f"Status Code: {response.status_code}")
    print(response.text)
