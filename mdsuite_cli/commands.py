"""Sub-commands per app. Each handler receives ``(store, args)`` and returns JSON-able data."""
from __future__ import annotations

import json
from typing import Callable, Dict


def _data(a) -> dict:
    """Body for create/update: ``--data JSON`` (or ``@file`` / ``-`` for stdin) overlaid by flags."""
    d = {}
    raw = getattr(a, "data", None)
    if raw:
        if raw == "-":
            import sys
            raw = sys.stdin.read()
        elif raw.startswith("@"):
            raw = open(raw[1:], encoding="utf-8-sig").read()
        d = json.loads(raw)
    for k, v in vars(a).items():
        if k in getattr(a, "fields", ()) and v is not None:
            d[k] = v
    return d


def _cmd(sub, name, func, help, args=(), fields=(), data=False):
    p = sub.add_parser(name, help=help)
    for flags, kw in args:
        p.add_argument(*flags if isinstance(flags, tuple) else (flags,), **kw)
    if data:
        p.add_argument("--data", metavar="JSON|@FILE|-", help="JSON body (flags override its keys)")
    p.set_defaults(func=func, fields=tuple(fields))
    return p


def A(name, **kw):
    return (name, kw)


def OPT(name, **kw):
    return (name, kw)


# ---------------------------------------------------------------- prayer
def reg_prayer(sub):
    _cmd(sub, "list", lambda s, a: s.list(a.type, a.status, a.q), "list items",
         [OPT("--type", help="topic|statement|request"), OPT("--status", help="open|answered|done"),
          OPT("-q", help="search text")])
    _cmd(sub, "today", lambda s, a: s.today(a.day), "items to pray today", [OPT("--day")])
    _cmd(sub, "get", lambda s, a: s.get(a.id), "show an item", [A("id")])
    _cmd(sub, "add", lambda s, a: s.create(_data(a)), "create an item",
         [OPT("--title"), OPT("--type"), OPT("--kind"), OPT("--reference"), OPT("--note"),
          OPT("--awaiting"), OPT("--until")],
         fields=("title", "type", "kind", "reference", "note", "awaiting", "until"), data=True)
    _cmd(sub, "update", lambda s, a: s.update(a.id, _data(a)), "edit an item",
         [A("id"), OPT("--title"), OPT("--type"), OPT("--kind"), OPT("--reference"), OPT("--note"),
          OPT("--awaiting"), OPT("--until")],
         fields=("title", "type", "kind", "reference", "note", "awaiting", "until"), data=True)
    _cmd(sub, "delete", lambda s, a: s.delete(a.id) or {"deleted": a.id}, "delete an item", [A("id")])
    _cmd(sub, "answer", lambda s, a: s.answer(a.id, a.text, a.verdict, a.on), "mark answered",
         [A("id"), A("text"), OPT("--verdict"), OPT("--on")])
    _cmd(sub, "reopen", lambda s, a: s.reopen(a.id), "reopen an item", [A("id")])
    _cmd(sub, "update-add", lambda s, a: s.add_update(a.id, a.text, a.on), "append an update",
         [A("id"), A("text"), OPT("--on")])
    _cmd(sub, "done", lambda s, a: s.mark_done(a.id, a.on), "mark done", [A("id"), OPT("--on")])
    _cmd(sub, "reorder", lambda s, a: s.reorder(a.ids), "set order", [A("ids", nargs="+")])
    _cmd(sub, "log", lambda s, a: s.log(a.month), "monthly log (YYYY-MM)", [A("month")])
    _cmd(sub, "set-log", lambda s, a: s.set_log(a.day, a.prayed, a.total), "set a day's log",
         [A("day"), A("prayed", type=int), A("total", type=int)])
    _cmd(sub, "settings", lambda s, a: s.update_settings(json.loads(a.set)) if a.set else s.settings(),
         "show/update settings", [OPT("--set", metavar="JSON")])


