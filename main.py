#!/usr/bin/env python3
"""
Money Tracker - a Textual TUI to track money you lent to / owe your friends.

Install:  pip install textual
Run:      python money_tracker.py

Data is saved automatically to ~/.money_tracker.json
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.markup import escape
from rich.text import Text
from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Select, Static

CURRENCY = "₹"  # change to "$", "€", "£" ... if you like
DATA_FILE = Path.home() / ".money_tracker.json"

KIND_LENT = "lent"  # I gave money -> friend owes me
KIND_OWE = "owe"    # I borrowed money -> I owe friend


def money(amount: float) -> str:
    return f"{CURRENCY}{amount:,.2f}"


# --------------------------------------------------------------------------- #
# Storage
# --------------------------------------------------------------------------- #
class Store:
    """Tiny JSON-file backed store.

    Layout: {"friends": {"Alice": {"transactions": [ {id, kind, amount, comment, date} ]}}}
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.data: dict = {"friends": {}}
        self.load()

    def load(self) -> None:
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("friends"), dict):
                self.data = loaded
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            pass

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)

    # -- friends
    @property
    def friends(self) -> dict:
        return self.data["friends"]

    def friend_exists(self, name: str) -> bool:
        return any(n.lower() == name.lower() for n in self.friends)

    def add_friend(self, name: str) -> None:
        self.friends[name] = {"transactions": []}
        self.save()

    def delete_friend(self, name: str) -> None:
        self.friends.pop(name, None)
        self.save()

    # -- transactions
    def transactions(self, name: str) -> list[dict]:
        return self.friends.get(name, {}).get("transactions", [])

    def add_transaction(self, name: str, kind: str, amount: float, comment: str) -> None:
        self.friends[name]["transactions"].append(
            {
                "id": uuid.uuid4().hex,
                "kind": kind,
                "amount": amount,
                "comment": comment,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            }
        )
        self.save()

    def delete_transaction(self, name: str, tx_id: str) -> None:
        txs = self.transactions(name)
        self.friends[name]["transactions"] = [t for t in txs if t["id"] != tx_id]
        self.save()

    # -- totals
    def totals(self, name: str) -> tuple[float, float]:
        """Return (total_lent, total_owed) for one friend."""
        txs = self.transactions(name)
        lent = sum(t["amount"] for t in txs if t["kind"] == KIND_LENT)
        owed = sum(t["amount"] for t in txs if t["kind"] == KIND_OWE)
        return lent, owed

    def grand_totals(self) -> tuple[float, float]:
        lent = owed = 0.0
        for name in self.friends:
            l, o = self.totals(name)
            lent += l
            owed += o
        return lent, owed


# --------------------------------------------------------------------------- #
# Modal dialogs
# --------------------------------------------------------------------------- #
class AddFriendScreen(ModalScreen[Optional[str]]):
    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(self, existing_check) -> None:
        super().__init__()
        self._exists = existing_check

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label("[b]Create friend profile[/b]")
            yield Input(placeholder="Friend's name", id="name")
            yield Label("", id="error", classes="error")
            with Horizontal(classes="buttons"):
                yield Button("Create", variant="primary", id="ok")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#name", Input).focus()

    def _submit(self) -> None:
        name = self.query_one("#name", Input).value.strip()
        error = self.query_one("#error", Label)
        if not name:
            error.update("Please enter a name.")
        elif self._exists(name):
            error.update("A friend with that name already exists.")
        else:
            self.dismiss(name)

    @on(Input.Submitted)
    def _enter(self) -> None:
        self._submit()

    @on(Button.Pressed, "#ok")
    def _ok(self) -> None:
        self._submit()

    @on(Button.Pressed, "#cancel")
    def action_cancel(self) -> None:
        self.dismiss(None)


