import requests

print("Uploading...")
with open("test_data.csv", "rb") as f:
    resp = requests.post("http://localhost:8000/api/upload", files={"file": f})
data = resp.json()
print("Upload response:", data)
table_id = data.get("table_id")

if table_id:
    print(f"Table ID: {table_id}, fetching anomalies...")
    resp_anomalies = requests.get(f"http://localhost:8000/api/tables/{table_id}/anomalies")
    print("Anomalies:", resp_anomalies.json())
else:
    print("Failed to get table_id")
