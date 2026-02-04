import requests
import json
import os

# ================================================================
# Configuration
# ================================================================
CACHE_FOLDER = "cache_files"

def build_api_url(agency_name, report_name, date_str, api_key):

    base = "https://api.gsa.gov/analytics/dap"
    version = "v2"

    url = (
        f"{base}/{version}/agencies/{agency_name}/reports/{report_name}/data"
        f"?date={date_str}&api_key={api_key}"
    )
    return url


def make_api_request(url, api_key):

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        # Parse JSON
        data = response.json()
        print("API Connection Successful!")

        return data

    except requests.RequestException as e:
        print(f"❌ API request failed: {e}")
        return None
    except json.JSONDecodeError:
        print("❌ API returned invalid JSON.")
        return None


# ================================================================
# Save JSON to a file
# ================================================================
def save_json_to_file(data, filename, pretty=True):

    try:
        # Check if cache_files folder exists, create if not
        if not os.path.exists(CACHE_FOLDER):
            os.makedirs(CACHE_FOLDER)
            print(f"Created {CACHE_FOLDER} directory")
        
        # Save to cache_files folder
        filepath = os.path.join(CACHE_FOLDER, filename)
        
        with open(filepath, "w", encoding='utf-8') as file:
            if pretty:
                json.dump(data, file, indent=2, ensure_ascii=False)
            else:
                json.dump(data, file, ensure_ascii=False)
        print(f"JSON data saved to {filepath}")
        return True

    except Exception as e:
        print(f"Error saving JSON file: {e}")
        return False


# ================================================================
# Load cached JSON file
# ================================================================
def load_json_file(filename):
    """
    Load and parse a JSON file 
    """
    try:
        # Load from cache_files folder
        filepath = os.path.join(CACHE_FOLDER, filename)
        
        with open(filepath, "r", encoding="utf-8") as file:
            data = json.load(file)
            print(f"Successfully loaded JSON from {filepath}")
            return data
    except FileNotFoundError:
        print(f"File {filepath} not found")
        return None
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None