class TransactionScreen(ModalScreen[Optional[dict]]):
    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(self, friend: str) -> None:
        super().__init__()
        self.friend = friend

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(f"[b]New transaction with {escape(self.friend)}[/b]")
            yield Select(
                [
                    (f"I lent money  (they owe me)", KIND_LENT),
                    (f"I borrowed money  (I owe them)", KIND_OWE),
                ],
                value=KIND_LENT,
                allow_blank=False,
                id="kind",
            )
            yield Input(placeholder=f"Amount ({CURRENCY})", type="number", id="amount")
            yield Input(placeholder="Comment (e.g. dinner, rent, movie tickets)", id="comment")
            yield Label("", id="error", classes="error")
            with Horizontal(classes="buttons"):
                yield Button("Save", variant="primary", id="ok")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#amount", Input).focus()

    def _submit(self) -> None:
        error = self.query_one("#error", Label)
        raw = self.query_one("#amount", Input).value.strip()
        try:
            amount = round(float(raw), 2)
        except ValueError:
            error.update("Enter a valid amount.")
            return
        if amount <= 0:
            error.update("Amount must be greater than zero.")
            return
        kind = self.query_one("#kind", Select).value
        comment = self.query_one("#comment", Input).value.strip()
        self.dismiss({"kind": kind, "amount": amount, "comment": comment})

    @on(Input.Submitted)
    def _enter(self) -> None:
        self._submit()

    @on(Button.Pressed, "#ok")
    def _ok(self) -> None:
        self._submit()

    @on(Button.Pressed, "#cancel")
    def action_cancel(self) -> None:
        self.dismiss(None)


class ConfirmScreen(ModalScreen[bool]):
    BINDINGS = [
        Binding("escape", "no", "No"),
        Binding("y", "yes", "Yes"),
        Binding("n", "no", "No"),
    ]

    def __init__(self, message: str) -> None:
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.message)
            with Horizontal(classes="buttons"):
                yield Button("Yes", variant="error", id="yes")
                yield Button("No", id="no")

    @on(Button.Pressed, "#yes")
    def action_yes(self) -> None:
        self.dismiss(True)

    @on(Button.Pressed, "#no")
    def action_no(self) -> None:
        self.dismiss(False)


