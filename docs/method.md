# How ram-rent measures

Everything here was tried on one Mac: Apple M4, 16 GB memory, macOS 15.5, on December 25, 2026. It was busy and short of memory. The reading in the README is in [data/this_mac.json](data/this_mac.json).

## 1. What a program holds

macOS keeps one number per program, the physical memory footprint. Activity Monitor shows it as "Memory". It has two parts: memory in RAM, and memory that macOS squeezed or moved to the disk. ram-rent charges for the first part only.

`top` shows both numbers for every program, as MEM and CMPRS. The obvious way is MEM minus CMPRS. **That is wrong for graphics.** `top` does not put pictures, windows and video frames that were moved out into CMPRS, so they look as if they were still in RAM. Apple's `footprint` tool does count them as moved out.

So ram-rent asks twice: `top` for all programs, then `footprint` for your own programs that seem to hold 16 MB or more. In the reading in [data/compare.csv](data/compare.csv) this lowered the sum from 6.88 to 5.05 GB. `footprint` needs admin rights for programs of other users, so the number for "programs of macOS" is an upper limit.

## 2. Compared with other counters

`scripts/compare.py`, readings in [data/compare.csv](data/compare.csv):

| ram-rent | GB | Second source | GB | Differs |
|---|---|---|---|---|
| your programs, RAM + STORED | 43.79 | each one asked alone (`proc_pid_rusage`) | 43.81 | -0.1% |
| all programs, IN RAM | 5.05 | anonymous memory in RAM (`vm_stat`) | 2.56 | +98% |
| all programs, STORED | 41.86 | memory in the compressor and swap (`vm_stat`) | 48.74 | -14% |

The last two do not agree. What we know about it:

- **IN RAM.** `vm_stat` does not count page tables as anonymous memory. They are the lists that say where the memory of a program is. We think most of the remaining difference is graphics, and programs of macOS that could not be asked twice. We did not prove that part.
- **STORED.** We think the compressor also holds memory that belongs to no single program. ram-rent does not put it on anybody's bill.

A test also starts a program that fills 200 MB with random bytes and expects to find 199 to 230 MB.

## 3. Who is who

The rules are at the top of [ramrent/tenants.py](../ramrent/tenants.py). First match wins: a coding agent, an app with all its helpers, an MCP helper, a program an agent has started, a known program, the system, everything else.

- **MCP helpers** are script runners with the word `mcp` in their first arguments, and programs with `mcp` in their name. A helper counts as left over when no agent, app or terminal is above it any more.
- **Web pages of Safari** run in helpers of the system. macOS is asked which app they work for. That call is not documented by Apple. When it is missing, they count as the system.
- A browser app that an agent opens stays on the browser's own line. A browser that is a bare program, not an app and not on the list, counts as started by the agent.

## 4. Copies of Chromium

A program built on Chromium starts helpers with an argument such as `--type=renderer`. ram-rent looks for those helpers and climbs to the program that started them. Each such program is one copy. Two Chrome windows of one running Chrome are one copy. A second Chrome with its own data folder is another copy. An app that ships the engine but does not run it now is not counted.

"Copy" means a running engine with its own processes. Program code that is loaded from a file can be shared in RAM. On macOS ram-rent does not charge for such code.

## 5. The price

[prices.csv](../ramrent/data/prices.csv) holds a price, a size, a date and a link per row. The first row is used unless you choose. Memory is sold in units of 1,073,741,824 bytes, called GB on the box, and ram-rent counts the same way.

The memory of a Mac is not a kit from a shop. The shop price stands for what memory is worth today. `--price apple` uses what Apple asks for 8 GB more in a new MacBook Air.

## 6. Linux and Windows

- **Linux:** Pss and SwapPss from `smaps_rollup`. Pss splits shared memory between the programs that share it, and it includes loaded files, so it means a bit more than the macOS number. For programs of other users only `status` is open, which leaves loaded files out.
- **Windows:** private working set for RAM, and private bytes minus that for STORED. Windows does not say how much of the second part is squeezed, on the disk, or was never used, so it is an upper limit.

Both were tested with made-up data only. No real machine has run them yet.

## What is not proved

- One Mac, one macOS version.
- The bill is one moment. Two readings give different numbers.
- Programs start and end while ram-rent counts. The reading takes a few seconds.
- Closing an app does not free exactly what its line says. Other programs may take the space at once.
