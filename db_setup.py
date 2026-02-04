import sqlite3

def create_database():
    """Create the federal_analytics.db database with all tables"""
    
    # Connect to database (creates it if doesn't exist)
    conn = sqlite3.connect('federal_analytics.db')
    cursor = conn.cursor()
    
    # Create agencies table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agencies (
            agency_id INTEGER PRIMARY KEY AUTOINCREMENT,
            agency_name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL
        )
    """)
    
    # Insert all agencies
    agencies = [
        ('agency-international-development', 'U.S. Agency for International Development'),
        ('agriculture', 'Department of Agriculture'),
        ('commerce', 'Department of Commerce'),
        ('defense', 'Department of Defense'),
        ('education', 'Department of Education'),
        ('energy', 'Department of Energy'),
        ('environmental-protection-agency', 'Environmental Protection Agency'),
        ('health-human-services', 'Department of Health and Human Services'),
        ('homeland-security', 'Department of Homeland Security'),
        ('housing-urban-development', 'Department of Housing and Urban Development'),
        ('interior', 'Department of the Interior'),
        ('justice', 'Department of Justice'),
        ('labor', 'Department of Labor'),
        ('national-aeronautics-space-administration', 'National Aeronautics and Space Administration'),
        ('national-science-foundation', 'National Science Foundation'),
        ('small-business-administration', 'Small Business Administration'),
        ('social-security-administration', 'Social Security Administration'),
        ('state', 'Department of State'),
        ('transportation', 'Department of Transportation'),
        ('treasury', 'Department of the Treasury'),
        ('veterans-affairs', 'Department of Veterans Affairs')
    ]

    # Create requests_cache table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS requests_cache (
            request_id INTEGER PRIMARY KEY AUTOINCREMENT,
            agency_id INTEGER NOT NULL,
            report_name TEXT NOT NULL,
            report_date TEXT NOT NULL,
            cache_filename TEXT NOT NULL,
            fetched_at TEXT NOT NULL,
            times_accessed INTEGER DEFAULT 0,
            FOREIGN KEY (agency_id) REFERENCES agencies(agency_id),
            UNIQUE(agency_id, report_name, report_date)
        )
    """)

    # Create indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_agency_name ON agencies(agency_name)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_cache_lookup ON requests_cache(agency_id, report_name, report_date)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_fetched_at ON requests_cache(fetched_at)")
    
    # Clean up
    cursor.close()
    conn.close()

if __name__ == "__main__":
    create_database()