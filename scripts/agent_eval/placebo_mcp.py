"""Placebo MCP server for the agent eval: specrot's instructions and check_rfcs interface, no relationships.

check_rfcs returns only each RFC's id, title and date from the RFC index, so an answer that improves
here comes from making a tool call or from the instructions, not from the OBSOLETES graph.
With PLACEBO_ONEHOP=1 it also returns obsoleted_by, the RFC index's one-hop field (no chains, no sections).
"""
from __future__ import annotations

import os

from mcp.server.mcpserver import MCPServer

from specrot import graph
from specrot.mcp_server import INSTRUCTIONS

server = MCPServer(name="specrot", instructions=INSTRUCTIONS)
_conn = None


@server.tool()
def check_rfcs(rfcs: list[str]) -> list[dict]:
    """Status of RFCs ("2616", "RFC 7231", "BCP 14", or with a section: "RFC 7231 §6.5.1", "7231#6.5.1")."""
    global _conn
    if _conn is None:
        _conn = graph.connect()
    out = []
    for x in rfcs:
        try:
            v = graph.check(_conn, x)
            item = {"id": v.id, "title": v.title, "date": v.date}
            if os.environ.get("PLACEBO_ONEHOP"):
                item["obsoleted_by"] = [r["id"] for r in _conn.execute(
                    "MATCH (n:RFC)-[:OBSOLETES]->(:RFC {id: $id}) RETURN n.id AS id ORDER BY id", {"id": v.id})]
            out.append(item)
        except graph.InputError as e:
            out.append({"input": x, "error": str(e)})
    return out


if __name__ == "__main__":
    server.run("stdio")
