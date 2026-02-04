# Federal Analytics Application

A terminal-based TUI application for fetching and analyzing DAP (Digital Analytics Program) reports from federal agencies.

## Features

- **Modern TUI Interface**: Built with Textual for a polished, app-like experience in the terminal
- **API Key Management**: Securely store and manage your API key via `.env` file
- **Multi-Agency Support**: Fetch reports for individual agencies or all agencies at once
- **Caching**: Intelligent caching system to minimize API calls
- **Report Types**: Support for 16 different DAP report types
- **Progress Tracking**: Visual progress bars for multi-agency fetches
- **Table Views**: Clean, sortable tables for agency selection and results

## Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/ztipton19/federal_cache_project.git
   cd federal_cache_project
   ```

2. **Install dependencies**:
   ```bash
   pip3 install python-dotenv textual
   ```

3. **Set up the database**:
   ```bash
   python3 db_setup.py
   ```

## Usage

### Running the Application

There are two ways to run the application:

**Option 1: Textual TUI (Recommended)**
```bash
python3 textual_app.py
```

**Option 2: CLI Version**
```bash
python3 main.py
```

### Getting an API Key

1. Visit [https://analytics.usa.gov/data/api/](https://analytics.usa.gov/data/api/)
2. Sign up for an API key
3. The first time you run `textual_app.py`, you'll be prompted to enter your API key
4. The API key will be securely saved to `.env` file (which is in `.gitignore`)

### Using the Textual TUI

1. **Launch the app**: Run `python3 textual_app.py`
2. **Main Menu**: Use arrow keys or mouse to navigate:
   - **Fetch Report for ONE Agency**: Select a specific agency
   - **Fetch Report for ALL Agencies**: Fetch reports for all agencies
   - **View Last Results**: See results from your last fetch operation
   - **Exit**: Close the application

3. **Single Agency Flow**:
   - Select agency from table
   - Choose report type (download, traffic-source, device-model, etc.)
   - Enter date (YYYY-MM-DD format, defaults to today)
   - View results

4. **All Agencies Flow**:
   - Choose report type
   - Enter date
   - Watch progress bar as reports are fetched
   - View summary results table

### Keyboard Shortcuts

- `q` - Quit application
- `d` - Toggle dark/light mode
- `ESC` - Close modal screens
- `Tab` / `Shift+Tab` - Navigate between fields

## Available Report Types

1. **download** - Count of download events
2. **traffic-source** - Visitors by traffic source
3. **device-model** - Visitors by device model
4. **domain** - Visitors by domain
5. **site** - Visitors by hostname
6. **second-level-domain** - Visitors by second-level-domain
7. **language** - Visitors by language code
8. **os-browser** - Visitors by OS + browser
9. **windows-browser** - Visitors by Windows version + browser
10. **browser** - Visitors broken down by browser
11. **windows-ie** - Windows + Internet Explorer versions (v1.1 only)
12. **os** - Visitors for each operating system
13. **windows** - Visitors by Windows version
14. **ie** - Counts for each Internet Explorer version (v1.1 only)
15. **device** - Visitors by device type (desktop/mobile/tablet)

## Project Structure

```
federal_cache_project/
├── textual_app.py          # Textual TUI application (main app)
├── main.py                 # CLI version (original)
├── cache_logic.py          # Caching and API logic
├── db_utils.py             # Database utility functions
├── db_setup.py             # Database setup script
├── api_utils.py            # API helper functions
├── .env                    # API key (not tracked in git)
├── .gitignore              # Git ignore rules
├── cache_files/            # Cached API responses
└── federal_analytics.db    # SQLite database
```

## Security Notes

- **API Key**: Your API key is stored in `.env` file, which is in `.gitignore`
- **Never commit** your API key to version control
- The `.env` file is automatically excluded from git commits

## Troubleshooting

### API Key Not Found

If you see "No API Key" in the status bar:
1. Check that `.env` file exists in the project root
2. Verify it contains: `API_KEY=your_api_key_here`
3. Restart the application

### Database Not Found

If you get database errors:
1. Run `python3 db_setup.py` to create the database
2. Ensure `federal_analytics.db` exists in the project root

### Connection Issues

If API calls fail:
1. Verify your API key is valid
2. Check your internet connection
3. Ensure the date format is YYYY-MM-DD

## Development

### Running Tests

To test individual components:
```bash
# Test database connection
python3 -c "import db_utils; print(db_utils.get_agencies())"

# Test cache logic
python3 -c "import cache_logic; print(cache_logic.CacheManager('test_key'))"
```

### Adding New Features

The application is modular:
- `cache_logic.py`: Modify caching behavior
- `db_utils.py`: Add database queries
- `textual_app.py`: Add new screens or modify UI

## License

This project is for educational purposes.

## Credits

Built with:
- [Textual](https://textual.textualize.io/) - TUI framework
- python-dotenv - Environment variable management
- SQLite - Database
- Analytics.gov API - Data source