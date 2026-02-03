#!/usr/bin/env python3
"""
Job Tracker TUI - Textual version
Displays job opportunities and emails for review
"""

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.widgets import Header, Footer, DataTable, Button, Static, TabbedContent, TabPane, Label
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
        Binding("escape", "dismiss", "Back"),
        Binding("q", "dismiss", "Back"),
    ]
    
    def __init__(self, email: dict):
        super().__init__()
        self.email = email
    
    def compose(self) -> ComposeResult:
        yield Header()
        
        with VerticalScroll():
            yield Static(f"[b]Email ID:[/b] {self.email['email_id']}", classes="detail-field")
            yield Static(f"[b]Subject:[/b] {self.email['subject'] or '[No Subject]'}", classes="detail-field")
            yield Static(f"[b]Received:[/b] {self.email['received_at'].strftime('%Y-%m-%d %H:%M:%S')}", classes="detail-field")
            yield Static("─" * 80, classes="separator")
            yield Static(f"[b]Body:[/b]", classes="detail-field")
            yield Static(self.email['body'] or '[No body content]', classes="email-body")
        
        yield Footer()
    
    def action_dismiss(self) -> None:
        self.app.pop_screen()


class JobTrackerApp(App):
    """A Textual app for tracking job opportunities and emails."""
    
    CSS = """
    Screen {
        background: $surface;
    }
    
    #tabs {
        dock: top;
        height: 100%;
    }
    
    DataTable {
        height: 1fr;
    }
    
    .button-row {
        dock: bottom;
        height: auto;
        padding: 1;
        background: $panel;
    }
    
    Button {
        margin: 0 1;
    }
    
    .status-bar {
        dock: bottom;
        height: 3;
        background: $primary;
        color: $text;
        padding: 1;
    }
    
    .detail-field {
        padding: 0 2;
        margin: 1 0;
    }
    
    .separator {
        color: $primary;
        margin: 1 0;
    }
    
    .email-body {
        padding: 1 2;
        margin: 1 0;
        background: $panel;
        border: solid $primary;
    }
    """
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh"),
        Binding("1", "switch_to_opportunities", "Opportunities"),
        Binding("2", "switch_to_emails", "Emails"),
    ]
    
    def __init__(self):
        super().__init__()
        self.opportunities = []
        self.emails = []
        self.current_filter = 24  # 24 hours by default
    
    def compose(self) -> ComposeResult:
        yield Header()
        
        with TabbedContent(id="tabs"):
            with TabPane("Opportunities", id="tab-opportunities"):
                with Vertical():
                    with Horizontal(classes="button-row"):
                        yield Button("Last 24h", id="filter-24h", variant="primary")
                        yield Button("Latest 100", id="filter-all", variant="default")
                        yield Button("Refresh", id="refresh-opp", variant="success")
                    
                    yield DataTable(id="opportunities-table", zebra_stripes=True, cursor_type="row")
                    yield Static("", id="opp-status", classes="status-bar")
            
            with TabPane("Emails", id="tab-emails"):
                with Vertical():
                    with Horizontal(classes="button-row"):
                        yield Button("Refresh", id="refresh-emails", variant="success")
                    
                    yield DataTable(id="emails-table", zebra_stripes=True, cursor_type="row")
                    yield Static("", id="email-status", classes="status-bar")
        
        yield Footer()
    
    def on_mount(self) -> None:
        """Initialize tables when app starts"""
        # Setup opportunities table
        opp_table = self.query_one("#opportunities-table", DataTable)
        opp_table.add_columns("#", "Apply URL", "Discovered")
        opp_table.cursor_type = "row"
        
        # Setup emails table
        email_table = self.query_one("#emails-table", DataTable)
        email_table.add_columns("#", "Subject", "Body Preview", "Received")
        email_table.cursor_type = "row"
        
        # Load initial data
        self.load_opportunities(hours=24)
        self.load_emails()
    
    def load_opportunities(self, hours=24):
        """Load opportunities from database"""
        try:
            opp_table = self.query_one("#opportunities-table", DataTable)
            opp_table.clear()
            
            self.current_filter = hours
            self.opportunities = db.get_opportunities(hours=hours, limit=100)
            
            if not self.opportunities:
                self.query_one("#opp-status", Static).update(
                    f"[yellow]No opportunities found[/yellow]"
                )
                return
            
            for idx, opp in enumerate(self.opportunities, 1):
                discovered = opp['discovered_at'].strftime("%Y-%m-%d %H:%M:%S")
                opp_table.add_row(
                    str(idx),
                    opp['apply_url'],
                    discovered,
                    key=str(idx)
                )
            
            filter_text = f"{hours} hours" if hours else "all time"
            self.query_one("#opp-status", Static).update(
                f"[green]Loaded {len(self.opportunities)} opportunities ({filter_text})[/green] | "
                f"[cyan]Click row to open in browser | Press 'c' to copy URL[/cyan]"
            )
        except Exception as e:
            self.query_one("#opp-status", Static).update(
                f"[red]Error loading opportunities: {e}[/red]"
            )
    
    def load_emails(self):
        """Load emails from database"""
        try:
            email_table = self.query_one("#emails-table", DataTable)
            email_table.clear()
            
            self.emails = db.get_emails_for_review()
            
            if not self.emails:
                self.query_one("#email-status", Static).update(
                    f"[yellow]No emails found[/yellow]"
                )
                return
            
            for idx, email in enumerate(self.emails, 1):
                received = email['received_at'].strftime("%Y-%m-%d %H:%M:%S")
                subject = email['subject'] or "[No Subject]"
                
                # Get body preview
                body = email['body'] or ""
                body_preview = (body[:77] + "...") if len(body) > 80 else body
                body_preview = " ".join(body_preview.split())
                
                email_table.add_row(
                    str(idx),
                    subject,
                    body_preview,
                    received,
                    key=str(idx)
                )
            
            self.query_one("#email-status", Static).update(
                f"[green]Loaded {len(self.emails)} emails[/green] | "
                f"[cyan]Click row to view details[/cyan]"
            )
        except Exception as e:
            self.query_one("#email-status", Static).update(
                f"[red]Error loading emails: {e}[/red]"
            )
    
    @on(Button.Pressed, "#filter-24h")
    def filter_24h(self) -> None:
        """Filter opportunities to last 24 hours"""
        self.query_one("#filter-24h", Button).variant = "primary"
        self.query_one("#filter-all", Button).variant = "default"
        self.load_opportunities(hours=24)
    
    @on(Button.Pressed, "#filter-all")
    def filter_all(self) -> None:
        """Show all opportunities (latest 100)"""
        self.query_one("#filter-24h", Button).variant = "default"
        self.query_one("#filter-all", Button).variant = "primary"
        self.load_opportunities(hours=None)
    
    @on(Button.Pressed, "#refresh-opp")
    def refresh_opportunities(self) -> None:
        """Refresh opportunities"""
        self.load_opportunities(hours=self.current_filter)
    
    @on(Button.Pressed, "#refresh-emails")
    def refresh_emails(self) -> None:
        """Refresh emails"""
        self.load_emails()
    
    @on(DataTable.RowSelected, "#opportunities-table")
    def on_opportunity_selected(self, event: DataTable.RowSelected) -> None:
        """Handle opportunity row selection - open in browser"""
        row_key = event.row_key
        try:
            idx = int(row_key) - 1
            if 0 <= idx < len(self.opportunities):
                url = self.opportunities[idx]['apply_url']
                webbrowser.open(url)
                self.query_one("#opp-status", Static).update(
                    f"[green]✓ Opened in browser:[/green] {url[:100]}..."
                )
        except Exception as e:
            self.query_one("#opp-status", Static).update(
                f"[red]Error opening URL: {e}[/red]"
            )
    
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
            self.query_one("#email-status", Static).update(
                f"[red]Error showing email: {e}[/red]"
            )
    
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
    
    def key_c(self) -> None:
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
                        self.query_one("#opp-status", Static).update(
                            f"[green]✓ Copied to clipboard:[/green] {url[:100]}..."
                        )
                except Exception as e:
                    self.query_one("#opp-status", Static).update(
                        f"[red]Error copying to clipboard: {e}[/red]"
                    )


def main():
    """Entry point"""
    # Test database connection first
    print("Testing database connection...")
    success, message = db.test_connection()
    
    if not success:
        print(f"❌ Database connection failed: {message}")
        print("\nPlease check your .env file and database configuration.")
        return 1
    
    print(f"✓ {message}")
    print("Starting application...\n")
    
    app = JobTrackerApp()
    app.run()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
