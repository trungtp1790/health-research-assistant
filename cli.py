"""
Command-line interface for the Health Research Assistant.
"""
import os
import asyncio
import typer
from typing import Optional, List
from rich.console import Console
from rich.panel import Panel
from dotenv import load_dotenv

from assistant.graph.build import build_research_graph
from assistant.graph.state import ResearchState

app = typer.Typer(add_completion=False, help="Health Research Assistant CLI")
console = Console()


async def _run_chat(
    session: str, 
    max_web: int, 
    max_pubmed: int, 
    model: Optional[str] = None,
    collection: str = "queries"
) -> None:
    """
    Run the interactive chat session with improved error handling.
    
    Args:
        session: Session/thread ID for conversation history
        max_web: Maximum web search results
        max_pubmed: Maximum PubMed search results
        model: Optional model override
        collection: LTM collection name
    """
    load_dotenv()
    
    # Validate environment
    if not os.getenv("GOOGLE_GENERATIVE_AI_API_KEY"):
        console.print("[red]Error: GOOGLE_GENERATIVE_AI_API_KEY not found in environment[/red]")
        console.print("[yellow]Please set your API key in .env file[/yellow]")
        return
    
    if not os.getenv("NCBI_EMAIL"):
        console.print("[yellow]Warning: NCBI_EMAIL not set, PubMed search may fail[/yellow]")
    
    if model:
        os.environ["GEMINI_MODEL"] = model
    
    try:
        graph = build_research_graph(max_web=max_web, max_pubmed=max_pubmed, async_mode=True)
        
        console.print(Panel(
            f"Health Research Assistant\n"
            f"Session: {session}\n"
            f"Web results: {max_web} | PubMed results: {max_pubmed}\n"
            f"Model: {model or os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')}\n"
            f"Type 'exit', 'quit', or 'q' to stop",
            title="Welcome",
            border_style="green"
        ))
        
        while True:
            try:
                user_input = console.input("\n[bold cyan]You:[/bold cyan] ").strip()
                
                if user_input.lower() in {"exit", "quit", "q"}:
                    console.print("\n[green]Goodbye![/green]")
                    break
                
                if not user_input:
                    continue
                
                # Create research state
                state: ResearchState = {
                    "user_query": user_input,
                    "messages": [("user", user_input)],
                    "web_results": [],
                    "pubmed_results": [],
                    "notes": [],
                    "citations": [],
                    "profile_id": session,
                    "collection": collection,
                    "sub_queries": [],
                    "current_sub_query": user_input,
                    "max_words": 160
                }
                
                # Process with graph using async invoke
                console.print("[yellow]Researching...[/yellow]")
                result = await graph.ainvoke(state, config={"configurable": {"thread_id": session}})
                
                # Get response from messages - handle different message formats
                messages = result.get("messages", [])
                answer = "Sorry, I couldn't generate a response."
                
                # Convert messages to pairs (same logic as API)
                def _to_pairs(msgs) -> List[List[str]]:
                    pairs = []
                    for m in msgs or []:
                        try:
                            if isinstance(m, (list, tuple)) and len(m) >= 2:
                                role, content = m[0], m[1]
                            elif isinstance(m, dict):
                                role = m.get("type") or m.get("role") or "assistant"
                                content = m.get("content", "")
                            else:
                                # LangChain BaseMessage
                                role = getattr(m, "type", None) or getattr(m, "role", None) or "assistant"
                                content = getattr(m, "content", "")
                            pairs.append([role, content])
                        except Exception:
                            continue
                    return pairs
                
                messages_pairs = _to_pairs(messages)
                for role, content in reversed(messages_pairs):
                    if role == "assistant":
                        answer = content
                        break
                
                # Display response
                console.print(Panel(answer, title="Assistant", border_style="cyan"))
                
                # Display citations
                citations = result.get("citations", [])
                if citations:
                    console.print("\n[bold]References:[/bold]")
                    for i, c in enumerate(citations[:10], start=1):
                        console.print(f"[dim][{i}] {c.get('title') or c.get('url')}[/dim]")
                
            except KeyboardInterrupt:
                console.print("\n[yellow]Interrupted by user[/yellow]")
                break
            except Exception as e:
                console.print(f"\n[red]Error: {e}[/red]")
                console.print("[yellow]Please try again or type 'exit' to quit[/yellow]")
                
    except Exception as e:
        console.print(f"[red]Failed to initialize: {e}[/red]")
        console.print("[yellow]Please check your environment variables and try again[/yellow]")


@app.command()
def main(
    session: str = typer.Option("cli", help="Session/thread id"),
    max_web: int = typer.Option(5, help="Max web results"),
    max_pubmed: int = typer.Option(5, help="Max PubMed results"),
    model: Optional[str] = typer.Option(None, help="Override model (e.g., gemini-2.5-flash)"),
    collection: str = typer.Option("queries", help="LTM collection name"),
):
    """Start interactive chat."""
    asyncio.run(_run_chat(session=session, max_web=max_web, max_pubmed=max_pubmed, model=model, collection=collection))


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