# ---------------------------------------------------------------- calendar
def reg_calendar(sub):
    _cmd(sub, "list", lambda s, a: s.list(a.start, a.end, a.category, a.q), "events in a period",
         [OPT("--start", help="YYYY-MM-DD"), OPT("--end", help="YYYY-MM-DD"), OPT("--category"), OPT("-q")])
    _cmd(sub, "get", lambda s, a: s.get(a.id), "show an event", [A("id")])
    flags = [OPT("--title"), OPT("--start", dest="start_"), OPT("--end", dest="end_"), OPT("--location"),
             OPT("--category"), OPT("--description"), OPT("--all-day", dest="all_day", action="store_const",
                                                           const=True)]

    def build(a):
        d = _data(a)
        for k in ("start", "end"):
            if getattr(a, k + "_", None):
                d[k] = getattr(a, k + "_")
        return d
    _cmd(sub, "add", lambda s, a: s.create(build(a)), "create an event (--start 2026-12-15T09:00)", flags,
         fields=("title", "location", "category", "description", "all_day"), data=True)
    _cmd(sub, "update", lambda s, a: s.update(a.id, build(a)), "edit an event", [A("id")] + flags,
         fields=("title", "location", "category", "description", "all_day"), data=True)
    _cmd(sub, "delete", lambda s, a: s.delete(a.id) or {"deleted": a.id}, "delete an event", [A("id")])

    def imp(s, a):
        import sys
        text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8-sig").read()
        return s.import_ics(text)
    _cmd(sub, "import-ics", imp, "import a .ics file", [A("file", help=".ics path or -")])


# ---------------------------------------------------------------- habits
def reg_habits(sub):
    _cmd(sub, "tasks", lambda s, a: s.list_tasks(a.active, a.recurrence), "list tasks",
         [OPT("--active", dest="active", action="store_const", const=True), OPT("--recurrence")])
    _cmd(sub, "task", lambda s, a: s.get_task(a.id), "show a task", [A("id")])
    tf = [OPT("--title"), OPT("--points", type=int), OPT("--recurrence"), OPT("--due")]
    ff = ("title", "points", "recurrence", "due")
    _cmd(sub, "task-add", lambda s, a: s.save_task(_data(a)), "create a task", tf, fields=ff, data=True)
    _cmd(sub, "task-update", lambda s, a: s.save_task(_data(a), a.id), "edit a task", [A("id")] + tf,
         fields=ff, data=True)
    _cmd(sub, "task-delete", lambda s, a: s.delete_task(a.id) or {"deleted": a.id}, "delete a task", [A("id")])
    _cmd(sub, "complete", lambda s, a: s.complete_task(a.id, a.on, a.undo), "complete (or --undo) a task",
         [A("id"), OPT("--on"), OPT("--undo", action="store_true")])
    for kind in ("rewards", "penalties"):
        _cmd(sub, kind, (lambda k: lambda s, a: s.list_simple(k))(kind), f"list {kind}")
    _cmd(sub, "redeem", lambda s, a: s.redeem_reward(a.id, a.on), "redeem a reward", [A("id"), OPT("--on")])
    _cmd(sub, "penalize", lambda s, a: s.apply_penalty(a.id, a.on), "apply a penalty", [A("id"), OPT("--on")])
    _cmd(sub, "adjust", lambda s, a: s.adjust(a.delta, a.note, a.on), "manual points adjustment",
         [A("delta", type=int), A("note"), OPT("--on")])
    _cmd(sub, "balance", lambda s, a: s.balance(a.before_week), "points balance", [OPT("--before-week")])
    _cmd(sub, "ledger", lambda s, a: s.ledger(a.week, a.source), "points ledger",
         [OPT("--week"), OPT("--source")])
    _cmd(sub, "weeks", lambda s, a: s.list_weeks(), "list weeks")
    _cmd(sub, "week", lambda s, a: s.get_week(a.id), "show a week (e.g. 2026-W51)", [A("id")])
    _cmd(sub, "themes", lambda s, a: s.list_themes(), "list yearly themes")
    _cmd(sub, "theme", lambda s, a: s.get_theme(a.year), "show a yearly theme", [A("year", type=int)])
    _cmd(sub, "achieve", lambda s, a: s.achieve_objective(a.year, a.objective, a.on), "achieve an objective",
         [A("year", type=int), A("objective"), OPT("--on")])


