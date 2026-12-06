# 💸 Money Tracker

A fast, keyboard-driven **terminal app** for keeping track of money you lend to friends and money you owe them. Built with Python and [Textual](https://github.com/Textualize/textual).

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Built with Textual](https://img.shields.io/badge/built%20with-Textual-purple)

<!-- Add a screenshot or GIF of the app here: -->
<!-- ![Money Tracker screenshot](docs/screenshot.png) -->

## Features

- 👤 **Friend profiles**: one profile per friend
- 📊 **Separate totals per friend**: total lent, total owed, and net balance (*owes you*, *you owe* or *settled*)
- 🧾 **Overall summary**: what you're owed, what you owe, and your net across everyone
- 💬 **Comments on every transaction**: remember what each one was for (dinner, rent, tickets...)
- 🏷️ **Tags**: label friends (`college`, `roommate`, `work`) and filter the list by tag
- 🗑️ **Delete** friends or single transactions, with a confirmation step
- 💾 **Auto-saved**: your data is stored locally in a simple JSON file

## Installation

### Option 1: pip (needs Python 3.9+ and Git)

```bash
pip install git+https://github.com/YOUR_USERNAME/money-tracker.git
```

Then run:

```bash
money-tracker
```

Tip: [`pipx`](https://pipx.pypa.io) keeps command-line apps isolated:

```bash
pipx install git+https://github.com/YOUR_USERNAME/money-tracker.git
```

### Option 2: Windows executable

Download `MoneyTracker.exe` from the [Releases](https://github.com/YOUR_USERNAME/money-tracker/releases) page and run it from **Windows Terminal** or **PowerShell**. No Python needed.

### Option 3: Run from source

```bash
git clone https://github.com/YOUR_USERNAME/money-tracker.git
cd money-tracker
pip install textual
python money_tracker.py
```

## Usage

1. Press **`a`** to create a friend profile.
2. With the friend highlighted, press **`t`** to add a transaction:
   - **I lent money**: they owe you
   - **I borrowed money**: you owe them
   - Enter the amount and an optional comment.
3. Press **`g`** to add tags to a friend, and **`f`** to filter the list by tag.
4. The friends table shows each person's **lent**, **owed** and **net** totals. The right pane lists their transactions, newest first.

### Keyboard shortcuts

| Key | Action |
|---|---|
| `a` | Add friend |
| `t` | Add transaction for the selected friend |
| `d` | Delete the highlighted transaction |
| `x` / `Delete` | Delete the selected friend (and all their transactions) |
| `g` | Edit the selected friend's tags |
| `f` | Filter friends by tag |
| `Tab` | Switch between the friends and transactions panes |
| `↑` / `↓` | Move through rows |
| `Esc` | Close a dialog |
| `q` | Quit |

### Recording repayments

There is no separate "repayment" type. When a friend pays you back, add an **I borrowed money** entry for that amount with the comment "repaid" (and the reverse if you pay them back). The **net** balance will be correct.

## Where is my data?

Everything is saved to a single file in your home folder:

| OS | Location |
|---|---|
| Windows | `C:\Users\<you>\.money_tracker.json` |
| macOS / Linux | `~/.money_tracker.json` |

Back this file up to keep your records safe. To move to a new computer, copy it across.

## Changing the currency

The default symbol is `₹`. Edit the `CURRENCY` constant near the top of `money_tracker.py`:

```python
CURRENCY = "$"
```

## Building the executable yourself

```bash
pip install textual pyinstaller
python -m PyInstaller --onefile --name MoneyTracker --collect-all textual --collect-all rich money_tracker.py
```

The result is in the `dist/` folder. PyInstaller builds only for the OS it runs on, so build on Windows for a Windows `.exe`, on macOS for a Mac app, and so on.

## Contributing

Bug reports and pull requests are welcome. Please open an issue first to discuss larger changes.

## License

Add a license file before sharing widely (for example [MIT](https://choosealicense.com/licenses/mit/)), then name it here.
