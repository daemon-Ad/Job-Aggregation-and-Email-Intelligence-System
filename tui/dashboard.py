# tui/dashboard.py
import webbrowser
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, DataTable, TabbedContent, TabPane
from textual.binding import Binding
from textual.message import Message
from db import get_opportunities, get_emails_for_review
import asyncio

class DataLoaded(Message):
    """Message to signal that data has been loaded."""
    def __init__(self, opportunities, emails):
        super().__init__()
        self.opportunities = opportunities
        self.emails = emails

class TuiDashboard(App):
    """A Textual dashboard for the Job Application Intelligence System."""

    CSS_PATH = "styles.css"
    BINDINGS = [
        Binding("r", "refresh_data", "Refresh Data"),
        Binding("q", "quit", "Quit", show=False),
    ]

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()
        yield Footer()
        with TabbedContent(initial="opportunities_tab"):
            with TabPane("Opportunities", id="opportunities_tab"):
                yield DataTable(id="opportunities_table")
            with TabPane("Emails for Review", id="emails_tab"):
                yield DataTable(id="emails_table")

    def on_mount(self) -> None:
        """Called when the app is mounted. Load initial data."""
        self.log("App mounted. Kicking off initial data load.")
        self.action_refresh_data()

    async def load_data(self) -> None:
        """Asynchronously load data from the database."""
        self.log("Starting background data loading...")
        try:
            opportunities = await asyncio.to_thread(get_opportunities)
            emails = await asyncio.to_thread(get_emails_for_review)
            self.log(f"Data fetched: {len(opportunities)} opportunities, {len(emails)} emails.")
            self.post_message(DataLoaded(opportunities, emails))
        except Exception as e:
            self.log(f"ERROR during data load: {e}")
            self.notify(f"Error loading data: {e}", title="Database Error", severity="error")

    def on_data_loaded(self, message: DataLoaded) -> None:
        """Handle the DataLoaded message to update the UI."""
        self.log("DataLoaded message received. Populating tables.")
        
        # --- Populate Opportunities Table ---
        opp_table = self.query_one("#opportunities_table", DataTable)
        opp_table.clear()
        if not opp_table.columns:
            opp_table.add_columns("ID", "Apply URL")

        if message.opportunities:
            for opp in message.opportunities:
                # SIMPLIFIED: Show full URL directly
                opp_table.add_row(opp['id'], opp['apply_url'], key=opp['id'])
        else:
            opp_table.add_row("No opportunities found.", "", key="no_opp")

        # --- Populate Emails Table ---
        email_table = self.query_one("#emails_table", DataTable)
        email_table.clear()
        if not email_table.columns:
            email_table.add_columns("ID", "Category", "Sender", "Subject")

        if message.emails:
            for email in message.emails:
                email_table.add_row(email['email_id'], email['category'], email['sender'], email['subject'])
        else:
            email_table.add_row("No emails to review.", "", "", "", key="no_email")
        
        self.notify("Data refreshed!", title="Dashboard")

    def action_refresh_data(self) -> None:
        """An action to refresh the data in both tables."""
        self.notify("Refreshing data...", title="Dashboard", timeout=2)
        self.run_worker(self.load_data(), group="load_data", exclusive=True)

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle row selection to open links."""
        if event.data_table.id == "opportunities_table":
            try:
                row_data = event.data_table.get_row(event.row_key)
                full_url = row_data[1]
                if full_url and "http" in full_url:
                    webbrowser.open(full_url)
                    self.notify(f"Opening: {full_url}", title="Browser")
            except Exception as e:
                self.log(f"Error opening URL: {e}")

if __name__ == "__main__":
    app = TuiDashboard()
    app.run()