# ---------------------------------------------------------------- money
def reg_money(sub):
    _cmd(sub, "accounts", lambda s, a: s.accounts(), "list accounts")
    _cmd(sub, "account-add", lambda s, a: s.create_account(a.name, a.title), "create an account",
         [A("name"), OPT("--title")])
    _cmd(sub, "categories", lambda s, a: s.categories(), "list categories")
    _cmd(sub, "category-add", lambda s, a: s.ensure_category(a.name, a.title), "ensure a category",
         [A("name"), OPT("--title")])
    _cmd(sub, "opening", lambda s, a: s.set_opening_balance(a.account, a.year, a.amount),
         "set opening balance", [A("account"), A("year", type=int), A("amount", type=float)])
    _cmd(sub, "notes", lambda s, a: s.notes(a.account, a.year), "list notes (items + ledgers)",
         [A("account"), OPT("--year", type=int)])
    _cmd(sub, "lines", lambda s, a: s.lines(a.account, a.year, a.month), "ledger rows",
         [A("account"), A("year", type=int), OPT("--month", type=int)])
    _cmd(sub, "summary", lambda s, a: s.summary(a.account, a.year), "monthly summary",
         [A("account"), A("year", type=int)])
    _cmd(sub, "report", lambda s, a: s.report(a.account, a.year), "report by category",
         [A("account"), A("year", type=int)])
    _cmd(sub, "item-add", lambda s, a: s.create_item(a.account, _data(a)), "create a yearly item (--data)",
         [A("account"), OPT("--title"), OPT("--year", type=int), OPT("--type"), OPT("--category"),
          OPT("--amount", type=float)], fields=("title", "year", "type", "category", "amount"), data=True)
    _cmd(sub, "set-month", lambda s, a: s.set_month(a.account, a.path, a.month, a.amount, a.paid),
         "set a month's amount / paid flag",
         [A("account"), A("path"), A("month"), OPT("--amount", type=float),
          OPT("--paid", dest="paid", action="store_const", const=True)])
    _cmd(sub, "add", lambda s, a: s.add_purchase(a.account, _data(a)), "add a ledger row",
         [A("account"), OPT("--date", help="YYYY-MM-DD"), OPT("--note"), OPT("--amount", type=float),
          OPT("--group"), OPT("--category"), OPT("--income", action="store_const", const=True)],
         fields=("date", "note", "amount", "group", "category", "income"), data=True)
    _cmd(sub, "delete-row", lambda s, a: s.delete_purchase(a.account, a.path, a.index), "delete a ledger row",
         [A("account"), A("path"), A("index", type=int)])
    _cmd(sub, "delete-note", lambda s, a: s.delete_note(a.account, a.path) or {"deleted": a.path},
         "delete a note", [A("account"), A("path")])

    def file_(s, a):
        import sys
        raw = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8-sig").read()
        return s.file_lines(a.account, json.loads(raw), a.default_group, a.dry_run)
    _cmd(sub, "import", file_, "file statement lines (JSON [{date,description,amount,income?}])",
         [A("account"), A("file", help="JSON path or -"), OPT("--default-group", default="Geral"),
          OPT("--dry-run", action="store_true")])


