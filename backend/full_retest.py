import requests
import json
import sys

BASE_URL = "http://localhost:8000/api"

def test_workflow():
    try:
        print("--- 1. Testing Upload ---")
        with open("test_data.csv", "rb") as f:
            r = requests.post(f"{BASE_URL}/upload", files={"file": f})
        r.raise_for_status()
        upload_res = r.json()
        print("Upload Result:", upload_res)
        table_id = upload_res['table_id']

        print("\n--- 2. Testing Anomaly Detection ---")
        r = requests.get(f"{BASE_URL}/tables/{table_id}/anomalies")
        r.raise_for_status()
        anomalies = r.json()['anomalies']
        print(f"Found {len(anomalies)} anomalies.")

        if anomalies:
            target_anomaly = anomalies[0]
            row_id = target_anomaly['row_id']
            print(f"\n--- 3. Testing AI Complete for Row {row_id} ---")
            r = requests.post(f"{BASE_URL}/tables/{table_id}/rows/{row_id}/ai_complete")
            print(f"Status: {r.status_code}")
            if r.status_code != 200:
                print(f"Error Body: {r.text}")
            else:
                try:
                    print("AI Complete Suggestion:", r.json())
                except:
                    print("Could not parse JSON. Raw body:", r.text)

            print(f"\n--- 4. Testing Update Action for Row {row_id} ---")
            update_data = target_anomaly['data'].copy()
            update_data['age'] = 25 # Fix negative age
            r = requests.post(f"{BASE_URL}/tables/{table_id}/rows/{row_id}/action", 
                             json={"action": "update", "new_data": update_data})
            print("Update Result:", r.json())

            print(f"\n--- 5. Testing Delete Action ---")
            # Use another anomaly if possible or just delete this one
            r = requests.post(f"{BASE_URL}/tables/{table_id}/rows/{row_id}/action", 
                             json={"action": "delete"})
            print("Delete Result:", r.json())

        print("\n--- 6. Verifying Final Table State ---")
        r = requests.get(f"{BASE_URL}/tables/{table_id}")
        data = r.json()
        print(f"Total rows remaining: {data['total_rows']}")
        
        print("\n[SUCCESS] FULL BACKEND TEST SUCCESSFUL")

    except Exception as e:
        print(f"\n[FAILURE] TEST FAILED: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    test_workflow()
