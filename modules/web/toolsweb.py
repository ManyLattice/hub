"""POST /api/tools/grant and /api/tools/revoke: the owner gives a session a tool or takes it back from the page (Settings ->
Plugins "Give to a session…", a plugin's panel), as hub tools grant / revoke in the terminal. The core decides."""


def give_or_take(web, path, name, tool, catalog):
    grant = path == "/api/tools/grant"
    if not isinstance(tool, str) or not tool:
        return 400, web.t("web.srv.tool_missing")
    if grant and tool not in catalog:
        return 409, web.t("web.srv.tool_not_in_catalog", tool=tool)
    code, out = web.put_decided("tools.granted" if grant else "tools.revoked", name, {"tool": tool})
    if out != "ok":
        return code, out
    said = web.t("web.srv.tool_granted" if grant else "web.srv.tool_revoked", tool=tool, name=name)
    return code, {"ok": True, "text": said}
