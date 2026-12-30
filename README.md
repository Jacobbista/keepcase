# Keepcase

Keepcase is a free Windows program that turns a film into a Blu-ray disc with a menu. You give it a video file, choose how the menu looks, try it with an on-screen remote, and burn the disc. The video on the disc is 1080p.

This is a beta. An early version has burned one real disc, on one Windows PC with an ASUS SBW-06D5H-U burner. Playback on a TV player has not been confirmed yet. Start with a rewritable disc (BD-RE) and the "Quick test" option, which writes only the first 5 minutes.

## What it does

- Finds the chapters, audio tracks and subtitles of the film, and the subtitle files next to it.
- Makes a menu with eight styles. You choose the background, colour, lettering, animation and music.
- Adds up to 8 extra videos.
- Shows the whole menu before you burn, so you can try every button.
- Burns the disc, then reads it back and compares it with the original.
- Saves a disc image (ISO) instead of burning, or burns one you already have.
- Keeps your projects on its first page.
- Works in English and Italian.

## What it does not do

- No DVD and no 4K Blu-ray.
- No TV series yet.
- No film spread over several discs. It fits everything in 25 GB, even on a larger disc.
- It does not remove copy protection from original discs.

## Get it

Download it from the [Releases page](https://github.com/Jacobbista/keepcase/releases). There are two choices:

- The installer.
- The zip ending in `-windows.zip`. Extract the whole folder, then open `Keepcase.exe`. Nothing has to be installed.

The zip with `update` in its name is for the program, which downloads it when you ask for an update.

Windows may say that it protected your PC and that the publisher is unknown. This is because the program has no paid signature. The warning means that Windows does not know who made the file. It does not mean that Windows checked it and found it safe. If you downloaded it from the page above and want to go on, choose "More info", then "Run anyway". You can also read the code here and build it yourself.

You need:

- Windows 10 or 11, 64-bit.
- A Blu-ray burner and a blank BD-R or a BD-RE. Without a burner you can still save a disc image.
- About 50 GB of free space for a full film.

## Privacy

Everything happens on your computer. Your films and projects are not sent anywhere. Keepcase itself contacts only GitHub, to look for a new version when it opens and to download it if you ask.

Its window is shown by Microsoft Edge, or by Chrome or your browser if Edge is missing. That browser may make connections of its own.

## Build it

You need Python 3.11 or later with pip, and an internet connection the first time. It works on Linux too.

```
python3 app/build.py
```

The result is in `dist/`. The script downloads Python, FFmpeg and the libraries, and checks them against the checksums written in it.

## How it works

The interface is a web page served only to your own computer. A Python program behind it reads the film with FFmpeg, draws the menus, puts the disc together and asks Windows to burn it. See [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) for the files and the details.

## Credits

Made by [jacobbista](https://www.jacopobennati.com). Thanks to Prismo, the first tester.

Keepcase is built on the work of others:

- [FFmpeg](https://ffmpeg.org), in the Windows build by [Gyan Doshi](https://www.gyan.dev/ffmpeg/builds/)
- [bdmvkit](https://github.com/kajisho5/bdmvkit) and [udfkit](https://github.com/kajisho5/udfkit) by kajisho5
- [Pillow](https://python-pillow.org)
- [Python](https://www.python.org)
- [Zig](https://ziglang.org), used to compile the launcher, and [Inno Setup](https://jrsoftware.org), used to make the installer
- Music recordings from [Musopen](https://musopen.org)
- Fourteen typefaces from [Google Fonts](https://github.com/google/fonts)

Authors, versions, licences and sources are in [app/THIRD-PARTY.txt](app/THIRD-PARTY.txt).

The code was written with the help of Claude, an AI by Anthropic. jacobbista directed and tested it.

## Licence

Keepcase is free software under the [GNU General Public License](LICENSE), version 3 or later. It comes with no warranty. The parts made by others keep their own licences. The mark of jacobbista (`app/assets/author.svg`) is not covered by the GPL: all rights reserved.
