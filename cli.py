import typer
from rich.console import Console
from dotenv import load_dotenv

from assistant.graph.build import build_research_graph
from assistant.graph.state import ResearchState
from assistant.tools.memory import JsonMemoryStore

app = typer.Typer(add_completion=False)
console = Console()


def _run_chat(session: str, max_web: int, max_pubmed: int) -> None:
	load_dotenv()

	graph = build_research_graph(max_web=max_web, max_pubmed=max_pubmed)
	memory = JsonMemoryStore()
	history = memory.load(session)

	console.print(f"Bắt đầu phiên chat: [bold]{session}[/bold]. Gõ 'exit' hoặc 'quit' để thoát.")
	while True:
		user = console.input("[bold cyan]Bạn:[/bold cyan] ").strip()
		if user.lower() in {"exit", "quit"}:
			console.print("Tạm biệt!")
			break

		memory.append(session, "user", user)

		state: ResearchState = {
			"question": user,
			"plan": "",
			"notes": [],
			"sources": [],
			"draft": "",
			"final": "",
			"citations": [],
			"history": memory.load(session),
		}

		out = graph.invoke(state)
		answer = out.get("final") or out.get("draft") or "(Không có nội dung)"
		console.print(f"[bold green]Trợ lý:[/bold green] {answer}")
		memory.append(session, "assistant", answer)


@app.callback(invoke_without_command=True)
def default(
	ctx: typer.Context,
	session: str = typer.Option("default", "--session", help="Tên phiên làm việc để lưu lịch sử"),
	max_web: int = typer.Option(5, "--max-web", help="Số kết quả web tối đa"),
	max_pubmed: int = typer.Option(5, "--max-pubmed", help="Số bài PubMed tối đa"),
):
	if ctx.invoked_subcommand is None:
		_run_chat(session=session, max_web=max_web, max_pubmed=max_pubmed)


@app.command("chat")
def chat(
	session: str = typer.Option("default", "--session", help="Tên phiên làm việc để lưu lịch sử"),
	max_web: int = typer.Option(5, "--max-web", help="Số kết quả web tối đa"),
	max_pubmed: int = typer.Option(5, "--max-pubmed", help="Số bài PubMed tối đa"),
):
	_run_chat(session=session, max_web=max_web, max_pubmed=max_pubmed)


if __name__ == "__main__":
	app()
