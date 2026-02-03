#!/usr/bin/env python3
"""
Job Tracker TUI - Textual version (Improved)
Displays job opportunities and emails for review
"""

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.widgets import Header, Footer, DataTable, Button, Static, TabbedContent, TabPane
from textual.binding import Binding
from textual.screen import Screen
from textual import on
from datetime import datetime
import webbrowser
import pyperclip
import db


class EmailDetailScreen(Screen):
    """Screen to show email details"""
    
    BINDINGS = [
        Binding("escape", "dismiss", "Back", show=True),
        Binding("q", "dismiss", "Back", show=False),
    ]
    
    CSS = """
    EmailDetailScreen {
        align: center middle;
    }
    
    #email-detail-container {
        width: 90%;
        height: 90%;
        border: thick $primary;
        background: $surface;
    }
    
    #email-header {
        height: auto;
        background: $primary-darken-1;
        padding: 1 2;
        border-bottom: thick $primary;
    }
    
    #email-body-scroll {
        height: 1fr;
        padding: 1 2;
    }
    
    .email-field {
        margin: 0 0 1 0;
    }
    """
    
    def __init__(self, email: dict):
        super().__init__()
        self.email = email
    
    def compose(self) -> ComposeResult:
        with Container(id="email-detail-container"):
            with Container(id="email-header"):
                yield Static(f"[b cyan]Email #{self.email['email_id']}[/b cyan]", classes="email-field")
                yield Static(f"[b]Subject:[/b] {self.email['subject'] or '[No Subject]'}", classes="email-field")
                yield Static(
                    f"[b]Received:[/b] {self.email['received_at'].strftime('%Y-%m-%d %H:%M:%S')}", 
                    classes="email-field"
                )
            
            with VerticalScroll(id="email-body-scroll"):
                yield Static(f"[b]Body:[/b]\n\n{self.email['body'] or '[No body content]'}")
        
        yield Footer()
    
    def action_dismiss(self) -> None:
        self.app.pop_screen()


