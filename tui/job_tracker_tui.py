#!/usr/bin/env python3
"""
Job Tracker TUI - Simple terminal interface using Rich library
Displays job opportunities and emails for review
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt
from rich.text import Text
from rich import box
from datetime import datetime
import sys
import webbrowser
import pyperclip  # For copying to clipboard

# Import your db module
import db

console = Console()


def show_opportunities_table(hours=24):
    """Display opportunities in a Rich table"""
    
    try:
        # Fetch data
        if hours is None:
            opps = db.get_opportunities(hours=None, limit=100)
            title = "📋 Job Opportunities (Latest 100)"
        else:
            opps = db.get_opportunities(hours=hours, limit=100)
            title = f"📋 Job Opportunities (Last {hours} Hours)"
        
        if not opps:
            console.print(f"[yellow]No opportunities found[/yellow]")
            return []
        
        # Create table
        table = Table(
            title=title, 
            show_header=True, 
            header_style="bold magenta",
            box=box.ROUNDED,
            title_style="bold cyan"
        )
        table.add_column("#", style="cyan", width=4, justify="right")
        table.add_column("Apply URL", style="blue", no_wrap=False)
        table.add_column("Discovered", style="green", width=19)
        
        for idx, opp in enumerate(opps, 1):
            discovered = opp['discovered_at'].strftime("%Y-%m-%d %H:%M:%S")
            apply_url = opp['apply_url']
            
            table.add_row(
                str(idx),
                apply_url,
                discovered
            )
        
        console.print(table)
        console.print(f"\n[dim]Total: {len(opps)} opportunities[/dim]")
        return opps
        
    except Exception as e:
        console.print(f"[red]Error fetching opportunities: {e}[/red]")
        return []


def show_emails_table():
    """Display emails in a Rich table"""
    
    try:
        # Fetch data
        emails = db.get_emails_for_review()
        
        if not emails:
            console.print(f"[yellow]No emails found[/yellow]")
            return []
        
        # Create table
        table = Table(
            title="📧 Emails for Review", 
            show_header=True, 
            header_style="bold magenta",
            box=box.ROUNDED,
            title_style="bold cyan"
        )
        table.add_column("#", style="cyan", width=4, justify="right")
        table.add_column("Subject", style="yellow", no_wrap=False, width=50)
        table.add_column("Body Preview", style="white", no_wrap=False, width=60)
        table.add_column("Received", style="green", width=19)
        
        for idx, email in enumerate(emails, 1):
            received = email['received_at'].strftime("%Y-%m-%d %H:%M:%S")
            subject = email['subject'] or "[No Subject]"
            
            # Get body preview (first 100 chars)
            body = email['body'] or ""
            body_preview = (body[:97] + "...") if len(body) > 100 else body
            # Clean up body preview (remove extra whitespace/newlines)
            body_preview = " ".join(body_preview.split())
            
            table.add_row(
                str(idx),
                subject,
                body_preview,
                received
            )
        
        console.print(table)
        console.print(f"\n[dim]Total: {len(emails)} emails[/dim]")
        return emails
        
    except Exception as e:
        console.print(f"[red]Error fetching emails: {e}[/red]")
        return []


def show_email_detail(email):
    """Show detailed view of a single email"""
    console.clear()
    
    panel_content = f"""[bold]Subject:[/bold] {email['subject'] or '[No Subject]'}
[bold]Received:[/bold] {email['received_at'].strftime("%Y-%m-%d %H:%M:%S")}
[bold]Email ID:[/bold] {email['email_id']}

