# tui/dashboard.py
import webbrowser
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, DataTable, TabbedContent, TabPane, Static
from textual.binding import Binding
from textual.message import Message
from textual.containers import Container
from db import get_opportunities, get_emails_for_review, test_connection
import asyncio
from datetime import datetime

class DataLoaded(Message):
    """Message to signal that data has been loaded."""
    def __init__(self, opportunities, emails, error=None):
        super().__init__()
        self.opportunities = opportunities
        self.emails = emails
        self.error = error

class TuiDashboard(App):
    """A Textual dashboard for the Job Application Intelligence System."""

    CSS = """
    Screen {
        background: $surface;
    }

    #main_container {
        height: 1fr;
    }
    
    #status_bar {
        dock: bottom;
        height: 1;
        background: $primary;
        color: $text;
        padding: 0 1;
    }
    
    DataTable {
        height: 100%;
    }
    
    .loading {
        color: $warning;
    }
    
    .error {
        color: $error;
    }
    
    .success {
        color: $success;
    }
    """

    BINDINGS = [
        Binding("r", "refresh_data", "Refresh Data"),
        Binding("t", "test_db", "Test DB Connection"),
        Binding("d", "toggle_debug", "Toggle Debug"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.debug_mode = False
        self.last_update = None
        self.opportunities_data = []
        self.emails_data = []

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()
        with Container(id="main_container"):
            with TabbedContent(initial="opportunities_tab"):
                with TabPane("Opportunities", id="opportunities_tab"):
                    yield DataTable(id="opportunities_table", cursor_type="row")
                with TabPane("Emails for Review", id="emails_tab"):
                    yield DataTable(id="emails_table", cursor_type="row")
        yield Static(id="status_bar", markup=True)
        yield Footer()

    def on_mount(self) -> None:
        """Called when the app is mounted. Load initial data."""
        # Initialize table columns first
        opp_table = self.query_one("#opportunities_table", DataTable)
        opp_table.add_columns("ID", "Apply URL", "Discovered")
        
        email_table = self.query_one("#emails_table", DataTable)
        email_table.add_columns("ID", "Category", "Sender", "Subject", "Received")

        self.update_status("Starting up...", "loading")
        print(f"APP_DEBUG: App mounted. Testing database connection...")
        
        # Test connection first
        self.run_worker(self.test_db_connection(), group="test", exclusive=True)

    async def test_db_connection(self) -> None:
        """Test database connection before loading data."""
        try:
            success, message = await asyncio.to_thread(test_connection)
            if success:
                print(f"APP_DEBUG: DB Connection successful: {message}")
                self.update_status("Connected to database", "success")
                # Now load data
                await asyncio.sleep(0.5)  # Brief pause to show success
                self.action_refresh_data()
            else:
                print(f"APP_DEBUG: DB Connection failed: {message}")
                self.update_status(f"DB Error: {message}", "error")
                self.notify(
                    f"Database connection failed: {message}",
                    title="Connection Error",
                    severity="error",
                    timeout=10
                )
        except Exception as e:
            print(f"APP_DEBUG: Error testing connection: {e}")
            self.update_status(f"Connection Error: {str(e)}", "error")

    async def load_data(self) -> None:
        """Asynchronously load data from the database."""
        self.update_status("Loading data...", "loading")
        print(f"APP_DEBUG: Starting background data loading...")
        
        opportunities = []
        emails = []
        error = None
        
        try:
            # Load opportunities
            print(f"APP_DEBUG: Fetching opportunities...")
            opportunities = await asyncio.to_thread(get_opportunities)
            print(f"APP_DEBUG: Fetched {len(opportunities)} opportunities")
            
            # Load emails
            print(f"APP_DEBUG: Fetching emails...")
            emails = await asyncio.to_thread(get_emails_for_review)
            print(f"APP_DEBUG: Fetched {len(emails)} emails")
            
        except Exception as e:
            print(f"APP_DEBUG: ERROR during data load: {e}")
            error = str(e)
        
        # Post message with results
        self.post_message(DataLoaded(opportunities, emails, error))

    def on_data_loaded(self, message: DataLoaded) -> None:
        """Handle the DataLoaded message to update the UI."""
        print(f"APP_DEBUG: DataLoaded message received. Populating tables.")
        
        if message.error:
            self.update_status(f"Error: {message.error}", "error")
            self.notify(
                f"Error loading data: {message.error}",
                title="Data Load Error",
                severity="error",
                timeout=10
            )
            return
        
        # --- Populate Opportunities Table ---
        self.populate_opportunities_table(message.opportunities)
        
        # --- Populate Emails Table ---
        self.populate_emails_table(message.emails)
        
        # Update status
        self.last_update = datetime.now()
        self.update_status(
            f"Loaded {len(message.opportunities)} opportunities, "
            f"{len(message.emails)} emails | Last update: {self.last_update.strftime('%H:%M:%S')}",
            "success"
        )
        
        self.notify(
            f"Data refreshed: {len(message.opportunities)} opportunities, "
            f"{len(message.emails)} emails",
            title="Dashboard",
            timeout=3
        )

    def populate_opportunities_table(self, opportunities):
        """Populate the opportunities table with data."""
        print(f"APP_DEBUG: populate_opportunities_table called with {len(opportunities)} items")
        
        # Store full opportunities data for later retrieval
        self.opportunities_data = opportunities
        
        try:
            opp_table = self.query_one("#opportunities_table", DataTable)
            print(f"APP_DEBUG: Found opportunities table")
            
            # Clear existing data
            opp_table.clear()
            
            if opportunities:
                for idx, opp in enumerate(opportunities):
                    # Format discovered_at if it exists
                    discovered = ""
                    if 'discovered_at' in opp and opp['discovered_at']:
                        discovered = opp['discovered_at'].strftime('%Y-%m-%d %H:%M')
                    
                    # Truncate URL for display if too long
                    url = opp.get('apply_url', 'N/A')
                    display_url = url if len(url) <= 80 else url[:77] + "..."
                    
                    # Use index as key since IDs are long hashes
                    opp_table.add_row(
                        str(opp.get('id', 'N/A'))[:8] + "...",  # Show first 8 chars of hash
                        display_url,
                        discovered,
                        key=f"opp_{idx}"
                    )
                print(f"APP_DEBUG: Added {len(opportunities)} rows to opportunities table")
            else:
                opp_table.add_row("No opportunities found", "", "", key="no_data")
                print(f"APP_DEBUG: No opportunities to display")
            
            print(f"APP_DEBUG: Finished populating opportunities table.")
            
        except Exception as e:
            print(f"APP_DEBUG: ERROR in populate_opportunities_table: {e}")
            import traceback
            print(f"APP_DEBUG: {traceback.format_exc()}")

    def populate_emails_table(self, emails):
        """Populate the emails table with data."""
        print(f"APP_DEBUG: populate_emails_table called with {len(emails)} items")
        
        # Store full emails data for later retrieval
        self.emails_data = emails
        
        try:
            email_table = self.query_one("#emails_table", DataTable)
            print(f"APP_DEBUG: Found emails table")
            
            # Clear existing data
            email_table.clear()
            
            if emails:
                for idx, email in enumerate(emails):
                    # Format received_at if it exists
                    received = ""
                    if 'received_at' in email and email['received_at']:
                        received = email['received_at'].strftime('%Y-%m-%d %H:%M')
                    
                    # Truncate long fields for display
                    sender = email.get('sender', 'N/A')
                    if len(sender) > 30:
                        sender = sender[:27] + "..."
                    
                    subject = email.get('subject', 'N/A')
                    if len(subject) > 50:
                        subject = subject[:47] + "..."
                    
                    email_table.add_row(
                        str(email.get('email_id', 'N/A')),
                        email.get('category', 'UNCATEGORIZED'),
                        sender,
                        subject,
                        received,
                        key=f"email_{idx}"
                    )
                print(f"APP_DEBUG: Added {len(emails)} rows to emails table")
            else:
                email_table.add_row("No emails to review", "", "", "", "", key="no_data")
                print(f"APP_DEBUG: No emails to display")
            
            print(f"APP_DEBUG: Finished populating emails table.")
            
        except Exception as e:
            print(f"APP_DEBUG: ERROR in populate_emails_table: {e}")
            import traceback
            print(f"APP_DEBUG: {traceback.format_exc()}")

    def update_status(self, message: str, status_type: str = "info"):
        """Update the status bar with a message."""
        status_bar = self.query_one("#status_bar", Static)
        
        # Color coding based on status type
        if status_type == "loading":
            status_bar.update(f"[yellow]⟳[/yellow] {message}")
        elif status_type == "error":
            status_bar.update(f"[red]✗[/red] {message}")
        elif status_type == "success":
            status_bar.update(f"[green]✓[/green] {message}")
        else:
            status_bar.update(f"ℹ {message}")

    def action_refresh_data(self) -> None:
        """An action to refresh the data in both tables."""
        self.notify("Refreshing data...", title="Dashboard", timeout=2)
        self.run_worker(self.load_data(), group="load_data", exclusive=True)

    def action_test_db(self) -> None:
        """Test database connection."""
        self.run_worker(self.test_db_connection(), group="test", exclusive=True)

    def action_toggle_debug(self) -> None:
        """Toggle debug logging visibility."""
        self.debug_mode = not self.debug_mode
        status = "enabled" if self.debug_mode else "disabled"
        self.notify(f"Debug mode {status}", title="Debug", timeout=2)
        if self.debug_mode:
            print(f"APP_DEBUG: Debug mode enabled - check console for detailed logs")

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle row selection to open links or show details."""
        if event.data_table.id == "opportunities_table":
            try:
                # Extract index from key (format: "opp_123")
                key_str = str(event.row_key)
                if key_str.startswith("opp_"):
                    idx = int(key_str.split("_")[1])
                    if idx < len(self.opportunities_data):
                        opp = self.opportunities_data[idx]
                        url = opp.get('apply_url', '')
                        
                        if url and url.startswith('http'):
                            webbrowser.open(url)
                            # Show truncated URL in notification
                            display_url = url if len(url) <= 60 else url[:57] + "..."
                            self.notify(f"Opening: {display_url}", title="Browser", timeout=3)
                            print(f"APP_DEBUG: Opened URL: {url}")
                        else:
                            self.notify("No valid URL for this opportunity", severity="warning")
                            
            except Exception as e:
                print(f"APP_DEBUG: Error opening URL: {e}")
                self.notify(f"Error opening URL: {e}", severity="error")
        
        elif event.data_table.id == "emails_table":
            try:
                # Extract index from key (format: "email_123")
                key_str = str(event.row_key)
                if key_str.startswith("email_"):
                    idx = int(key_str.split("_")[1])
                    if idx < len(self.emails_data):
                        email = self.emails_data[idx]
                        email_id = email.get('email_id', 'N/A')
                        subject = email.get('subject', 'N/A')
                        sender = email.get('sender', 'N/A')
                        self.notify(
                            f"Email #{email_id}\nFrom: {sender}\nSubject: {subject}",
                            title="Email Details",
                            timeout=5
                        )
            except Exception as e:
                print(f"APP_DEBUG: Error showing email details: {e}")

def main():
    """Main entry point for the dashboard."""
    app = TuiDashboard()
    app.run()

if __name__ == "__main__":
    main()
