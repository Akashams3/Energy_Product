import requests
import json
import time

BASE_URL = "http://localhost:8000/api"

def test_api():
    print("1. Adding appliance from Amazon link...")
    res = requests.post(f"{BASE_URL}/appliances/link", json={"url": "https://amzn.in/d/0gDHU07C", "room": "Bedroom"})
    print("Status:", res.status_code)
    try:
        appliance = res.json()
        print("Scraped Appliance:", json.dumps(appliance, indent=2))
    except:
        print("Response:", res.text)
        return
    
    print("\n2. Setting user preferences...")
    prefs = {
        "monthly_budget": 2000,
        "cost_per_unit": 7.5,
        "preferences_text": "I want to use this new appliance mostly at night, but keep it within budget.",
        "mode": "balanced"
    }
    res = requests.post(f"{BASE_URL}/preferences", json=prefs)
    print("Status:", res.status_code)
    try:
        print("Preferences:", json.dumps(res.json(), indent=2))
    except:
        print("Response:", res.text)
        return

    print("\n3. Generating AI schedule...")
    res = requests.post(f"{BASE_URL}/generate-schedule")
    print("Status:", res.status_code)
    try:
        schedule = res.json()
        print("Schedule:", json.dumps(schedule, indent=2))
    except:
        print("Response:", res.text)

if __name__ == "__main__":
    time.sleep(2)
    test_api()
