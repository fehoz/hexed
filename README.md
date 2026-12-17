# hexed
Open any file read-only in hexed and read its bytes as an offset column, a hex column and an ASCII column.

I wrote it because I kept reaching for `xxd | less` just to peek at a file header, and wanted something with a scroll bar and a search box instead. It never writes to the file you open, so it is safe to point at things you care about.

## What you get

- Three columns per row: the offset in hex, the bytes in hex, and a printable-ASCII rendering where unprintable bytes show as dots.
- Paged loading. Only one page (256 rows) is read from disk at a time, so a multi-gigabyte disk image opens as fast as a tiny text file.
- Bytes per row of 8, 16, 24 or 32, switchable on the fly.
- Go-to-offset, accepting decimal (`4096`) or hex with a prefix (`0x1000`).
- Search for hex bytes (`de ad be ef`, `deadbeef`, `0xde,0xad`) or for plain text, with wrap-around when it reaches the end.
- The matching byte is highlighted in yellow after a jump or a search hit.

## Running it

hexed runs on Python 3.8 or later, as long as the Tk bindings are present. Windows and macOS installers include Tk already. On Debian or Ubuntu run:

```
sudo apt install python3-tk
```

Then, from a checkout:

```
python3 app.py
```

If you would rather not clone anything, grab `hexed.pyz` from the Releases page and run:

```
python3 hexed.pyz
```

## Keyboard

| Keys | Action |
| --- | --- |
| Ctrl+O | Choose a file to open |
| Ctrl+G | Jump into the Go to box |
| Ctrl+F | Jump into the Find box |
| Enter in Find | Search from the start of the file |
| F3 | Find the next match after the last one |
| Page Down | Next page |
| Page Up | Previous page |

Enter inside the Go to box performs the jump.

## Searching in detail

The two radio buttons next to the Find box decide how your query is read. In `hex` mode the text is stripped of spaces, commas and `0x` prefixes, and what remains must be an even number of hex digits. In `text` mode the query is encoded as UTF-8 and matched byte for byte, so searching for an accented letter looks for its two-byte encoding.

Searches stream through the file in one-megabyte blocks, overlapping each block by the length of the needle so that a match straddling a boundary is not missed. A search over a very large file will pause the window while it runs; there is no cancel button yet.

## Reading the display

The header line above the rows lists the column number of each byte in hex, so the position of any byte is the row offset plus its column. A row such as `000001f0  48 65 6c 6c 6f  Hello` therefore starts at byte 496 and the `6c` in the fourth column sits at 0x1f3.

The ASCII column only treats the printable range from space to tilde as text. Everything else, including newlines, tabs and the high bytes used by UTF-8, is drawn as a dot. If a file looks like gibberish with a few readable words scattered through it, you are probably looking at a compressed or binary format with embedded strings, and hexed is a decent way to find them.

## Tips

- Open a PNG and you will see `89 50 4e 47` at offset zero, which is the signature viewers use to recognise the format.
- Search in text mode for a word to find where a string lives inside an executable, then read the bytes around it.
- Use Go to with a multiple of your bytes-per-row value to land exactly at the start of a row.

## Where data lives

hexed keeps nothing between sessions. The helper that creates `~/.config/hexed/` (or `%APPDATA%\hexed` on Windows) exists for future settings, and today the folder stays empty.

## Limits you should know about

- There is no editing. This is deliberate for now, and a patching mode would need careful undo handling.
- Selection is plain Tk text selection, so you can copy rows as they appear, but you cannot select by byte range and copy as a C array.
- Changing the bytes-per-row setting returns you to the top of the page you were on, not the exact byte.
- Files that are modified by another program while open are not noticed until you reopen them.
- Very wide windows are not reflowed automatically; use the bytes-per-row box instead.
- Tk's text widget is not a real virtual list, so each page is rebuilt in full when you move. That is quick at 256 rows, and the reason the page size is not larger.

## Questions people ask

**Can it open a device such as `/dev/sda`?** It uses ordinary file reads and the size from the filesystem, so character devices that report a size of zero will show as empty. Regular files and disk images are fine.

**Why does the status bar say page 3 of 40?** A page is 256 rows, so with 16 bytes per row each page covers 4096 bytes.

**Is the file locked while it is open?** No. hexed opens the file only for the moment it needs to read a page, then closes it again.

**What about big-endian or little-endian interpretation?** Not here. It shows raw bytes only.

## Roadmap

- A data inspector panel showing the selected bytes as integers and floats.
- Copy as hex string or C array.
- A cancel button for long searches.
- Remembering the last opened folder.
- Optional comparison of two files side by side.

## License

MIT. Do what you like, and keep the notice if you redistribute it.