[bold]Body:[/bold]
{email['body'] or '[No body content]'}
"""
    
    panel = Panel(
        panel_content,
        title="📧 Email Details",
        border_style="cyan",
        box=box.DOUBLE
    )
    
    console.print(panel)
    console.print("\n[dim]Press Enter to go back...[/dim]")
    input()


def opportunities_view():
    """Main opportunities view with interaction"""
    while True:
        console.clear()
        
        # Header
        console.print(Panel.fit(
            "[bold cyan]Job Tracker - Opportunities[/bold cyan]",
            border_style="cyan"
        ))
        console.print()
        
        # Ask for time filter
        console.print("[yellow]Options:[/yellow]")
        console.print("  1. Last 24 hours")
        console.print("  2. Latest 100 (all time)")
        console.print("  0. Back to main menu")
        console.print()
        
        choice = Prompt.ask("Select option", choices=["0", "1", "2"], default="1")
        
        if choice == "0":
            return
        
        console.clear()
        
        # Show opportunities
        hours = 24 if choice == "1" else None
        opps = show_opportunities_table(hours)
        
        if not opps:
            console.print("\n[dim]Press Enter to continue...[/dim]")
            input()
            continue
        
        # Interaction menu
        console.print("\n[yellow]Actions:[/yellow]")
        console.print("  [cyan]<number>[/cyan] - Open URL in browser")
        console.print("  [cyan]c <number>[/cyan] - Copy URL to clipboard")
        console.print("  [cyan]r[/cyan] - Refresh")
        console.print("  [cyan]b[/cyan] - Back")
        console.print()
        
        action = Prompt.ask("Action").strip().lower()
        
        if action == 'b':
            continue
        elif action == 'r':
            continue
        elif action.startswith('c '):
            # Copy URL to clipboard
            try:
                num = int(action.split()[1])
                if 1 <= num <= len(opps):
                    url = opps[num - 1]['apply_url']
                    pyperclip.copy(url)
                    console.print(f"[green]✓ Copied to clipboard: {url}[/green]")
                else:
                    console.print("[red]Invalid number[/red]")
            except (ValueError, IndexError):
                console.print("[red]Invalid input. Use: c <number>[/red]")
            console.print("\n[dim]Press Enter to continue...[/dim]")
            input()
        elif action.isdigit():
            # Open URL in browser
            num = int(action)
            if 1 <= num <= len(opps):
                url = opps[num - 1]['apply_url']
                console.print(f"[cyan]Opening: {url}[/cyan]")
                try:
                    webbrowser.open(url)
                    console.print("[green]✓ Opened in browser[/green]")
                except Exception as e:
                    console.print(f"[red]Error opening browser: {e}[/red]")
            else:
                console.print("[red]Invalid number[/red]")
            console.print("\n[dim]Press Enter to continue...[/dim]")
            input()
        else:
            console.print("[red]Invalid action[/red]")
            console.print("\n[dim]Press Enter to continue...[/dim]")
            input()


def emails_view():
    """Main emails view with interaction"""
    while True:
        console.clear()
        
        # Header
        console.print(Panel.fit(
            "[bold cyan]Job Tracker - Emails[/bold cyan]",
            border_style="cyan"
        ))
        console.print()
        
        # Show emails
        emails = show_emails_table()
        
        if not emails:
            console.print("\n[dim]Press Enter to go back...[/dim]")
            input()
            return
        
        # Interaction menu
        console.print("\n[yellow]Actions:[/yellow]")
        console.print("  [cyan]<number>[/cyan] - View email details")
        console.print("  [cyan]r[/cyan] - Refresh")
        console.print("  [cyan]b[/cyan] - Back to main menu")
        console.print()
        
        action = Prompt.ask("Action").strip().lower()
        
        if action == 'b':
            return
        elif action == 'r':
            continue
        elif action.isdigit():
            # Show email detail
            num = int(action)
            if 1 <= num <= len(emails):
                show_email_detail(emails[num - 1])
            else:
                console.print("[red]Invalid number[/red]")
                console.print("\n[dim]Press Enter to continue...[/dim]")
                input()
        else:
            console.print("[red]Invalid action[/red]")
            console.print("\n[dim]Press Enter to continue...[/dim]")
            input()


def main_menu():
    """Main menu"""
    while True:
        console.clear()
        
        # Header with fancy border
        console.print(Panel.fit(
            "[bold cyan]Job Tracker TUI[/bold cyan]\n[dim]Navigate your job search[/dim]",
            border_style="cyan",
            box=box.DOUBLE
        ))
        console.print()
        
        # Menu options
        console.print("[yellow]Main Menu:[/yellow]")
        console.print("  1. View Opportunities")
        console.print("  2. View Emails")
        console.print("  0. Exit")
        console.print()
        
        choice = Prompt.ask("Select option", choices=["0", "1", "2"])
        
        if choice == "0":
            console.print("\n[cyan]Goodbye! 👋[/cyan]")
            sys.exit(0)
        elif choice == "1":
            opportunities_view()
        elif choice == "2":
            emails_view()


def main():
    """Entry point"""
    try:
        # Test database connection first
        console.print("[cyan]Testing database connection...[/cyan]")
        success, message = db.test_connection()
        
        if not success:
            console.print(f"[red]Database connection failed: {message}[/red]")
            console.print("\n[yellow]Please check your .env file and database configuration.[/yellow]")
            sys.exit(1)
        
        console.print(f"[green]✓ {message}[/green]")
        console.print("[dim]Starting application...[/dim]\n")
        
        import time
        time.sleep(1)
        
        # Start main menu
        main_menu()
        
    except KeyboardInterrupt:
        console.print("\n\n[cyan]Interrupted. Goodbye! 👋[/cyan]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[red]Fatal error: {e}[/red]")
        import traceback
        console.print(f"[dim]{traceback.format_exc()}[/dim]")
        sys.exit(1)


if __name__ == "__main__":
    main()
