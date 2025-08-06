#!/usr/bin/env python3
import json
import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Set target array address
target = "10.21.204.131"

# Get latest available API version (exclude "dev" and "2.x")
api_versions_url = f"https://{target}/api/api_version"
api_versions_resp = requests.get(api_versions_url, verify=False)
api_versions = api_versions_resp.json().get("version", [])
numeric_versions = [v for v in api_versions if v.startswith("2.") and v != "2.x" and not v.startswith("dev")]
if numeric_versions:
    latest_api_version = sorted(numeric_versions, key=lambda x: [int(i) for i in x.split('.')], reverse=True)[0]
else:
    latest_api_version = "2.45"
print(f"Using API version: {latest_api_version}")

# Authenticate and get x-auth-token
session = requests.Session()
login_url = f'https://{target}/api/{latest_api_version}/login'
session.headers.update({
    "api-token": "366a220f-c563-f660-54d0-a48532628005"
})

response = session.post(login_url, verify=False)
x_auth_token = response.headers.get("x-auth-token")
if x_auth_token:
    session.headers.update({"x-auth-token": x_auth_token})
else:
    print("Error: x-auth-token not found in response headers.")

# Get fleet info
fleets_url = f'https://{target}/api/{latest_api_version}/fleets'
fleets_response = session.get(fleets_url, verify=False)
fleets_json = fleets_response.json()
fleet_name = fleets_json['items'][0]['name']

# Get fleet members
members_url = f"https://{target}/api/{latest_api_version}/fleets/members?fleet_name={fleet_name}"
fleets_response_members = session.get(members_url, verify=False)
VAR1 = fleets_response_members.json()
VAR_RESULTS = [item['member']['name'] for item in VAR1['items']]

# Enumerate all volumes in the fleet with pagination
print("\nEnumerating all volumes in the fleet:")
limit = 10 # Adjust as needed
continuation_token = None
all_volumes = []
volumes_base_url = f"https://{target}/api/{latest_api_version}/volumes?context_names={','.join(VAR_RESULTS)}"

while True:
    params = {'limit': limit}
    if continuation_token:
        params['continuation_token'] = continuation_token
    volumes_response = session.get(volumes_base_url, params=params, verify=False)
    volumes_json = volumes_response.json()
    all_volumes.extend(volumes_json.get('items', []))
    continuation_token = volumes_response.headers.get('x-next-token')
    if not continuation_token:
        break

print(f"Total volumes found: {len(all_volumes)}")
print(json.dumps(all_volumes, indent=2))

# Enumerate all hosts in the fleet with pagination
print("\nEnumerating all hosts in the fleet:")
limit = 10 # Adjust as needed
continuation_token = None
all_hosts = []
hosts_base_url = f"https://{target}/api/{latest_api_version}/hosts?context_names={','.join(VAR_RESULTS)}"

while True:
    params = {'limit': limit}
    if continuation_token:
        params['continuation_token'] = continuation_token
    hosts_response = session.get(hosts_base_url, params=params, verify=False)
    hosts_json = hosts_response.json()
    all_hosts.extend(hosts_json.get('items', []))
    continuation_token = hosts_response.headers.get('x-next-token')
    if not continuation_token:
        break

print(f"Total hosts found: {len(all_hosts)}")
print(json.dumps(all_hosts, indent=2))

# Select a member array (not the target)
member_array = next((name for name in VAR_RESULTS if name != target), None)
if not member_array:
    print("No other member array found in the fleet.")
    exit(1)
print(f"Selected member array for operations: {member_array}")

# Create a new host on the member array
host_name = "host01"
host_iqn = "iqn.2025-08.com.fleetdemo:host01"
host_payload = {
    "name": host_name,
    "iqn": [host_iqn],
    "context": {
        "name": member_array
    }
}
hosts_url = f"https://{target}/api/{latest_api_version}/hosts"
host_resp = session.post(hosts_url, json=host_payload, verify=False)
print(f"Host creation response: {host_resp.json()}")

# Create a new volume on the member array
volume_name = "APIDemo-vol1"
volume_payload = {
    "name": volume_name,
    "size": 10737418240,  # 10 GiB in bytes
    "context": {
        "name": member_array
    }
}
volumes_url = f"https://{target}/api/{latest_api_version}/volumes"
volume_resp = session.post(volumes_url, json=volume_payload, verify=False)
print(f"Volume creation response: {volume_resp.json()}")

# Connect the volume to the host
connect_payload = {
    "volume": {
        "name": volume_name,
        "context": {
            "name": member_array
        }
    },
    "host": {
        "name": host_name,
        "context": {
            "name": member_array
        }
    }
}
connections_url = f"https://{target}/api/{latest_api_version}/host-volume-connections"
connect_resp = session.post(connections_url, json=connect_payload, verify=False)
print(f"Connection response: {connect_resp.json()}")
