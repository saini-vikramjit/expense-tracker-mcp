# Expense Tracker MCP

A Model Context Protocol (MCP) server for tracking expenses.

## Installation

### Prerequisites

- Python 3.13 or higher
- Node.js (for MCP Inspector)
- uv (Python package manager)

### Setup

1. Create a virtual environment:
```bash
python -m venv venv
```

2. Activate the virtual environment:
```powershell
.\venv\Scripts\Activate.ps1
```

3. Install uv:
```bash
pip install uv
```

4. Initialize the project:
```bash
uv init .
```

5. Install dependencies:
```bash
uv add fastmcp --active
```

## Usage

### Running the MCP Server

To run the MCP server:
```bash
uv run main.py
```

### Testing with MCP Inspector

To test the server using the MCP Inspector:
```bash
npx @modelcontextprotocol/inspector uv run main.py
```

This will start the MCP Inspector web interface at `http://127.0.0.1:6274`.

## Project Structure

```
expense-tracker-mcp/
├── main.py                 # Entry point for the MCP server
├── src/
│   └── expense_tracker_mcp/
│       ├── __init__.py
│       └── server.py       # MCP server implementation
├── pyproject.toml          # Project configuration
└── README.md               # This file
```

## Features

- Expense tracking via MCP protocol
- FastMCP integration for easy server setup
- Compatible with MCP Inspector for testing

## License

MIT