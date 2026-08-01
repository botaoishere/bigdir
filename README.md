# bigdir

Find what is eating your disk, as a ranked bar chart in your terminal, for developers on any OS.

## Why this exists

Your drive is full, you have eleven projects, and every one of them has a `node_modules` that could be anywhere from 200MB to 9GB. The file explorer will not tell you folder sizes without clicking each one, `du -sh *` does not exist on Windows, and WinDirStat is a download. This is one stdlib-only Python file that walks a tree, ranks the immediate children by size, and prints bars so the answer is obvious in one glance.

## Install

One file, no dependencies, Python 3.8 or newer.

```bash
curl -O https://raw.githubusercontent.com/jamalishere/bigdir/main/bigdir.py
```

## Usage

```bash
python bigdir.py                       # rank the current directory
python bigdir.py C:\Users\me\AppData   # rank somewhere else
python bigdir.py . -n 10               # top 10 only
python bigdir.py . --files --min 100MB # biggest individual files, over 100MB
python bigdir.py . --json              # machine readable
```

Real output:

```
$ python bigdir.py C:\Users\me\AppData\Local -n 12

C:\Users\me\AppData\Local

Docker\                      26.9 GB   19.0%  █████▍
WarThunder\                  25.3 GB   17.8%  █████
Packages\                    23.1 GB   16.3%  ████▋
NVIDIA\                      10.2 GB    7.2%  ██▏
Google\                       8.8 GB    6.2%  █▊
CapCut\                       8.8 GB    6.2%  █▊
npm-cache\                    5.5 GB    3.9%  █▏
Microsoft\                    4.8 GB    3.4%  █
Roblox\                       3.8 GB    2.7%  ▉
Programs\                     3.0 GB    2.1%  ▋
Downloaded Installations\     2.8 GB    2.0%  ▋
BraveSoftware\                1.6 GB    1.1%  ▍

142 GB total  ·  527,929 files  ·  25.3s  ·  105 more row(s) hidden  ·  6 unreadable
```

`--files` switches from folders to individual files, ranked across the whole tree:

```
$ python bigdir.py ./npm-cache --files -n 3 --min 1MB

…are\workerd-windows-64\bin\workerd.exe    86.4 MB    1.5%  ▌
…21b88be6333e69a18c3f05757367606366c2e     144 MB    2.6%  ▊
…10a0436f0f025b0dce677719fdd94de728940     138 MB    2.5%  ▊

5.5 GB total  ·  156,819 files  ·  6.3s  ·  430 more row(s) hidden
```

## Why not du

- `du` is not on Windows, and the PowerShell equivalent is a four line `Measure-Object` pipeline you will not remember.
- No install, no package manager, no admin prompt. It is one file you can paste onto a locked down box or a container.
- Percentages and bars, so you see the shape instead of doing arithmetic on a column of numbers.
- Symlinks, junctions and reparse points are skipped rather than followed, so it cannot walk in a circle or double count a linked folder.
- Unreadable directories are counted, not fatal, and the count is printed so you know the total is short.

## License

MIT.
