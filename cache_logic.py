from datetime import datetime
import db_utils
import api_utils

class CacheManager:
    def __init__(self, api_key):
        self.api_key = api_key


    def get_report(self, agency_id, agency_name, report_name, report_date):
        """
        Retrieve a report using caching.
        Entire logic written in a single method,
        matching professor's procedural style from MovieDatabase.
        """

        try:
            # ============================================================
            # Lookup cache entry
            # ============================================================
            entry = db_utils.lookup_cache_entry(agency_id, report_name, report_date)

            if entry is None:
                print("\nCache MISS: No entry found for this agency/report/date.")
                
                # Build URL and request fresh data
                date_str = report_date  
                url = api_utils.build_api_url(agency_name, report_name, date_str, self.api_key)

                print(f"Requesting data from API:\n{url}")
                data = api_utils.make_api_request(url, self.api_key)

                if data is None:
                    print("API request failed. Cannot complete operation.")
                    return None

                # Save JSON file
                filename = f"cache_{agency_name}_{report_name}_{report_date}.json"
                saved = api_utils.save_json_to_file(data, filename)

                if not saved:
                    print("Error saving JSON file.")
                    return None

                # Insert into DB
                inserted = db_utils.insert_cache_entry(
                    agency_id,
                    report_name,
                    report_date,
                    filename
                )

                if not inserted:
                    print("Failed to insert cache entry into database.")
                    return None

                print("Cache MISS handled successfully. Returning fresh data.")
                return data

            # ============================================================
            # Cache HIT or STALE
            # ============================================================
            print("\nCache entry found. Checking freshness...")

            request_id, filename, fetched_at, times_accessed = entry

            # Parse fetched_at timestamp. Need to do calculations in seconds
            fetched_dt = datetime.fromisoformat(fetched_at)
            age_seconds = (datetime.now() - fetched_dt).total_seconds()

            is_stale = age_seconds > 7 * 24 * 60 * 60

            if is_stale:
                print("Cache entry is STALE. Refreshing...")

                url = api_utils.build_api_url(agency_name, report_name, report_date, self.api_key)

                data = api_utils.make_api_request(url, self.api_key)
                if data is None:
                    print("API request failed for stale refresh.")
                    return None

                # Overwrite JSON file
                saved = api_utils.save_json_to_file(data, filename)
                if not saved:
                    print("Error overwriting JSON file.")
                    return None

                # Update DB entry
                updated = db_utils.update_cache_entry(request_id, filename)
                if not updated:
                    print("Failed to update cache entry in database.")
                    return None

                print("STALE entry refreshed successfully.")
                return data

            # ============================================================
            # Cache HIT
            # ============================================================
            print("Cache HIT: Entry is fresh. Loading JSON file...")

            data = api_utils.load_json_file(filename)
            if data is None:
                print("Error loading cached JSON file.")
                return None

            # Increment times_accessed
            updated = db_utils.increment_times_accessed(request_id)
            if not updated:
                print("Warning: Failed to update access count.")

            print("Returning cached data.")
            return data

        # ================================================================
        # Error Handle
        # ================================================================
        except Exception as e:
            print(f"Unexpected error retrieving report: {e}")
            return None
