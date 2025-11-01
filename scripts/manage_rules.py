#!/usr/bin/env python3
"""
Easy Rule Management CLI Tool.

Usage:
    python scripts/manage_rules.py add --title "FastAPI CORS" --framework fastapi --language python --category security
    python scripts/manage_rules.py update --id fastapi-security-cors --content "New content..."
    python scripts/manage_rules.py delete --id fastapi-security-cors
    python scripts/manage_rules.py list --framework fastapi
    python scripts/manage_rules.py reindex
"""

import sys
import os
import click
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rule_manager import RuleManager

console = Console()


@click.group()
def cli():
    """MCP Framework - Easy Rule Management Tool"""
    pass


@cli.command()
@click.option('--title', required=True, help='Rule title')
@click.option('--framework', required=True, help='Framework name (e.g., fastapi, react)')
@click.option('--language', required=True, help='Programming language (e.g., python, javascript)')
@click.option('--category', required=True, help='Category (e.g., security, performance)')
@click.option('--content', help='Rule content (markdown). If not provided, opens editor')
@click.option('--tags', multiple=True, help='Tags (can specify multiple times)')
@click.option('--priority', default='medium', type=click.Choice(['low', 'medium', 'high']))
@click.option('--author', help='Author name')
@click.option('--description', help='Short description')
@click.option('--file', type=click.Path(exists=True), help='Read content from file')
def add(title, framework, language, category, content, tags, priority, author, description, file):
    """Add a new rule."""
    console.print(Panel.fit("📝 Adding New Rule", style="bold blue"))
    
    # Get content
    if file:
        content = Path(file).read_text(encoding='utf-8')
    elif not content:
        console.print("[yellow]No content provided. Opening editor...[/yellow]")
        content = click.edit('\n\n# Write your rule content here (markdown format)\n\n')
        if not content:
            console.print("[red]✗ No content provided. Aborting.[/red]")
            return
    
    # Create rule
    try:
        manager = RuleManager()
        result = manager.create_rule(
            title=title,
            framework=framework,
            language=language,
            category=category,
            content=content,
            tags=list(tags) if tags else [],
            priority=priority,
            author=author,
            description=description
        )
        
        console.print(f"\n[green]✓ Rule created successfully![/green]")
        console.print(f"  Rule ID: [cyan]{result['rule_id']}[/cyan]")
        console.print(f"  File: [cyan]{result['file_path']}[/cyan]")
        console.print(f"  Indexed: [cyan]{result['indexed']}[/cyan]")
        
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option('--id', 'rule_id', required=True, help='Rule ID to update')
@click.option('--content', help='New content (markdown)')
@click.option('--file', type=click.Path(exists=True), help='Read content from file')
@click.option('--title', help='Update title')
@click.option('--tags', multiple=True, help='Update tags')
@click.option('--priority', type=click.Choice(['low', 'medium', 'high']), help='Update priority')
def update(rule_id, content, file, title, tags, priority):
    """Update an existing rule."""
    console.print(Panel.fit(f"✏️  Updating Rule: {rule_id}", style="bold blue"))
    
    # Get content
    if file:
        content = Path(file).read_text(encoding='utf-8')
    elif content is None and not any([title, tags, priority]):
        console.print("[yellow]Opening editor to update content...[/yellow]")
        content = click.edit()
    
    # Build metadata updates
    metadata_updates = {}
    if title:
        metadata_updates['title'] = title
    if tags:
        metadata_updates['tags'] = list(tags)
    if priority:
        metadata_updates['priority'] = priority
    
    # Update rule
    try:
        manager = RuleManager()
        result = manager.update_rule(
            rule_id=rule_id,
            content=content,
            metadata_updates=metadata_updates if metadata_updates else None
        )
        
        console.print(f"\n[green]✓ Rule updated successfully![/green]")
        console.print(f"  Rule ID: [cyan]{result['rule_id']}[/cyan]")
        console.print(f"  File: [cyan]{result['file_path']}[/cyan]")
        console.print(f"  Indexed: [cyan]{result['indexed']}[/cyan]")
        
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option('--id', 'rule_id', required=True, help='Rule ID to delete')
@click.option('--yes', is_flag=True, help='Skip confirmation')
def delete(rule_id, yes):
    """Delete a rule."""
    console.print(Panel.fit(f"🗑️  Deleting Rule: {rule_id}", style="bold red"))
    
    if not yes:
        confirm = click.confirm(f"Are you sure you want to delete rule '{rule_id}'?")
        if not confirm:
            console.print("[yellow]Cancelled.[/yellow]")
            return
    
    try:
        manager = RuleManager()
        result = manager.delete_rule(rule_id)
        
        console.print(f"\n[green]✓ Rule deleted successfully![/green]")
        console.print(f"  Rule ID: [cyan]{result['rule_id']}[/cyan]")
        console.print(f"  Removed from index: [cyan]{result['removed_from_index']}[/cyan]")
        
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option('--framework', help='Filter by framework')
@click.option('--category', help='Filter by category')
@click.option('--language', help='Filter by language')
@click.option('--output', type=click.Choice(['table', 'json']), default='table', help='Output format')
def list(framework, category, language, output):
    """List all rules."""
    console.print(Panel.fit("📋 Listing Rules", style="bold blue"))
    
    try:
        manager = RuleManager()
        rules = manager.list_rules(
            framework=framework,
            category=category,
            language=language
        )
        
        if output == 'json':
            import json
            console.print(json.dumps(rules, indent=2))
        else:
            if not rules:
                console.print("[yellow]No rules found.[/yellow]")
                return
            
            table = Table(title=f"Rules ({len(rules)} found)")
            table.add_column("Rule ID", style="cyan")
            table.add_column("Title", style="green")
            table.add_column("Framework", style="magenta")
            table.add_column("Language", style="blue")
            table.add_column("Category", style="yellow")
            table.add_column("Tags", style="white")
            
            for rule in rules:
                table.add_row(
                    rule['rule_id'],
                    rule['title'],
                    rule['framework'],
                    rule['language'],
                    rule['category'],
                    ", ".join(rule['tags'][:3])  # Show first 3 tags
                )
            
            console.print(table)
            console.print(f"\n[green]Total: {len(rules)} rules[/green]")
        
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option('--yes', is_flag=True, help='Skip confirmation')
def reindex(yes):
    """Reindex all rules to Pinecone."""
    console.print(Panel.fit("🔄 Reindexing All Rules", style="bold blue"))
    
    if not yes:
        confirm = click.confirm("This will reindex all rules to Pinecone. Continue?")
        if not confirm:
            console.print("[yellow]Cancelled.[/yellow]")
            return
    
    try:
        manager = RuleManager()
        
        with console.status("[bold green]Reindexing rules..."):
            result = manager.reindex_all()
        
        console.print(f"\n[green]✓ Reindex complete![/green]")
        console.print(f"  Indexed: [cyan]{result['indexed']}[/cyan]")
        console.print(f"  Failed: [red]{result['failed']}[/red]")
        console.print(f"  Total: [cyan]{result['total']}[/cyan]")
        
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option('--id', 'rule_id', required=True, help='Rule ID to show')
def show(rule_id):
    """Show rule details."""
    console.print(Panel.fit(f"📄 Rule Details: {rule_id}", style="bold blue"))
    
    try:
        manager = RuleManager()
        rule_file = manager._find_rule_file(rule_id)
        
        if not rule_file:
            console.print(f"[red]✗ Rule not found: {rule_id}[/red]")
            sys.exit(1)
        
        metadata, content = manager._parse_rule_file(rule_file)
        
        # Display metadata
        console.print("\n[bold]Metadata:[/bold]")
        console.print(f"  Title: [cyan]{metadata.title}[/cyan]")
        console.print(f"  Framework: [magenta]{metadata.framework}[/magenta]")
        console.print(f"  Language: [blue]{metadata.language}[/blue]")
        console.print(f"  Category: [yellow]{metadata.category}[/yellow]")
        console.print(f"  Priority: [green]{metadata.priority}[/green]")
        console.print(f"  Tags: [white]{', '.join(metadata.tags)}[/white]")
        console.print(f"  Version: [cyan]{metadata.version}[/cyan]")
        console.print(f"  Created: [cyan]{metadata.created_at}[/cyan]")
        console.print(f"  Updated: [cyan]{metadata.updated_at}[/cyan]")
        if metadata.author:
            console.print(f"  Author: [cyan]{metadata.author}[/cyan]")
        
        # Display content
        console.print("\n[bold]Content:[/bold]")
        md = Markdown(content)
        console.print(md)
        
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")
        sys.exit(1)


