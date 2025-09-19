"""
Command-line interface for the Health Research Assistant.
"""
import typer
from rich.console import Console
from rich.panel import Panel
from dotenv import load_dotenv

from assistant.graph.build import build_research_graph
from assistant.graph.state import ResearchState
from assistant.tools.memory import JsonMemoryStore

app = typer.Typer(add_completion=False, help="Health Research Assistant CLI")
console = Console()


def _run_chat(session: str, max_web: int, max_pubmed: int) -> None:
    """Run the interactive chat session."""
    load_dotenv()
    
    try:
        graph = build_research_graph(max_web=max_web, max_pubmed=max_pubmed)
        memory = JsonMemoryStore()
        
        console.print(Panel(
            f"🏥 Health Research Assistant\n"
            f"Session: {session}\n"
            f"Web results: {max_web} | PubMed results: {max_pubmed}\n"
            f"Type 'exit' or 'quit' to stop",
            title="Welcome",
            border_style="green"
        ))
        
        while True:
            try:
                user_input = console.input("\n[bold cyan]You:[/bold cyan] ").strip()
                
                if user_input.lower() in {"exit", "quit", "q"}:
                    console.print("\n[green]Goodbye! 👋[/green]")
                    break
                
                if not user_input:
                    continue
                
                # Save user message
                memory.append(session, "user", user_input)
                
                # Create research state
                state: ResearchState = {
                    "question": user_input,
                    "plan": "",
                    "notes": [],
                    "sources": [],
                    "draft": "",
                    "final": "",
                    "citations": [],
                    "history": memory.load(session),
                }
                
                # Process with graph
                console.print("[yellow]🔍 Researching...[/yellow]")
                result = graph.invoke(state)
                
                # Get response
                answer = result.get("final") or result.get("draft") or "Sorry, I couldn't generate a response."
                
                # Display response
                console.print(f"\n[bold green]Assistant:[/bold green] {answer}")
                
                # Save assistant response
                memory.append(session, "assistant", answer)
                
            except KeyboardInterrupt:
                console.print("\n[yellow]Interrupted by user[/yellow]")
                break
            except Exception as e:
                console.print(f"\n[red]Error: {e}[/red]")
                console.print("[yellow]Please try again or type 'exit' to quit[/yellow]")
                
    except Exception as e:
        console.print(f"[red]Failed to initialize: {e}[/red]")
        console.print("[yellow]Please check your environment variables and try again[/yellow]")


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    session: str = typer.Option("default", "--session", "-s", help="Session name for conversation history"),
    max_web: int = typer.Option(5, "--max-web", "-w", help="Maximum web search results"),
    max_pubmed: int = typer.Option(5, "--max-pubmed", "-p", help="Maximum PubMed search results"),
):
    """Health Research Assistant - AI-powered health information research tool."""
    if ctx.invoked_subcommand is None:
        _run_chat(session=session, max_web=max_web, max_pubmed=max_pubmed)


@app.command("chat")
def chat(
    session: str = typer.Option("default", "--session", "-s", help="Session name for conversation history"),
    max_web: int = typer.Option(5, "--max-web", "-w", help="Maximum web search results"),
    max_pubmed: int = typer.Option(5, "--max-pubmed", "-p", help="Maximum PubMed search results"),
):
    """Start an interactive chat session."""
    _run_chat(session=session, max_web=max_web, max_pubmed=max_pubmed)


@app.command("draw-graph")
def draw_graph(
    format_type: str = typer.Option("png", "--format", "-f", help="Output format: png|svg|mermaid"),
    output: str = typer.Option("graph.png", "--output", "-o", help="Output file path"),
):
    """Export the LangGraph workflow diagram to a file."""
    load_dotenv()
    
    try:
        graph = build_research_graph()
        graph_lang = graph.get_graph(xray=1)
        
        if format_type.lower() == "png":
            data = graph_lang.draw_mermaid_png()
            with open(output, "wb") as f:
                f.write(data)
            console.print(f"[green]✅ PNG diagram saved to: {output}[/green]")
            
        elif format_type.lower() == "svg":
            svg_data = graph_lang.draw_mermaid_svg()
            with open(output, "w", encoding="utf-8") as f:
                f.write(svg_data)
            console.print(f"[green]✅ SVG diagram saved to: {output}[/green]")
            
        elif format_type.lower() == "mermaid":
            mermaid_data = graph_lang.draw_mermaid()
            with open(output, "w", encoding="utf-8") as f:
                f.write(mermaid_data)
            console.print(f"[green]✅ Mermaid diagram saved to: {output}[/green]")
            
        else:
            raise typer.BadParameter("Format must be one of: png, svg, mermaid")
            
    except Exception as e:
        console.print(f"[red]Error generating diagram: {e}[/red]")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()