class JobTrackerApp(App):
    """A Textual app for tracking job opportunities and emails."""
    
    CSS = """
    /* Main App Styling */
    Screen {
        background: $surface;
    }
    
    /* Tabs */
    #tabs {
        height: 1fr;
    }
    
    TabbedContent {
        height: 1fr;
    }
    
    TabPane {
        padding: 0;
    }
    
    /* Filter Buttons */
    .filter-container {
        height: auto;
        padding: 1 2;
        background: $panel;
        border-bottom: solid $primary;
    }
    
    .filter-buttons {
        height: auto;
        width: 100%;
    }
    
    .filter-buttons Button {
        margin: 0 1 0 0;
        min-width: 16;
    }
    
    /* Data Tables */
    DataTable {
        height: 1fr;
    }
    
    DataTable > .datatable--header {
        background: $primary;
        color: $text;
        text-style: bold;
    }
    
    DataTable > .datatable--cursor {
        background: $secondary;
    }
    
    /* Status Bar */
    #status-bar {
        dock: bottom;
        height: 3;
        background: $panel;
        border-top: solid $primary;
        padding: 1 2;
    }
    
    .status-text {
        color: $text;
    }
    
    /* Help Bar */
    #help-bar {
        dock: bottom;
        height: 1;
        background: $primary-darken-1;
        color: $text;
        content-align: center middle;
        text-style: bold;
    }
    """
    
    BINDINGS = [
        Binding("q", "quit", "Quit", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("1", "switch_to_opportunities", "Opportunities", show=False),
        Binding("2", "switch_to_emails", "Emails", show=False),
        Binding("c", "copy_url", "Copy URL", show=False, key_display="c"),
    ]
    
    def __init__(self):
        super().__init__()
        self.opportunities = []
        self.emails = []
        self.current_filter = 24
    
    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        
        with TabbedContent(id="tabs"):
            # Opportunities Tab
            with TabPane("📋 Opportunities", id="tab-opportunities"):
                with Vertical():
                    with Container(classes="filter-container"):
                        with Horizontal(classes="filter-buttons"):
                            yield Button("🕐 Last 24h", id="btn-24h", variant="primary")
                            yield Button("📊 Latest 100", id="btn-all", variant="default")
                            yield Button("🔄 Refresh", id="btn-refresh-opp", variant="success")
                    
                    yield DataTable(id="opportunities-table", zebra_stripes=True, cursor_type="row")
            
            # Emails Tab
            with TabPane("📧 Emails", id="tab-emails"):
                with Vertical():
                    with Container(classes="filter-container"):
                        with Horizontal(classes="filter-buttons"):
                            yield Button("🔄 Refresh", id="btn-refresh-emails", variant="success")
                    
                    yield DataTable(id="emails-table", zebra_stripes=True, cursor_type="row")
        
        yield Static("", id="status-bar", classes="status-text")
        yield Static("", id="help-bar")
        yield Footer()
    
    def on_mount(self) -> None:
        """Initialize tables when app starts"""
        # Setup opportunities table
        opp_table = self.query_one("#opportunities-table", DataTable)
        opp_table.add_columns("#", "Apply URL", "Discovered At")
        opp_table.cursor_type = "row"
        opp_table.focus()
        
        # Setup emails table
        email_table = self.query_one("#emails-table", DataTable)
        email_table.add_columns("#", "Subject", "Body Preview", "Received At")
        email_table.cursor_type = "row"
        
        # Update help text
        self.update_help_text("tab-opportunities")
        
        # Load initial data
        self.load_opportunities(hours=24)
        self.load_emails()
    
    def update_help_text(self, tab_id: str):
        """Update the help bar based on active tab"""
        help_bar = self.query_one("#help-bar", Static)
        if tab_id == "tab-opportunities":
            help_bar.update("💡 Click row to open in browser | Press [b]c[/b] to copy URL | Press [b]r[/b] to refresh")
        elif tab_id == "tab-emails":
            help_bar.update("💡 Click row to view email details | Press [b]r[/b] to refresh")
        else:
            help_bar.update("")
    
    def update_status(self, message: str):
        """Update status bar"""
        self.query_one("#status-bar", Static).update(message)
    
    def load_opportunities(self, hours=24):
        """Load opportunities from database"""
        try:
            self.update_status("[yellow]Loading opportunities...[/yellow]")
            
            opp_table = self.query_one("#opportunities-table", DataTable)
            opp_table.clear()
            
            self.current_filter = hours
            self.opportunities = db.get_opportunities(hours=hours, limit=100)
            
            if not self.opportunities:
                self.update_status("[yellow]⚠ No opportunities found[/yellow]")
                return
            
            for idx, opp in enumerate(self.opportunities, 1):
                discovered = opp['discovered_at'].strftime("%Y-%m-%d %H:%M:%S")
                opp_table.add_row(
                    f"[cyan]{idx}[/cyan]",
                    f"[blue]{opp['apply_url']}[/blue]",
                    f"[green]{discovered}[/green]",
                    key=str(idx)
                )
            
            filter_text = f"{hours} hours" if hours else "all time"
            self.update_status(
                f"[green]✓ Loaded {len(self.opportunities)} opportunities ({filter_text})[/green]"
            )
        except Exception as e:
            self.update_status(f"[red]✗ Error loading opportunities: {e}[/red]")
    
    def load_emails(self):
        """Load emails from database"""
        try:
            self.update_status("[yellow]Loading emails...[/yellow]")
            
            email_table = self.query_one("#emails-table", DataTable)
            email_table.clear()
            
            self.emails = db.get_emails_for_review()
            
            if not self.emails:
                self.update_status("[yellow]⚠ No emails found[/yellow]")
                return
            
            for idx, email in enumerate(self.emails, 1):
                received = email['received_at'].strftime("%Y-%m-%d %H:%M:%S")
                subject = email['subject'] or "[No Subject]"
                
                # Get body preview
                body = email['body'] or ""
                body_preview = (body[:77] + "...") if len(body) > 80 else body
                body_preview = " ".join(body_preview.split())
                
                email_table.add_row(
                    f"[cyan]{idx}[/cyan]",
                    f"[yellow]{subject}[/yellow]",
                    f"[white]{body_preview}[/white]",
                    f"[green]{received}[/green]",
                    key=str(idx)
                )
            
            self.update_status(f"[green]✓ Loaded {len(self.emails)} emails[/green]")
        except Exception as e:
            self.update_status(f"[red]✗ Error loading emails: {e}[/red]")
    
    @on(Button.Pressed, "#btn-24h")
    def filter_24h(self) -> None:
        """Filter opportunities to last 24 hours"""
        self.query_one("#btn-24h", Button).variant = "primary"
        self.query_one("#btn-all", Button).variant = "default"
        self.load_opportunities(hours=24)
    
    @on(Button.Pressed, "#btn-all")
    def filter_all(self) -> None:
        """Show all opportunities (latest 100)"""
        self.query_one("#btn-24h", Button).variant = "default"
        self.query_one("#btn-all", Button).variant = "primary"
        self.load_opportunities(hours=None)
    
    @on(Button.Pressed, "#btn-refresh-opp")
    def refresh_opportunities(self) -> None:
        """Refresh opportunities"""
        self.load_opportunities(hours=self.current_filter)
    
    @on(Button.Pressed, "#btn-refresh-emails")
    def refresh_emails(self) -> None:
        """Refresh emails"""
        self.load_emails()
    
    @on(TabbedContent.TabActivated)
    def on_tab_changed(self, event: TabbedContent.TabActivated) -> None:
        """Update help text when tab changes"""
        self.update_help_text(event.pane.id)
    
    @on(DataTable.RowSelected, "#opportunities-table")
    def on_opportunity_selected(self, event: DataTable.RowSelected) -> None:
        """Handle opportunity row selection - open in browser"""
        row_key = event.row_key
        try:
            idx = int(row_key) - 1
            if 0 <= idx < len(self.opportunities):
                url = self.opportunities[idx]['apply_url']
                webbrowser.open(url)
                short_url = url[:80] + "..." if len(url) > 80 else url
                self.update_status(f"[green]✓ Opened in browser:[/green] [blue]{short_url}[/blue]")
        except Exception as e:
            self.update_status(f"[red]✗ Error opening URL: {e}[/red]")
    
    @on(DataTable.RowSelected, "#emails-table")
    def on_email_selected(self, event: DataTable.RowSelected) -> None:
        """Handle email row selection - show details"""
        row_key = event.row_key
        try:
            idx = int(row_key) - 1
            if 0 <= idx < len(self.emails):
                email = self.emails[idx]
                self.push_screen(EmailDetailScreen(email))
        except Exception as e:
            self.update_status(f"[red]✗ Error showing email: {e}[/red]")
    
    def action_refresh(self) -> None:
        """Refresh current tab"""
        tabs = self.query_one(TabbedContent)
        if tabs.active == "tab-opportunities":
            self.load_opportunities(hours=self.current_filter)
        elif tabs.active == "tab-emails":
            self.load_emails()
    
    def action_switch_to_opportunities(self) -> None:
        """Switch to opportunities tab"""
        self.query_one(TabbedContent).active = "tab-opportunities"
    
    def action_switch_to_emails(self) -> None:
        """Switch to emails tab"""
        self.query_one(TabbedContent).active = "tab-emails"
    
    def action_copy_url(self) -> None:
        """Copy selected opportunity URL to clipboard"""
        tabs = self.query_one(TabbedContent)
        if tabs.active == "tab-opportunities":
            opp_table = self.query_one("#opportunities-table", DataTable)
            if opp_table.cursor_row is not None:
                try:
                    idx = opp_table.cursor_row
                    if 0 <= idx < len(self.opportunities):
                        url = self.opportunities[idx]['apply_url']
                        pyperclip.copy(url)
                        short_url = url[:80] + "..." if len(url) > 80 else url
                        self.update_status(f"[green]✓ Copied to clipboard:[/green] [blue]{short_url}[/blue]")
                except Exception as e:
                    self.update_status(f"[red]✗ Error copying to clipboard: {e}[/red]")


def main():
    """Entry point"""
    # Test database connection first
    print("🔍 Testing database connection...")
    success, message = db.test_connection()
    
    if not success:
        print(f"❌ Database connection failed: {message}")
        print("\n⚠️  Please check your .env file and database configuration.")
        return 1
    
    print(f"✓ {message}")
    print("🚀 Starting application...\n")
    
    app = JobTrackerApp()
    app.run()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
