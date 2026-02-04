import sqlite3
from datetime import datetime


# ================================================================
# Connect to database
# ================================================================
def create_connection():
    try:
        conn = sqlite3.connect("federal_analytics.db")
        print("Connection successful!")
        return conn
    except sqlite3.Error as e:
        print(f"Error connecting to database: {e}")
        return None


# ================================================================
# Get all agencies
# ================================================================
def get_agencies():
    """
    Fetch all agencies from the agencies table.
    """
    conn = create_connection()
    if conn is None:
        return [] # return [] here because it was looking for a list 

    cursor = conn.cursor()

    query = """
        SELECT agency_id, agency_name, description
        FROM agencies
        ORDER BY agency_name;
    """

    try:
        cursor.execute(query)
        rows = cursor.fetchall()
        return rows
    finally:
        cursor.close()
        conn.close()


# ================================================================
# Get a single agency by ID
# ================================================================
def get_agency_by_id(agency_id):
    """
    Return one agency row matching agency_id
    """
    conn = create_connection()
    if conn is None:
        return None # return None because the function wanted a single value

    cursor = conn.cursor()

    sql = """
        SELECT agency_id, agency_name, description
        FROM agencies
        WHERE agency_id = ?;
    """

    try:
        cursor.execute(sql, (agency_id,))
        row = cursor.fetchone()
        return row
    finally:
        cursor.close()
        conn.close()


# ================================================================
# Check if cashe exists
# ================================================================
def lookup_cache_entry(agency_id, report_name, report_date):
    """
    Check if a cache entry exists.
    """
    conn = create_connection()
    if conn is None:
        return None

    cursor = conn.cursor()

    sql = """
        SELECT request_id, cache_filename, fetched_at, times_accessed
        FROM requests_cache
        WHERE agency_id = ?
          AND report_name = ?
          AND report_date = ?;
    """

    try:
        cursor.execute(sql, (agency_id, report_name, report_date))
        row = cursor.fetchone()
        return row
    finally:
        cursor.close()
        conn.close()


# ================================================================
# Insert a new cache entry
# ================================================================
def insert_cache_entry(agency_id, report_name, report_date, filename):
    """
    Insert a new row into requests_cache.
    """
    conn = create_connection()
    if conn is None:
        return False # return is blank because it's not returning anything, just doing a thing

    cursor = conn.cursor()

    fetched_at = datetime.now().isoformat()

    sql = """
        INSERT INTO requests_cache
        (agency_id, report_name, report_date, cache_filename, fetched_at)
        VALUES (?, ?, ?, ?, ?);
    """

    try:
        cursor.execute(sql,(agency_id, report_name, report_date, filename, fetched_at))
        conn.commit()

        print(f"Inserted cache entry for agency_id={agency_id}, "
              f"report='{report_name}', date='{report_date}'.")
        return True

    except sqlite3.Error as e:
        print("Error inserting cache entry:", e)
        return False

    finally:
        cursor.close()
        conn.close()


# ================================================================
# Update an existing stale cache entry
# ================================================================
def update_cache_entry(request_id, new_filename):
    """
    Update filename and fetched_at for a stale cache entry.
    """
    conn = create_connection()
    if conn is None:
        return False

    cursor = conn.cursor()

    #https://docs.python.org/3/library/datetime.html
    fetched_at = datetime.now().isoformat()

    sql = """
        UPDATE requests_cache
        SET cache_filename = ?, fetched_at = ?
        WHERE request_id = ?;
    """

    try:
        cursor.execute(sql, (new_filename, fetched_at, request_id))
        conn.commit()

        print(f"Updated cache entry {request_id} with the new file: {new_filename}.")
        return True

    except sqlite3.Error as e:
        print(f"Error updating cache entry: {e}")
        return False

    finally:
        cursor.close()
        conn.close()


# ================================================================
# Increment times_accessed
# ================================================================
def increment_times_accessed(request_id):
    """
    Increase times_accessed by 1.
    """
    conn = create_connection()
    if conn is None:
        return False

    cursor = conn.cursor()

    sql = """
        UPDATE requests_cache
        SET times_accessed = times_accessed + 1
        WHERE request_id = ?;
    """

    try:
        cursor.execute(sql, (request_id,))
        conn.commit()

        print(f"Incremented times_accessed for request_id={request_id}.")
        return True

    except sqlite3.Error as e:
        print(f"Error updating times_accessed: {e}")
        return False

    finally:
        cursor.close()
        conn.close()


# ================================================================
# Get stale entries
# ================================================================
def get_stale_entries(days_old=7):
    """
    Return list of cache entries older than N days.
    """
    conn = create_connection()
    if conn is None:
        return []
        
    cursor = conn.cursor()

    cutoff = (datetime.now().timestamp() - (days_old * 24 * 60 * 60))

    # https://www.sqlite.org/lang_datefunc.html
    sql = """
        SELECT request_id, agency_id, report_name, report_date
        FROM requests_cache
        WHERE strftime('%s', fetched_at) < ?;
    """

    try:
        cursor.execute(sql, (cutoff,))
        rows = cursor.fetchall()
        return rows

    finally:
        cursor.close()
        conn.close()


# ================================================================
# Get all cache entries with agency info
# ================================================================
def get_all_cache_entries():
    """
    Return list of all cache entries with agency information.
    """
    conn = create_connection()
    if conn is None:
        return []
        
    cursor = conn.cursor()

    sql = """
        SELECT r.request_id, r.agency_id, a.agency_name, r.report_name, 
               r.report_date, r.cache_filename, r.fetched_at, r.times_accessed
        FROM requests_cache r
        JOIN agencies a ON r.agency_id = a.agency_id
        ORDER BY r.fetched_at DESC;
    """

    try:
        cursor.execute(sql)
        rows = cursor.fetchall()
        return rows
    finally:
        cursor.close()
        conn.close()
