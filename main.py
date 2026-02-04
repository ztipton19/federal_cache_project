import os
from dotenv import load_dotenv
from cache_logic import CacheManager
import db_utils

# Load environment variables from .env file
load_dotenv()

# ---------------------------------------------------------------
# List of valid DAP report names
# ---------------------------------------------------------------
REPORTS = [
    ("download", "Count of download events"),
    ("traffic-source", "Visitors by traffic source"),
    ("device-model", "Visitors by device model"),
    ("domain", "Visitors by domain"),
    ("site", "Visitors by hostname"),
    ("second-level-domain", "Visitors by second-level-domain"),
    ("language", "Visitors by language code"),
    ("os-browser", "Visitors by OS + browser"),
    ("windows-browser", "Visitors by Windows version + browser"),
    ("browser", "Visitors broken down by browser"),
    ("windows-ie", "Windows + Internet Explorer versions (v1.1 only)"),
    ("os", "Visitors for each operating system"),
    ("windows", "Visitors by Windows version"),
    ("ie", "Counts for each Internet Explorer version (v1.1 only)"),
    ("device", "Visitors by device type (desktop/mobile/tablet)")
]


# ---------------------------------------------------------------
# Select a report name
# ---------------------------------------------------------------
def select_report_name():
    print("\nAvailable Report Types:")
    print("------------------------------------")

    for idx, (name, desc) in enumerate(REPORTS, start=1):
        print(f"{idx}. {name}  -  {desc}")

    try:
        choice = int(input("\nSelect a report by number: ").strip())
        if 1 <= choice <= len(REPORTS):
            return REPORTS[choice - 1][0]
        else:
            print("Invalid selection.")
            return None
    except ValueError:
        print("Please enter a valid number.")
        return None


# ---------------------------------------------------------------
# Main program
# ---------------------------------------------------------------
def main():
    print("======================================")
    print("      Federal Analytics Application    ")
    print("======================================")

    # -----------------------------------------------------------
    # API key
    # -----------------------------------------------------------
    API_KEY = os.environ.get("API_KEY")

    # Create the CacheManager
    cache_manager = CacheManager(API_KEY)

    # -----------------------------------------------------------
    # Main loop for menu options
    # -----------------------------------------------------------
    while True:
        print("\nMain Menu:")
        print("1. Fetch report for ONE agency")
        print("2. Fetch report for ALL agencies")
        print("3. Exit")

        choice = input("\nEnter your choice (1-3): ").strip()

        # ========================================================
        # Option 1: Single agency
        # ========================================================
        if choice == "1":
            agencies = db_utils.get_agencies()

            if not agencies:
                print("No agencies found in database.")
                continue

            print("\nAvailable Agencies:")
            print("------------------------------------")
            for agency in agencies:
                print(f"{agency[0]} - {agency[1]}")

            try:
                agency_id = int(input("\nEnter agency ID: ").strip())
            except ValueError:
                print("Invalid input. Please enter a number.")
                continue

            agency = db_utils.get_agency_by_id(agency_id)
            if agency is None:
                print("Agency not found.")
                continue

            # ---------------------------------------------------
            # Select report name
            # ---------------------------------------------------
            report_name = select_report_name()
            if report_name is None:
                continue

            # ---------------------------------------------------
            # Report date
            # ---------------------------------------------------
            report_date = input("Enter date (YYYY-MM-DD): ").strip()

            print("\nFetching fresh data from API...")
            data = cache_manager.get_report(
                agency_id,
                agency[1],
                report_name,
                report_date
            )

            if data is not None:
                print("\nReport retrieval complete.")
            else:
                print("\nFailed to retrieve report.")

        # ========================================================
        # Option 2: Fetch for ALL agencies
        # ========================================================
        elif choice == "2":
            agencies = db_utils.get_agencies()
            if not agencies:
                print("No agencies found.")
                continue

            # Select report name
            report_name = select_report_name()
            if report_name is None:
                continue

            # Enter date
            report_date = input("Enter date (YYYY-MM-DD): ").strip()

            print("\nFetching fresh data from all agencies...\n")

            for agency in agencies:
                agency_id = agency[0]
                agency_name = agency[1]

                print("---------------------------------------")
                print(f"Processing: {agency_name}")
                print("---------------------------------------")

                data = cache_manager.get_report(
                    agency_id,
                    agency_name,
                    report_name,
                    report_date
                )

                if data is None:
                    print(f"Failed to retrieve report for {agency_name}.")
                else:
                    print(f"Completed {agency_name}.")

            print("\nAll-agency retrieval complete.")

        # ========================================================
        # Exit
        # ========================================================
        elif choice == "3":
            print("\nExiting program. Its been fun!")
            break

        # ========================================================
        # Invalid input
        # ========================================================
        else:
            print("Unable to comply. Select a valid number.")


# ---------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------
if __name__ == "__main__":
    main()
