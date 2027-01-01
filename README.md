# ram-rent

**Every app pays rent for the RAM it holds. One command prints the bill.** Rent is what that much RAM costs in a shop, once, not per month. On my Mac my coding agents held 1.77 GB, and Chrome held 1.29 GB.

[Activity Monitor](https://support.apple.com/guide/activity-monitor/welcome/mac) lists processes one by one. ram-rent adds up each app with all its helpers, and counts your coding agents.

![The bill of one Mac: apps owe $51.46, led by Google Chrome with $17.68, and 7 copies of the Chromium browser engine are running](assets/hero.png)

The picture is a real bill of my Mac on December 25, 2026. `python3 scripts/snapshot.py --draw` draws it again from [the saved reading](docs/data/this_mac.json).

The same in 21 seconds:

https://github.com/user-attachments/assets/0b703f22-0a70-4c81-838f-b3a8b71fcddc

If this is useful to you, a star helps other people find it.

**One number to check:** the bill charges $13.72 per GB. That is $439 for a 32 GB kit, divided by 32. `npx github:vanthienha199/ram-rent prices` prints it with the date and the link. No terminal? [This page](https://vanthienha199.github.io/ram-rent/) shows the bill and does the sum for one app.

## Run it

You need Node, git and Python 3.9 or newer. There is nothing to install first: npx fetches the program and runs it.

```bash
npx github:vanthienha199/ram-rent
```

No admin rights, no dependencies. It is measured on a Mac. Linux and Windows are not yet tried on a real computer. To install it without Node and git, on macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/vanthienha199/ram-rent/main/install.sh | bash
```

[Read the script first](install.sh). `ram-rent uninstall` removes it. With npx, add the words of the table at the end, for example `npx github:vanthienha199/ram-rent card`.

## What one bill showed

**7 copies of the Chromium browser engine were running**: three separate Chromes, 1Password, Slack, Visual Studio Code and Zoom. Chrome was the largest single line. But my coding agents, their MCP helpers and what they started were 312 programs. Together they held 1.77 GB of RAM, and Chrome held 1.29 GB.

![ram-rent in the terminal](assets/demo.gif)

| Command | What it does |
|---|---|
| `ram-rent` | The bill. `--all` shows every tenant |
| `ram-rent card` | The bill as a picture. `--no-names` leaves out all app names |
| `ram-rent evict` | Asks the app with the highest rent to quit, after you type `y`. Or name one: `evict slack` |
| `ram-rent --price ddr4` | Another price: `ddr5`, `ddr4`, `ddr5-eur`, `apple`, or your own, like `9.50` |
| `ram-rent row` | One line for the table below |
| `ram-rent --json` | The bill for scripts |

## What is on the bill

- **IN RAM** is what an app and all its helpers hold right now. This pays rent.
- **STORED** did not fit: the system squeezed it or moved it to the disk. No rent. My apps had 3.75 GB in RAM and 36.7 GB stored, on a Mac with 16 GB.
- **RENT** is what that much RAM costs in a shop: $13.72 per GB, from [a $439 kit of 32 GB](https://www.tomshardware.com/pc-components/ram/ram-price-index-2026-lowest-price-on-ddr5-and-ddr4-memory-of-all-capacities), read on December 21, 2026. Once, not per month. The word rent is the joke. The numbers are measured.

## What it reads

The list of running programs, their memory, their place on the disk, and their start arguments. Arguments can hold secrets, so they are only compared with a few fixed patterns. They are never printed or saved.

## What it never does

- It never forces an app to stop. `evict` sends a normal request to quit, and the app may refuse. The system, coding agents and your own terminal are never asked. An app you do ask to quit may close what runs inside it, such as an agent in the terminal of an editor.
- It never sends anything. There is no network code. The price list is a file with dates and links.
- It never puts an app that is not on the [public list](ramrent/data/apps.csv) into a picture by name.

## How it measures

On a Mac, `top` shows graphics that were moved out of RAM as if they were still there. So ram-rent asks Apple's `footprint` tool about your bigger programs again. In one reading the sum for all programs was 6.88 GB without that step, and 5.05 GB with it.

In [one reading](docs/data/compare.csv), RAM and STORED of my own programs together matched what the kernel says for each of them within 0.1%. IN RAM alone was about twice another counter of macOS, anonymous memory in `vm_stat`: 5.05 GB against 2.56 GB for all programs. So the rent may be too high. What we know and what we do not know is in [docs/method.md](docs/method.md).

## Limits

- It is one moment. Run it twice and the numbers differ.
- Tried on one Mac so far, M4 with macOS 15.5. **Linux and Windows are written, but tested with made-up data only.** If you run it there, [tell me](https://github.com/vanthienha199/ram-rent/issues) what it says.
- Memory that belongs to no single program is on nobody's bill.
- Closing an app does not free exactly its line. Others may take the space at once.

## Add yours

An app is missing, or RAM costs something else in your country? Both lists are plain text, and one line is enough: [apps.csv](ramrent/data/apps.csv) and [prices.csv](ramrent/data/prices.csv). [How](CONTRIBUTING.md).

| Computer | Memory | In RAM | Stored | Chromium copies | Agents, both parts | Highest rent | Anything special |
|---|---|---|---|---|---|---|---|
| Apple M4, macOS | 16 GB | 3.75 GB | 36.7 GB | 7 | 11.0 GB | Google Chrome 1.29 GB | Many AI agents at once |

## Questions

**Is unused RAM not wasted RAM?** For caches the system can drop at any time, yes. Those are not on the bill.

**You cannot put a DDR5 kit into a Mac. Why that price?** It stands for what RAM is worth today. `--price apple` uses Apple's own upgrade price, $25 per GB.

**Is Chromium bad?** No. But every copy brings its own memory, and it is easy to run several without knowing.

**Is this new?** The joke is not. [ramlord](https://github.com/stef-al/ramlord) does it for Windows, with a pixel tower. ram-rent shares no code with it. It adds macOS, the count of browser copies, and lines for coding agents.

**Was AI used to build it?** Yes. The numbers were checked against Apple's own tools on a real Mac, and the tests are in the repository.

## Credits

The pictures in this repository are drawn with [DejaVu Sans and DejaVu Sans Mono](https://dejavu-fonts.github.io/), under the [DejaVu fonts license](https://dejavu-fonts.github.io/License.html) (Bitstream Vera terms). The scripts that draw them read the fonts from your computer. A card you make with `ram-rent card` uses the fonts your computer picks.

## License

[MIT](LICENSE), Ha Le. Security: [SECURITY.md](SECURITY.md).
