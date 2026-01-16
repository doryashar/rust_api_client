"""RustDesk MCP Server - Model Context Protocol server for RustDesk remote desktop control.

This package provides an MCP server that exposes RustDesk client functionality
as MCP tools, enabling AI assistants to control remote desktops.
"""

from rustdesk_client.mcp.server import mcp

__all__ = ["mcp"]