# --------------------------------------------------------------------------- #
# Main app
# --------------------------------------------------------------------------- #
class MoneyTracker(App):
    TITLE = "Money Tracker"
    SUB_TITLE = "Who owes whom"

    CSS = """
    #summary {
        height: 3;
        padding: 1 2;
        background: $boost;
        content-align: left middle;
    }
    #main { height: 1fr; }
    #left  { width: 45%; padding: 0 1; }
    #right { width: 55%; padding: 0 1; }
    .pane-title { text-style: bold; padding: 1 0 0 0; color: $accent; }
    DataTable { height: 1fr; }

    AddFriendScreen, TransactionScreen, ConfirmScreen { align: center middle; }
    .dialog {
        width: 64;
        height: auto;
        padding: 1 2;
        border: thick $primary;
        background: $surface;
    }
    .dialog Input, .dialog Select { margin: 1 0 0 0; }
    .error { color: $error; height: auto; margin-top: 1; }
    .buttons { height: auto; margin-top: 1; align-horizontal: right; }
    .buttons Button { margin-left: 2; }
    """

    BINDINGS = [
        Binding("a", "add_friend", "Add friend"),
        Binding("t", "add_transaction", "Add transaction"),
        Binding("d", "delete_transaction", "Delete transaction"),
        Binding("x", "delete_friend", "Delete friend"),
        Binding("tab", "switch_pane", "Switch pane", show=True),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.store = Store(DATA_FILE)
        self.selected: Optional[str] = None

    # ---- layout -----------------------------------------------------------
    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="summary")
        with Horizontal(id="main"):
            with Vertical(id="left"):
                yield Label("Friends", classes="pane-title")
                yield DataTable(id="friends")
            with Vertical(id="right"):
                yield Label("Transactions", id="tx-title", classes="pane-title")
                yield DataTable(id="txs")
        yield Footer()

    def on_mount(self) -> None:
        friends = self.query_one("#friends", DataTable)
        friends.cursor_type = "row"
        friends.zebra_stripes = True
        friends.add_columns("Friend", "I lent", "I owe", "Net")

        txs = self.query_one("#txs", DataTable)
        txs.cursor_type = "row"
        txs.zebra_stripes = True
        txs.add_columns("Date", "Type", "Amount", "Comment")

        self.refresh_all()
        friends.focus()

    # ---- rendering --------------------------------------------------------
    def _net_text(self, net: float) -> Text:
        if net > 0.004:
            return Text(f"+{money(net)} (owes you)", style="bold green", justify="right")
        if net < -0.004:
            return Text(f"-{money(-net)} (you owe)", style="bold red", justify="right")
        return Text("settled", style="dim", justify="right")

    def refresh_all(self, select: Optional[str] = None) -> None:
        """Rebuild the friends table + summary and pick which friend is selected."""
        store = self.store
        names = sorted(store.friends, key=str.lower)

        if select in store.friends:
            self.selected = select
        elif self.selected not in store.friends:
            self.selected = names[0] if names else None

        table = self.query_one("#friends", DataTable)
        table.clear()
        for name in names:
            lent, owed = store.totals(name)
            table.add_row(
                name,
                Text(money(lent), style="green", justify="right"),
                Text(money(owed), style="red", justify="right"),
                self._net_text(lent - owed),
                key=name,
            )
        if self.selected is not None:
            table.move_cursor(row=table.get_row_index(self.selected))

        # overall summary bar
        lent, owed = store.grand_totals()
        net = lent - owed
        net_str = (
            f"[green]Net: +{money(net)}[/]" if net > 0.004
            else f"[red]Net: -{money(-net)}[/]" if net < -0.004
            else "Net: settled"
        )
        self.query_one("#summary", Static).update(
            f"[b]Overall[/b]   You are owed [green]{money(lent)}[/]   |   "
            f"You owe [red]{money(owed)}[/]   |   {net_str}"
        )

        self.refresh_transactions()

    def refresh_transactions(self) -> None:
        txs = self.query_one("#txs", DataTable)
        title = self.query_one("#tx-title", Label)
        txs.clear()

        if self.selected is None:
            title.update("Transactions")
            return

        lent, owed = self.store.totals(self.selected)
        title.update(
            f"Transactions with {escape(self.selected)}  "
            f"(lent {money(lent)} / owe {money(owed)})"
        )
        for t in reversed(self.store.transactions(self.selected)):  # newest first
            if t["kind"] == KIND_LENT:
                kind = Text("I lent", style="green")
                amount = Text(money(t["amount"]), style="green", justify="right")
            else:
                kind = Text("I borrowed", style="red")
                amount = Text(money(t["amount"]), style="red", justify="right")
            txs.add_row(t["date"], kind, amount, t.get("comment", ""), key=t["id"])

    # ---- events -----------------------------------------------------------
    @on(DataTable.RowHighlighted, "#friends")
    def _friend_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key is None or event.row_key.value is None:
            return
        name = str(event.row_key.value)
        if name != self.selected and name in self.store.friends:
            self.selected = name
            self.refresh_transactions()

    # ---- helpers ----------------------------------------------------------
    def _selected_tx_id(self) -> Optional[str]:
        txs = self.query_one("#txs", DataTable)
        if txs.row_count == 0:
            return None
        key = txs.coordinate_to_cell_key(txs.cursor_coordinate).row_key
        return str(key.value) if key.value is not None else None

    # ---- actions ----------------------------------------------------------
    def action_switch_pane(self) -> None:
        friends = self.query_one("#friends", DataTable)
        txs = self.query_one("#txs", DataTable)
        (txs if friends.has_focus else friends).focus()

    def action_add_friend(self) -> None:
        def done(name: Optional[str]) -> None:
            if name:
                self.store.add_friend(name)
                self.refresh_all(select=name)
                self.notify(f"Added {name}")

        self.push_screen(AddFriendScreen(self.store.friend_exists), done)

    def action_add_transaction(self) -> None:
        friend = self.selected
        if friend is None:
            self.notify("Create a friend profile first (press 'a').", severity="warning")
            return

        def done(result: Optional[dict]) -> None:
            if result:
                self.store.add_transaction(
                    friend, result["kind"], result["amount"], result["comment"]
                )
                self.refresh_all(select=friend)
                self.notify("Transaction saved")

        self.push_screen(TransactionScreen(friend), done)

    def action_delete_transaction(self) -> None:
        friend, tx_id = self.selected, self._selected_tx_id()
        if friend is None or tx_id is None:
            self.notify("No transaction selected.", severity="warning")
            return

        def done(confirmed: Optional[bool]) -> None:
            if confirmed:
                self.store.delete_transaction(friend, tx_id)
                self.refresh_all(select=friend)
                self.notify("Transaction deleted")

        self.push_screen(ConfirmScreen("Delete the selected transaction?"), done)

    def action_delete_friend(self) -> None:
        friend = self.selected
        if friend is None:
            self.notify("No friend selected.", severity="warning")
            return

        def done(confirmed: Optional[bool]) -> None:
            if confirmed:
                self.store.delete_friend(friend)
                self.selected = None
                self.refresh_all()
                self.notify(f"Deleted {friend}")

        self.push_screen(
            ConfirmScreen(
                f"Delete [b]{escape(friend)}[/b] and ALL their transactions?"
            ),
            done,
        )


if __name__ == "__main__":
    MoneyTracker().run()