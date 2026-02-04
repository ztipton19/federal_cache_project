import os
from datetime import datetime
from typing import Optional, Union, List, Dict, Any
from dotenv import load_dotenv
from textual.app import App, ComposeResult
from textual.widgets import (
    Button, 
    Input, 
    Label, 
    DataTable, 
    Header, 
    Footer,
    Static,
    ProgressBar,
    Select
)
from textual.containers import Horizontal, Vertical, Center
from textual import on
from textual.screen import ModalScreen
from textual.events import Click
import cache_logic
import db_utils

# Load environment variables
load_dotenv()

# Valid DAP report names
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


# ================================================================
# API Key Screen
# ================================================================
class APIKeyScreen(ModalScreen[Optional[str]]):
    """Screen for entering API key on first run."""

    BINDINGS = [("escape", "app.pop_screen", "Close")]

    def compose(self) -> ComposeResult:
        yield Label("[bold]Federal Analytics - Setup[/bold]", classes="title")
        yield Label("Enter your API key to continue:")
        yield Input(placeholder="Enter API key here...", id="api_key_input", password=True)
        yield Label(
            "\nGet your API key from: https://analytics.usa.gov/data/api/"
            "\nThe key will be saved to .env file.",
            classes="help-text"
        )
        with Horizontal():
            yield Button("Save API Key", id="save_btn", variant="primary")
            yield Button("Cancel", id="cancel_btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save_btn":
            api_key = self.query_one("#api_key_input", Input).value
            if api_key:
                # Save to .env file
                with open(".env", "w") as f:
                    f.write(f"API_KEY={api_key}\n")
                load_dotenv()  # Reload environment variables
                self.app.api_key = api_key
                self.dismiss()
        else:
            self.dismiss()


# ================================================================
# Results Screen (Modified to handle row selection)
# ================================================================
class ResultsScreen(ModalScreen[None]):
    """Screen for displaying fetch results."""

    def __init__(self, results: List[dict], cache_manager: Optional[Any], **kwargs):
        super().__init__(**kwargs)
        self.results = results
        self.cache_manager = cache_manager
        self.row_to_result = {}  # Map row index to result dict

    def compose(self) -> ComposeResult:
        yield Label("[bold]Results[/bold]", classes="title")
        yield DataTable(id="results_table")
        with Horizontal():
            yield Button("Close", id="close_btn")

    def on_mount(self) -> None:
        table = self.query_one("#results_table", DataTable)
        table.clear()
        table.add_column("Agency", key="agency")
        table.add_column("Report", key="report")
        table.add_column("Date", key="date")
        table.add_column("Data Points", key="count")
        table.cursor_type = "row"  # Enable row cursor
        table.zebra_stripes = True
        
        self.row_to_result = {}
        for idx, result in enumerate(self.results):
            table.add_row(
                result.get("agency", "N/A"),
                result.get("report_name", "N/A"),
                result.get("report_date", "N/A"),
                str(result.get("count", 0))
            )
            self.row_to_result[idx] = result

    def on_data_table_row_selected(self, event: Any) -> None:
        """Handle row selection in the data table."""
        # Get the selected row index
        table = self.query_one("#results_table", DataTable)
        if table.cursor_row is None:
            return
            
        row_index = table.cursor_row
        if row_index not in self.row_to_result:
            return
            
        result = self.row_to_result[row_index]
        
        # Load the cached JSON file directly
        import api_utils
        data = api_utils.load_json_file(result.get("filename", ""))
        
        if data:
            self.app.push_screen(DataDetailScreen(data))
        else:
            self.notify("Could not load cached data.", severity="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "close_btn":
            self.app.pop_screen()


# ================================================================
# Data Detail Screen (New)
# ================================================================
class DataDetailScreen(ModalScreen[Dict[str, Any]]):
    """Screen for displaying detailed data rows."""

    BINDINGS = [("escape", "app.pop_screen", "Close")]

    def __init__(self, data: Dict[str, Any], **kwargs):
        super().__init__(**kwargs)
        self.data = data

    def compose(self) -> ComposeResult:
        yield Label("[bold]Data Details[/bold]", classes="title")
        
        # Dynamically create columns based on keys in the data
        # We use a generic "Key" and "Value" structure
        table = DataTable()
        
        # Add columns
        table.add_column("Key", key="key")
        table.add_column("Value", key="value")
        
        # Populate table rows
        if isinstance(self.data, dict):
            for key, value in self.data.items():
                # Convert value to string for display
                table.add_row({"key": str(key), "value": str(value)})
        elif isinstance(self.data, list):
            # Handle list of dicts if necessary
            for i, item in enumerate(self.data):
                 if isinstance(item, dict):
                     table.add_row({"key": f"Row {i}", "value": str(item)})
                 else:
                     table.add_row({"key": str(i), "value": str(item)})
        
        yield table
        
        with Horizontal():
            yield Button("Close", id="close_btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "close_btn":
            self.dismiss()


# ================================================================
# Agency Selection Screen
# ================================================================
class AgencySelectScreen(ModalScreen[Optional[tuple[int, str]]]):
    """Screen for selecting an agency."""

    BINDINGS = [("escape", "app.pop_screen", "Cancel")]

    def compose(self) -> ComposeResult:
        yield Label("[bold]Select Agency[/bold]", classes="title")
        yield Label("Agency:")
        yield Select([], id="agency_select", allow_blank=True)
        with Horizontal():
            yield Button("Select", id="select_btn", variant="primary")
            yield Button("Cancel", id="cancel_btn")

    def on_mount(self) -> None:
        select = self.query_one("#agency_select", Select)
        agencies = db_utils.get_agencies()
        options = [(f"{agency[1]} (ID: {agency[0]})", agency) for agency in agencies]
        select.set_options(options)
        select.focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "select_btn":
            select = self.query_one("#agency_select", Select)
            agency_id, agency_name = select.value[:2] # Parse "ID (agency) - Name" format
            self.dismiss((agency_id, agency_name))
        elif event.button.id == "cancel_btn":
            self.dismiss(None)


# ================================================================
# Report Configuration Screen
# ================================================================
class ReportConfigScreen(ModalScreen[Optional[tuple[str, str]]]):
    """Screen for configuring report parameters."""

    BINDINGS = [("escape", "app.pop_screen", "Cancel")]

    def compose(self) -> ComposeResult:
        yield Label("[bold]Configure Report[/bold]", classes="title")
        
        with Vertical():
            yield Label("Report Type:")
            yield Select(
                [(name, name) for name, _ in REPORTS],
                value="download",
                id="report_type"
            )
        
        with Vertical():
            yield Label("Report Date (YYYY-MM-DD):")
            yield Input(placeholder="YYYY-MM-DD", id="report_date", value=datetime.now().strftime("%Y-%m-%d"))
        
        with Horizontal():
            yield Button("Fetch", id="fetch_btn", variant="primary")
            yield Button("Cancel", id="cancel_btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "fetch_btn":
            report_type = self.query_one("#report_type", Select).value
            report_date = self.query_one("#report_date", Input).value
            
            # Validate date format
            try:
                datetime.strptime(report_date, "%Y-%m-%d")
                self.dismiss((report_type, report_date))
            except ValueError:
                self.query_one("#report_date", Input).value = ""
                self.query_one("#report_date", Input).placeholder = "Invalid format! Use YYYY-MM-DD"
        else:
            self.dismiss(None)


# ================================================================
# Progress Screen
# ================================================================
class ProgressScreen(ModalScreen[List[dict]]):
    """Screen for showing progress during fetch operations."""

    def __init__(self, agencies: List[tuple[int, str]], report_name: str, report_date: str, **kwargs):
        super().__init__(**kwargs)
        self.agencies = agencies
        self.report_name = report_name
        self.report_date = report_date
        self.results = []
        self.progress_index = 0

    def compose(self) -> ComposeResult:
        yield Label("[bold]Fetching Reports[/bold]", classes="title")
        yield Label(id="progress_label")
        yield ProgressBar(total=len(self.agencies), id="progress_bar", show_eta=True)

    def on_mount(self) -> None:
        self.progress_index = 0
        self.process_next_agency()

    def process_next_agency(self) -> None:
        if self.progress_index >= len(self.agencies):
            # All done - dismiss with results
            self.dismiss(self.results)
            return

        try:
            agency_id, agency_name = self.agencies[self.progress_index][:2]
            self.query_one("#progress_label", Label).update(f"Fetching: {agency_name}")
            
            # Fetch data
            api_key = self.app.api_key
            cache_manager = cache_logic.CacheManager(api_key)
            
            data = cache_manager.get_report(
                agency_id,
                agency_name,
                self.report_name,
                self.report_date
            )

            status = "Success" if data is not None else "Failed"
            count = len(data) if data else 0
            
            # Look up the filename from cache
            cache_entry = db_utils.lookup_cache_entry(agency_id, self.report_name, self.report_date)
            filename = cache_entry[1] if cache_entry else ""
            
            self.results.append({
                "agency_id": agency_id,
                "agency": agency_name,
                "report_name": self.report_name,
                "report_date": self.report_date,
                "filename": filename,
                "status": status,
                "count": count
            })

            # Update progress
            self.progress_index += 1
            progress_bar = self.query_one("#progress_bar", ProgressBar)
            progress_bar.progress = self.progress_index
            
            # Process next
            self.set_timer(0.1, self.process_next_agency)
            
        except Exception as e:
            print(f"Error processing agency: {e}")
            # Continue to next agency even if one fails
            self.progress_index += 1
            progress_bar = self.query_one("#progress_bar", ProgressBar)
            progress_bar.progress = self.progress_index
            self.set_timer(0.1, self.process_next_agency)


# ================================================================
# Main Application
# ================================================================
class FederalAnalyticsApp(App):
    """Main Textual application for Federal Analytics."""

    BINDINGS = [("q", "quit", "Quit"), ("d", "toggle_dark", "Toggle Dark Mode")]
    CSS = """
    Screen {
        align: center middle;
    }

    .title {
        text-align: center;
        text-style: bold;
        margin-bottom: 2;
    }

    .help-text {
        text-align: center;
        text-style: italic;
        color: $text-muted;
        margin-bottom: 2;
    }

    .menu-container {
        align: center middle;
        width: 60;
    }

    Button {
        width: 100%;
        margin: 1 0;
    }

    DataTable {
        height: 30;
        margin: 1 0;
    }

    Input, Select {
        width: 40;
        margin: 1 0;
    }

    Vertical {
        margin: 1 0;
    }

    Horizontal {
        align: center middle;
    }

    ProgressBar {
        width: 50%;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.api_key = os.environ.get("API_KEY", "")
        self.results = []
        self.cache_manager = None
        self.agency_id = None

    def on_mount(self) -> None:
        """Check if API key exists, show setup screen if not."""
        if not self.api_key:
            self.push_screen(APIKeyScreen(), self.on_api_key_saved)
        else:
            self.cache_manager = cache_logic.CacheManager(self.api_key)
            self.load_cached_results()

    def on_api_key_saved(self, api_key: str) -> None:
        """Callback after API key is saved."""
        if api_key:
            self.cache_manager = cache_logic.CacheManager(self.api_key)
            self.notify("API Key saved successfully!")
            self.load_cached_results()

    def load_cached_results(self) -> None:
        """Load all cached results from database."""
        try:
            cache_entries = db_utils.get_all_cache_entries()
            self.results = []
            
            for entry in cache_entries:
                request_id, agency_id, agency_name, report_name, report_date, filename, fetched_at, times_accessed = entry
                
                # Load JSON file to get count
                import api_utils
                try:
                    data = api_utils.load_json_file(filename)
                    count = len(data) if data else 0
                    
                    self.results.append({
                        "agency_id": agency_id,
                        "agency": agency_name,
                        "report_name": report_name,
                        "report_date": report_date,
                        "filename": filename,
                        "status": "Cached",
                        "count": count
                    })
                except Exception as e:
                    print(f"Error loading JSON file {filename}: {e}")
                    continue
            
            if self.results:
                self.notify(f"Loaded {len(self.results)} cached results", severity="information")
            else:
                print("No cached results found")
        except Exception as e:
            print(f"Error loading cached results: {e}")
            self.notify(f"Error loading cache: {e}", severity="error")

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(classes="menu-container"):
            yield Label("[bold]Federal Analytics Application[/bold]", classes="title")
            yield Label("Analyze DAP reports for federal agencies", classes="help-text")
            
            yield Button("1. Fetch Report for ONE Agency", id="single_agency", variant="primary")
            yield Button("2. Fetch Report for ALL Agencies", id="all_agencies")
            yield Button("3. View Last Results", id="view_results")
            yield Button("4. Exit", id="exit")
            
            yield Label(
                f"\n[green]✓ API Key configured[/green]" if self.api_key else "\n[red]✗ No API Key[/red]",
                id="status"
            )
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        button_id = event.button.id

        if button_id == "single_agency":
            self.handle_single_agency()
        elif button_id == "all_agencies":
            self.handle_all_agencies()
        elif button_id == "view_results":
            if self.results:
                # Pass results and cache_manager to ResultsScreen
                self.push_screen(ResultsScreen(self.results, self.cache_manager))
            else:
                self.notify("No results to display", severity="warning")
        elif button_id == "exit":
            self.exit()

    def handle_single_agency(self) -> None:
        """Handle single agency report fetch."""
        def on_agency_selected(result: Optional[tuple[int, str]]) -> None:
            if result is None:
                return
            
            agency_id, agency_name = result
            
            def on_config(config: Optional[tuple[str, str]]) -> None:
                if config is None:
                    return
                
                report_name, report_date = config
                # Update app state
                self.agency_id = agency_id
                self.fetch_single_report(agency_id, agency_name, report_name, report_date)
            
            self.push_screen(ReportConfigScreen(), on_config)
        
        self.push_screen(AgencySelectScreen(), on_agency_selected)

    def handle_all_agencies(self) -> None:
        """Handle all agencies report fetch."""
        def on_config(config: Optional[tuple[str, str]]) -> None:
            if config is None:
                return
            
            report_name, report_date = config
            self.fetch_all_reports(report_name, report_date)
        
        self.push_screen(ReportConfigScreen(), on_config)

    def fetch_single_report(self, agency_id: int, agency_name: str, report_name: str, report_date: str) -> None:
        """Fetch report for a single agency."""
        self.notify(f"Fetching report for {agency_name}...")
        
        data = self.cache_manager.get_report(
            agency_id,
            agency_name,
            report_name,
            report_date
        )

        status = "Success" if data is not None else "Failed"
        count = len(data) if data else 0
        
        # Look up the filename from cache
        cache_entry = db_utils.lookup_cache_entry(agency_id, report_name, report_date)
        filename = cache_entry[1] if cache_entry else ""
        
        self.results = [{
            "agency_id": agency_id,
            "agency": agency_name,
            "report_name": report_name,
            "report_date": report_date,
            "filename": filename,
            "status": status,
            "count": count
        }]

        self.push_screen(ResultsScreen(self.results, self.cache_manager))

    def fetch_all_reports(self, report_name: str, report_date: str) -> None:
        """Fetch reports for all agencies."""
        agencies = db_utils.get_agencies()
        if not agencies:
            self.notify("No agencies found in database", severity="error")
            return
        
        def on_results_complete(results: List[dict]) -> None:
            """Callback when fetching is complete."""
            self.results = results
            self.push_screen(ResultsScreen(self.results, self.cache_manager))
        
        self.push_screen(ProgressScreen(agencies, report_name, report_date), on_results_complete)


# ================================================================
# Entry Point
# ================================================================
if __name__ == "__main__":
    app = FederalAnalyticsApp()
    app.run()