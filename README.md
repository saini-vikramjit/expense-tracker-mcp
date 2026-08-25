python -m venv venv

.\venv\Scripts\Activate.ps1

pip install uv

uv init .

uv add fastmcp --active

npx @modelcontextprotocol/inspector uv run main.py