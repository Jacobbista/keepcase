# How Keepcase works

Keepcase turns a film into a 1080p Blu-ray with a menu, then burns it. It runs on Windows. The interface is a web page, shown in a window of its own and served by a small Python program to this computer only.

## Building the program

```
python3 app/build.py
```

This works on Linux too. It downloads what it needs into `app/.cache` and compares it with known checksums. The first run needs an internet connection.

It writes two files to `dist/`:

- `Keepcase-<version>-windows.zip` is the whole program.
- `Keepcase-<version>-update-<code>.zip` holds only the `app` folder. A program that is already installed uses it to update itself. The code changes when Python, FFmpeg or the launcher change. In that case the new version has to be downloaded whole.

## The files

| File | What it does |
|---|---|
| `app/ui/*.js`, `app/ui/style.css`, `app/ui/index.html` | the interface |
| `app/ui/text-en.js` and the others | every text of the interface, one file for each language. The words on the disc’s menus are in `app/menus.py` |
| `app/assets/sample.mkv` | the short film to try the program with |
| `app/server.py` | connects the interface to the rest, keeps the projects, runs the long jobs |
| `app/media.py` | reads the films, converts video, sound and subtitles |
| `app/menus.py` | draws the menus, the same in the preview and on the disc |
| `app/author.py` | puts the disc together |
| `app/windows.py`, `app/pick.py`, `app/burn.ps1` | Windows file dialogs, burning, checking the disc |
| `app/update.py` | looks for new versions on GitHub and downloads them |
| `app/launcher.c` | `Keepcase.exe`, which starts the program and puts a downloaded update in place |
| `app/build.py` | makes the Windows package |
| `installer/keepcase.iss` | makes the installer from that package, with Inno Setup |
| `app/assets` | fonts, music, moving backgrounds, icon |

## From the film to the disc

1. The first time, the program asks for the language. Then the first page shows what you can make and the saved projects.
2. The Film page reads the video and finds chapters, audio tracks and subtitles. If the film has no chapters, some are made at regular intervals.
3. The Menu page changes the look of the menu. The Try it page works like the remote of a player.
4. The Burn page shows the burner, the disc and the expected time. Before writing, it asks for confirmation and says what is on the disc now.
5. The film is converted and the disc image is made. The image is written with the burning service of Windows, then the disc is read back and compared with it.

"Create an ISO file" stops after the image and saves it where you choose. The project remembers where the file is and recognizes it by its size and pieces of its content. If nothing changed in the project, burning it skips the conversion. If the file was moved, the last page asks where it is now. An existing Blu-ray image can also be burned directly from the first page, without a project.

If the PC goes to sleep during the conversion, the work goes on when it wakes. If it sleeps while the disc is being written, the disc may be ruined.

## Data on the computer

In `%LOCALAPPDATA%\Keepcase`:

| What | When it goes away |
|---|---|
| `projects` (choices and a small picture for each project, not the videos) | stays until you remove the project from the first page |
| `prefs.json` (language), `times.json` (measured speeds) | stays, a few KB |
| `log.txt` | written again each time the program opens |
| `work-*` (conversion, disc image, copies of dropped files) | when the program closes, or at the next start after a crash |
| `window` (browser profile of the window) | when the program closes |

A project remembers where the videos are. They have to stay in the same place.

## Tests

`python3 -m unittest discover -s tests` runs the automatic tests. They need FFmpeg and Node.js on the computer, and the packages listed in `WHEELS` in `app/build.py`. GitHub runs them at every push to `main`. A tag such as `v0.6` also builds the package and the installer, and prepares a draft release.

In `app/tests` there are tools to use by hand:

- `pretend.py` runs the program with a pretend file window and a pretend burner.
- `player.py` is a simulated Blu-ray player that presses the menu buttons. It needs libbluray.
- `burn_syntax.ps1` checks the burning script without Windows.

## Limits and what is missing

- A quick test disc (5 minutes), written on a 25 GB BD-RE with an ASUS SBW-06D5H-U, has played on a PlayStation 5. No other player has been tried. A full-length film has not been tried yet.
- TV series, several discs, DVD and 4K are not supported yet.
- Films are always made to fit a 25 GB disc. On a 50 GB disc the extra space stays empty. 50 GB discs have not been tried yet.
- Music, animation and moving backgrounds are only on the main menu page. The other pages are still and silent.
- At most 8 extras, and 36 combinations of audio and subtitles.
- The program is not signed, so Windows shows a warning.