@cli.command()
def stats():
    """Show statistics about rules."""
    console.print(Panel.fit("📊 Rule Statistics", style="bold blue"))
    
    try:
        manager = RuleManager()
        all_rules = manager.list_rules()
        
        # Count by framework
        frameworks = {}
        categories = {}
        languages = {}
        
        for rule in all_rules:
            frameworks[rule['framework']] = frameworks.get(rule['framework'], 0) + 1
            categories[rule['category']] = categories.get(rule['category'], 0) + 1
            languages[rule['language']] = languages.get(rule['language'], 0) + 1
        
        console.print(f"\n[bold]Total Rules:[/bold] [cyan]{len(all_rules)}[/cyan]")
        
        # Frameworks table
        console.print("\n[bold]By Framework:[/bold]")
        fw_table = Table()
        fw_table.add_column("Framework", style="magenta")
        fw_table.add_column("Count", style="cyan", justify="right")
        for fw, count in sorted(frameworks.items(), key=lambda x: x[1], reverse=True):
            fw_table.add_row(fw, str(count))
        console.print(fw_table)
        
        # Categories table
        console.print("\n[bold]By Category:[/bold]")
        cat_table = Table()
        cat_table.add_column("Category", style="yellow")
        cat_table.add_column("Count", style="cyan", justify="right")
        for cat, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
            cat_table.add_row(cat, str(count))
        console.print(cat_table)
        
        # Languages table
        console.print("\n[bold]By Language:[/bold]")
        lang_table = Table()
        lang_table.add_column("Language", style="blue")
        lang_table.add_column("Count", style="cyan", justify="right")
        for lang, count in sorted(languages.items(), key=lambda x: x[1], reverse=True):
            lang_table.add_row(lang, str(count))
        console.print(lang_table)
        
    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")
        sys.exit(1)


if __name__ == '__main__':
    cli()