# ---------------------------------------------------------------- bible
def reg_bible(sub):
    _cmd(sub, "books", lambda s, a: s.books(), "list books")
    _cmd(sub, "translations", lambda s, a: s.translations(), "list translations")

    def passage(s, a):
        r = s.passage(a.ref, a.translation)
        if a.text:
            return s.copy_verse(a.ref, a.translation, True)
        return r
    _cmd(sub, "read", passage, "read a passage (e.g. 'João 3.16-18')",
         [A("ref"), OPT("-t", dest="translation"), OPT("--plain", dest="text", action="store_true",
                                                         help="print as plain text")])
    _cmd(sub, "chapter", lambda s, a: s.chapter(a.book, a.chapter, a.translation), "read a chapter",
         [A("book"), A("chapter", type=int), OPT("-t", dest="translation")])
    _cmd(sub, "compare", lambda s, a: s.compare(a.ref), "compare translations", [A("ref")])
    _cmd(sub, "search", lambda s, a: s.search(a.q, a.translation, a.book, a.limit), "search the text",
         [A("q"), OPT("-t", dest="translation"), OPT("--book"), OPT("--limit", type=int, default=50)])
    _cmd(sub, "copy", lambda s, a: s.copy_verse(a.ref, a.translation, a.plain), "formatted verse for copying",
         [A("ref"), OPT("-t", dest="translation"), OPT("--plain", action="store_const", const=True)])
    _cmd(sub, "notes", lambda s, a: s.list_notes(a.folder, a.tag, a.q), "list notes",
         [OPT("--folder"), OPT("--tag"), OPT("-q")])
    _cmd(sub, "note", lambda s, a: s.get_note(a.id), "show a note", [A("id")])
    nf = [OPT("--title"), OPT("--folder"), OPT("--body"), OPT("--tags", nargs="*")]
    _cmd(sub, "note-add", lambda s, a: s.create_note(_data(a)), "create a note", nf,
         fields=("title", "folder", "body", "tags"), data=True)
    _cmd(sub, "note-update", lambda s, a: s.update_note(a.id, _data(a)), "edit a note", [A("id")] + nf,
         fields=("title", "folder", "body", "tags"), data=True)
    _cmd(sub, "note-delete", lambda s, a: s.delete_note(a.id) or {"deleted": a.id}, "delete a note", [A("id")])
    _cmd(sub, "backlinks", lambda s, a: s.backlinks(a.ref), "notes citing a verse", [A("ref")])
    _cmd(sub, "plans", lambda s, a: s.list_plans(a.all), "reading plans", [OPT("--all", action="store_true")])
    _cmd(sub, "plan", lambda s, a: s.get_plan(a.id), "show a plan", [A("id")])
    _cmd(sub, "today", lambda s, a: s.today(a.day), "today's readings", [OPT("--day")])
    _cmd(sub, "plan-add", lambda s, a: s.create_plan(_data(a)), "create a plan (--span 'gen 1-50' --pace 4/day)",
         [OPT("--title"), OPT("--span", dest="spans", action="append"), OPT("--pace"), OPT("--start")],
         fields=("title", "spans", "pace", "start"), data=True)
    _cmd(sub, "plan-delete", lambda s, a: s.delete_plan(a.id) or {"deleted": a.id}, "delete a plan", [A("id")])
    _cmd(sub, "tick", lambda s, a: s.tick_day(a.id, a.day, not a.undo), "tick a plan day",
         [A("id"), A("day"), OPT("--undo", action="store_true")])
    _cmd(sub, "mark-read", lambda s, a: s.mark_read(a.id, a.day, a.chapter), "mark a chapter read",
         [A("id"), A("day"), A("chapter")])
    _cmd(sub, "settings", lambda s, a: s.update_settings(json.loads(a.set)) if a.set else s.settings(),
         "show/update settings", [OPT("--set", metavar="JSON")])


REGISTRY: Dict[str, Callable] = {"bible": reg_bible, "calendar": reg_calendar, "habits": reg_habits,
                                 "money": reg_money, "prayer": reg_prayer}
